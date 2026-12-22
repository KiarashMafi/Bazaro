from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Post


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
