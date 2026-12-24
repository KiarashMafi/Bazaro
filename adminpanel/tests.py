from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from posts.models import Category, Post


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
        self.assertEqual(posts_response.data["count"], 1)
        self.assertEqual(len(posts_response.data["results"]), 1)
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

    def test_admin_lists_are_paginated_and_filterable(self):
        Post.objects.bulk_create(
            [
                Post(
                    title=f"Extra listing {index}",
                    owner=self.seller,
                    image="",
                    description="Pending",
                    category=self.post.category,
                    price="10.00",
                    is_approved=index % 2 == 0,
                )
                for index in range(12)
            ]
        )
        User.objects.bulk_create(
            [
                User(username=f"extra-user-{index}", is_active=index % 2 == 0)
                for index in range(12)
            ]
        )
        self.client.force_authenticate(self.staff)

        posts_page = self.client.get(ADMIN_POSTS_URL)
        approved_page = self.client.get(ADMIN_POSTS_URL, {"is_approved": "true"})
        users_page = self.client.get(ADMIN_USERS_URL)
        inactive_page = self.client.get(ADMIN_USERS_URL, {"is_active": "false"})

        self.assertEqual(posts_page.status_code, status.HTTP_200_OK)
        self.assertEqual(posts_page.data["count"], 13)
        self.assertEqual(len(posts_page.data["results"]), 10)
        self.assertIsNotNone(posts_page.data["next"])
        self.assertEqual(approved_page.data["count"], 6)
        self.assertTrue(all(row["is_approved"] for row in approved_page.data["results"]))
        self.assertEqual(users_page.data["count"], 13)
        self.assertEqual(len(users_page.data["results"]), 10)
        self.assertEqual(inactive_page.data["count"], 7)
        self.assertTrue(all(not row["is_active"] for row in inactive_page.data["results"]))

    def test_admin_summary_reports_accurate_totals(self):
        approved = Post.objects.create(
            title="Approved book",
            owner=self.seller,
            image="",
            description="Live",
            category=self.post.category,
            price="10.00",
            is_approved=True,
        )
        self.client.force_authenticate(self.staff)

        response = self.client.get("/api/v1/adminpanel/summary/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["posts"],
            {"total": 2, "approved": 1, "pending": 1},
        )
        self.assertEqual(
            response.data["users"],
            {"total": 1, "active": 0, "inactive": 1, "with_listings": 1},
        )
        self.assertEqual(response.data["categories"], 1)
        self.assertTrue(Post.objects.filter(pk=approved.pk).exists())
