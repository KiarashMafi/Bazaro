import os
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from posts.models import Category, Post
from posts.uploads import MAX_IMAGE_BYTES


ADMIN_POSTS_URL = "/api/v1/adminpanel/manage/posts/"
ADMIN_USERS_URL = "/api/v1/adminpanel/manage/users/"


class AdminPanelApiTests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="moderator",
            password="pw",
            is_staff=True,
        )
        self.seller = User.objects.create_user(
            username="seller",
            password="pw",
            is_active=False,
        )
        category = Category.objects.create(title="Books")
        self.post = Post.objects.create(
            title="Pending book",
            owner=self.seller,
            image="",
            description="Awaiting moderation",
            category=category,
            price="15.00",
        )

    def test_admin_endpoints_require_staff_access(self):
        self.client.force_authenticate(self.seller)

        posts_response = self.client.get(ADMIN_POSTS_URL)
        users_response = self.client.get(ADMIN_USERS_URL)

        self.assertEqual(posts_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(users_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_approve_posts_and_activate_accounts(self):
        self.client.force_authenticate(self.staff)

        posts_response = self.client.get(ADMIN_POSTS_URL)
        approval_response = self.client.patch(
            f"{ADMIN_POSTS_URL}{self.post.pk}/",
            {"is_approved": True},
            format="json",
        )
        activation_response = self.client.patch(
            f"{ADMIN_USERS_URL}{self.seller.pk}/",
            {"is_active": True},
            format="json",
        )

        self.assertEqual(posts_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(posts_response.data), 1)
        self.assertEqual(approval_response.status_code, status.HTTP_200_OK)
        self.assertTrue(approval_response.data["is_approved"])
        self.assertEqual(activation_response.status_code, status.HTTP_200_OK)
        self.assertTrue(activation_response.data["is_active"])

    def test_only_superusers_can_create_or_delete_accounts(self):
        self.client.force_authenticate(self.staff)
        denied_create = self.client.post(
            ADMIN_USERS_URL,
            {"username": "created-by-staff", "password": "pw"},
            format="json",
        )
        denied_delete = self.client.delete(f"{ADMIN_USERS_URL}{self.seller.pk}/")

        self.assertEqual(denied_create.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(denied_delete.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(User.objects.filter(pk=self.seller.pk).exists())

        superuser = User.objects.create_superuser(
            username="root",
            email="root@example.com",
            password="pw",
        )
        self.client.force_authenticate(superuser)
        create_response = self.client.post(
            ADMIN_USERS_URL,
            {
                "username": "created-by-root",
                "email": "new@example.com",
                "password": "new-password",
            },
            format="json",
        )

        self.assertEqual(create_response.status_code, status.HTTP_200_OK)
        created_user = User.objects.get(username="created-by-root")
        self.assertTrue(created_user.check_password("new-password"))

        delete_response = self.client.delete(f"{ADMIN_USERS_URL}{self.seller.pk}/")
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(pk=self.seller.pk).exists())

    def test_staff_can_delete_a_listing(self):
        self.client.force_authenticate(self.staff)

        response = self.client.delete(f"{ADMIN_POSTS_URL}{self.post.pk}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_admin_post_creation_rejects_invalid_and_oversized_images(self):
        superuser = User.objects.create_superuser(
            username="root", email="root@example.com", password="pw"
        )
        self.client.force_authenticate(superuser)
        base = {
            "title": "Invalid upload",
            "owner": self.seller.pk,
            "description": "Should fail",
            "category": self.post.category_id,
            "price": "10.00",
        }

        invalid = SimpleUploadedFile("bad.png", b"not-an-image", "image/png")
        response = self.client.post(
            ADMIN_POSTS_URL, {**base, "image": invalid}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data)

        buffer = BytesIO()
        Image.frombytes(
            "RGB", (1400, 1400), os.urandom(1400 * 1400 * 3)
        ).save(buffer, format="PNG")
        self.assertGreater(buffer.tell(), MAX_IMAGE_BYTES)
        oversized = SimpleUploadedFile("big.png", buffer.getvalue(), "image/png")
        response = self.client.post(
            ADMIN_POSTS_URL, {**base, "image": oversized}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data)
        self.assertIn("too large", str(response.data["image"]).lower())
