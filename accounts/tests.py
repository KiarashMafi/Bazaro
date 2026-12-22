from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase


USER_URL = "/api/v1/user/manage/"
LOGIN_URL = "/api/v1/user/auth/login"


class AccountApiTests(APITestCase):
    def test_registration_creates_inactive_user_with_hashed_password(self):
        response = self.client.post(
            USER_URL,
            {
                "username": "new-seller",
                "email": "seller@example.com",
                "password": "secure-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="new-seller")
        self.assertFalse(user.is_active)
        self.assertNotEqual(user.password, "secure-password")
        self.assertTrue(user.check_password("secure-password"))
        self.assertNotIn("password", response.data)

    def test_inactive_user_cannot_obtain_jwt(self):
        User.objects.create_user(
            username="inactive-seller",
            password="secure-password",
            is_active=False,
        )

        response = self.client.post(
            LOGIN_URL,
            {"username": "inactive-seller", "password": "secure-password"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_read_own_profile_only(self):
        own_user = User.objects.create_user(username="own-user", password="pw")
        other_user = User.objects.create_user(username="other-user", password="pw")
        self.client.force_authenticate(own_user)

        own_response = self.client.get(f"{USER_URL}{own_user.pk}/")
        other_response = self.client.get(f"{USER_URL}{other_user.pk}/")

        self.assertEqual(own_response.status_code, status.HTTP_200_OK)
        self.assertEqual(own_response.data["username"], own_user.username)
        self.assertEqual(other_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_profile_requires_authentication(self):
        user = User.objects.create_user(username="seller", password="pw")

        response = self.client.get(f"{USER_URL}{user.pk}/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
