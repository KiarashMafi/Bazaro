from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase


USER_URL = "/api/v1/user/manage/"
LOGIN_URL = "/api/v1/user/auth/login"
REFRESH_URL = "/api/v1/user/auth/refresh"
LOGOUT_URL = "/api/v1/user/auth/logout"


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


class TokenRevocationApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="seller", password="secure-password")
        self.other_user = User.objects.create_user(username="other", password="secure-password")

    def login(self, user=None):
        username = user.username if user else self.user.username
        response = self.client.post(
            LOGIN_URL,
            {"username": username, "password": "secure-password"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return response.data

    def test_logout_revokes_refresh_and_access_tokens(self):
        tokens = self.login()
        access = tokens["access"]
        refresh = tokens["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.post(
            LOGOUT_URL, {"refresh": refresh}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_205_RESET_CONTENT)

        profile_response = self.client.get(f"{USER_URL}{self.user.pk}/")
        self.assertEqual(profile_response.status_code, status.HTTP_401_UNAUTHORIZED)

        refresh_response = self.client.post(
            REFRESH_URL, {"refresh": refresh}, format="json"
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_requires_authentication_and_matching_refresh_token(self):
        tokens = self.login()
        other_tokens = self.login(self.other_user)

        anonymous = self.client.post(
            LOGOUT_URL, {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(anonymous.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        missing = self.client.post(LOGOUT_URL, {}, format="json")
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)

        cross_user = self.client.post(
            LOGOUT_URL, {"refresh": other_tokens["refresh"]}, format="json"
        )
        self.assertEqual(cross_user.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.credentials()
        other_session = self.client.post(
            REFRESH_URL, {"refresh": other_tokens["refresh"]}, format="json"
        )
        self.assertEqual(other_session.status_code, status.HTTP_200_OK)

    def test_password_change_revokes_existing_tokens(self):
        tokens = self.login()
        access = tokens["access"]
        refresh = tokens["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        change = self.client.patch(
            f"{USER_URL}{self.user.pk}/",
            {"password": "brand-new-password"},
            format="json",
        )
        self.assertEqual(change.status_code, status.HTTP_200_OK, change.data)

        self.assertEqual(
            self.client.get(f"{USER_URL}{self.user.pk}/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                REFRESH_URL, {"refresh": refresh}, format="json"
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.client.credentials()
        old_password_login = self.client.post(
            LOGIN_URL,
            {"username": self.user.username, "password": "secure-password"},
            format="json",
        )
        self.assertEqual(old_password_login.status_code, status.HTTP_401_UNAUTHORIZED)

        new_login = self.client.post(
            LOGIN_URL,
            {"username": self.user.username, "password": "brand-new-password"},
            format="json",
        )
        self.assertEqual(new_login.status_code, status.HTTP_200_OK)

    def test_refresh_token_rotation_blacklists_previous_refresh(self):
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
