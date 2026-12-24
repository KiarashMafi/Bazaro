import os
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Post
from .uploads import MAX_IMAGE_BYTES


POSTS_URL = "/api/v1/posts/manage/"
FEED_URL = "/api/v1/posts/feed/"
CATEGORIES_URL = "/api/v1/posts/cats/"

class PostApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="seller", password="pw")
        self.other_user = User.objects.create_user(username="another-seller", password="pw")
        self.category = Category.objects.create(title="Books")
        self.post = Post.objects.create(
            title="A book",
            owner=self.owner,
            image="",
            description="A good book",
            category=self.category,
            price="12.50",
        )

    def test_owner_can_create_listing_pending_approval(self):
        self.client.force_authenticate(self.owner)
        image_buffer = BytesIO()
        Image.new("RGB", (1, 1)).save(image_buffer, format="PNG")
        image = SimpleUploadedFile(
            "book.png", image_buffer.getvalue(), content_type="image/png"
        )

        response = self.client.post(
            POSTS_URL,
            {
                "title": "New book",
                "image": image,
                "description": "A new listing",
                "category": self.category.pk,
                "price": "8.00",
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        created_post = Post.objects.get(title="New book")
        self.assertEqual(created_post.owner, self.owner)
        self.assertFalse(created_post.is_approved)

    def test_sellers_only_list_and_update_their_own_listings(self):
        self.client.force_authenticate(self.other_user)

        listing_response = self.client.get(POSTS_URL)
        update_response = self.client.patch(
            f"{POSTS_URL}{self.post.pk}/",
            {"title": "Changed by another seller"},
            format="json",
        )

        self.assertEqual(listing_response.status_code, status.HTTP_200_OK)
        self.assertEqual(listing_response.data, [])
        self.assertEqual(update_response.status_code, status.HTTP_403_FORBIDDEN)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "A book")

    def test_feed_only_exposes_approved_listings(self):
        approved_post = Post.objects.create(
            title="Approved book",
            owner=self.owner,
            image="",
            description="Visible listing",
            category=self.category,
            price="10.00",
            is_approved=True,
        )

        listing_response = self.client.get(FEED_URL)
        pending_response = self.client.get(f"{FEED_URL}{self.post.pk}/")
        approved_response = self.client.get(f"{FEED_URL}{approved_post.pk}/")

        self.assertEqual(listing_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["title"] for item in listing_response.data], [approved_post.title]
        )
        self.assertEqual(pending_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(approved_response.status_code, status.HTTP_200_OK)

    def test_category_listing_is_public_and_mutations_are_superuser_only(self):
        self.client.force_authenticate(self.other_user)

        listing_response = self.client.get(CATEGORIES_URL)
        denied_response = self.client.post(
            CATEGORIES_URL, {"title": "Games"}, format="json"
        )

        self.assertEqual(listing_response.status_code, status.HTTP_200_OK)
        self.assertEqual(denied_response.status_code, status.HTTP_403_FORBIDDEN)

        superuser = User.objects.create_superuser(
            username="root", email="root@example.com", password="pw"
        )
        self.client.force_authenticate(superuser)
        create_response = self.client.post(
            CATEGORIES_URL, {"title": "Games"}, format="json"
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        new_category = Category.objects.get(title="Games")

        update_response = self.client.patch(
            f"{CATEGORIES_URL}{new_category.pk}/",
            {"title": "Video games"},
            format="json",
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data["title"], "Video games")

        delete_response = self.client.delete(f"{CATEGORIES_URL}{new_category.pk}/")
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Category.objects.filter(pk=new_category.pk).exists())


def png_bytes():
    buffer = BytesIO()
    Image.new("RGB", (2, 2)).save(buffer, format="PNG")
    return buffer.getvalue()


class MediaCleanupTests(APITestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.media_override = override_settings(MEDIA_ROOT=self.temp_dir.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)

        self.owner = User.objects.create_user(username="seller", password="pw")
        self.category = Category.objects.create(title="Books")

    def create_image_post(self, name="listing.png", **kwargs):
        post = Post.objects.create(
            title=kwargs.pop("title", "A book"),
            owner=kwargs.pop("owner", self.owner),
            image="",
            description="A good book",
            category=kwargs.pop("category", self.category),
            price="12.50",
            **kwargs,
        )
        post.image.save(name, ContentFile(png_bytes()), save=True)
        return post

    def test_deleting_post_deletes_its_image_file(self):
        post = self.create_image_post()
        image_path = Path(post.image.path)
        self.assertTrue(image_path.exists())

        self.client.force_authenticate(self.owner)
        response = self.client.delete(f"{POSTS_URL}{post.pk}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(image_path.exists())

    def test_deleting_user_or_category_cascades_to_image_files(self):
        user_post = self.create_image_post(name="user-listing.png")
        user_image_path = Path(user_post.image.path)
        self.owner.delete()
        self.assertFalse(user_image_path.exists())

        other_owner = User.objects.create_user(username="seller-2", password="pw")
        category = Category.objects.create(title="Games")
        category_post = self.create_image_post(
            name="category-listing.png", owner=other_owner, category=category
        )
        category_image_path = Path(category_post.image.path)
        category.delete()
        self.assertFalse(category_image_path.exists())

    def test_replacing_image_deletes_old_file(self):
        post = self.create_image_post(name="old.png")
        old_path = Path(post.image.path)
        post.image.save("new.png", ContentFile(png_bytes()), save=True)
        self.assertFalse(old_path.exists())
        self.assertTrue(Path(post.image.path).exists())

    def test_cleanup_orphan_media_command(self):
        post = self.create_image_post(name="live.png")
        live_path = Path(post.image.path)
        upload_dir = live_path.parent
        orphan_path = upload_dir / "orphan.png"
        orphan_path.write_bytes(png_bytes())

        call_command("cleanup_orphan_media", dry_run=True, stdout=StringIO())
        self.assertTrue(orphan_path.exists())

        call_command("cleanup_orphan_media", stdout=StringIO())
        self.assertFalse(orphan_path.exists())
        self.assertTrue(live_path.exists())


class ImageUploadLimitTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="seller", password="pw")
        self.category = Category.objects.create(title="Books")
        self.client.force_authenticate(self.owner)

    def payload(self, image):
        return {
            "title": "An item",
            "image": image,
            "description": "Details",
            "category": self.category.pk,
            "price": "10.00",
        }

    def test_invalid_image_is_rejected(self):
        invalid = SimpleUploadedFile("not-an-image.png", b"not really a png", "image/png")
        response = self.client.post(
            POSTS_URL, self.payload(invalid), format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data)

    def test_oversized_image_is_rejected(self):
        buffer = BytesIO()
        # Random noise does not compress, producing a valid PNG > 5 MB.
        pixels = os.urandom(1400 * 1400 * 3)
        Image.frombytes("RGB", (1400, 1400), pixels).save(buffer, format="PNG")
        data = buffer.getvalue()
        self.assertGreater(len(data), MAX_IMAGE_BYTES)
        huge = SimpleUploadedFile("huge.png", data, "image/png")

        response = self.client.post(
            POSTS_URL, self.payload(huge), format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data)
        self.assertIn("too large", str(response.data["image"]).lower())
