from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase


USER_URL = "/api/v1/user/manage/"
LOGIN_URL = "/api/v1/user/auth/login"
LOGOUT_URL = "/api/v1/user/auth/logout"
REFRESH_URL = "/api/v1/user/auth/refresh"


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


class TokenRevocationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="jwt-user", password="secure-password"
        )

    def login(self, password="secure-password"):
        response = self.client.post(
            LOGIN_URL,
            {"username": self.user.username, "password": password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return response.data

    def test_logout_blacklists_refresh_and_access_tokens(self):
        tokens = self.login()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(
            self.client.get(f"{USER_URL}{self.user.pk}/").status_code,
            status.HTTP_200_OK,
        )

        response = self.client.post(
            LOGOUT_URL, {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertEqual(
            self.client.get(f"{USER_URL}{self.user.pk}/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.client.credentials()
        self.assertEqual(
            self.client.post(
                REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_logout_rejects_another_users_refresh_token(self):
        tokens = self.login()
        other = User.objects.create_user(
            username="other-jwt-user", password="secure-password"
        )
        other_tokens = self.client.post(
            LOGIN_URL,
            {"username": other.username, "password": "secure-password"},
            format="json",
        ).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        response = self.client.post(
            LOGOUT_URL, {"refresh": other_tokens["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.credentials()
        self.assertEqual(
            self.client.post(
                REFRESH_URL, {"refresh": other_tokens["refresh"]}, format="json"
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_password_change_revokes_existing_tokens(self):
        tokens = self.login()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        change = self.client.patch(
            f"{USER_URL}{self.user.pk}/",
            {"password": "new-secure-password"},
            format="json",
        )
        self.assertEqual(change.status_code, status.HTTP_200_OK, change.data)
        self.assertEqual(
            self.client.get(f"{USER_URL}{self.user.pk}/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.client.credentials()
        self.assertEqual(
            self.client.post(
                REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.login(password="new-secure-password")

    def test_refresh_rotation_blacklists_previous_refresh(self):
        tokens = self.login()
        rotated = self.client.post(
            REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(rotated.status_code, status.HTTP_200_OK, rotated.data)
        self.assertNotEqual(rotated.data["refresh"], tokens["refresh"])

        replay = self.client.post(
            REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(replay.status_code, status.HTTP_401_UNAUTHORIZED)
