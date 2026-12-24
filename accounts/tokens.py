from django.contrib.auth.models import update_last_login
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenObtainSerializer,
)
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.utils import datetime_from_epoch


def register_access_token(access, user):
    """Track an issued access token so logout/password change can revoke it."""
    OutstandingToken.objects.get_or_create(
        jti=access[api_settings.JTI_CLAIM],
        defaults={
            "user": user,
            "token": str(access),
            "created_at": access.current_time,
            "expires_at": datetime_from_epoch(access["exp"]),
        },
    )


class RevocableTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Record issued access tokens so they can be revoked before expiry."""

    def validate(self, attrs):
        data = TokenObtainSerializer.validate(self, attrs)
        refresh = self.get_token(self.user)
        access = refresh.access_token
        register_access_token(access, self.user)
        data["refresh"] = str(refresh)
        data["access"] = str(access)
        if api_settings.UPDATE_LAST_LOGIN:
            update_last_login(None, self.user)
        return data


def blacklist_refresh_token(refresh, user=None):
    """Validate and blacklist a refresh token, optionally verifying its owner."""
    token = RefreshToken(refresh)
    token.verify()
    if user is not None:
        claim = str(token.get(api_settings.USER_ID_CLAIM))
        if claim != str(user.pk):
            raise ValueError("Refresh token does not belong to this user.")
    token.blacklist()


def revoke_user_tokens(user):
    """Blacklist all outstanding access and refresh tokens for a user."""
    outstanding = OutstandingToken.objects.filter(user=user)
    already_blacklisted = set(
        BlacklistedToken.objects.filter(token__in=outstanding).values_list(
            "token_id", flat=True
        )
    )
    BlacklistedToken.objects.bulk_create(
        [
            BlacklistedToken(token_id=token.id)
            for token in outstanding
            if token.id not in already_blacklisted
        ],
        ignore_conflicts=True,
    )
