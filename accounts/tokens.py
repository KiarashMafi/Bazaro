from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import datetime_from_epoch


def blacklist_refresh_token(raw_refresh, user):
    """Validate that a refresh token belongs to the user and blacklist it."""
    token = RefreshToken(raw_refresh)
    if str(token.get(api_settings.USER_ID_CLAIM)) != str(user.pk):
        raise ValueError("Refresh token does not belong to this user.")
    token.blacklist()


def blacklist_access_token(token, user):
    """Blacklist a validated access token so it is rejected before expiry."""
    jti = token.get(api_settings.JTI_CLAIM)
    if not jti:
        return
    outstanding, _ = OutstandingToken.objects.get_or_create(
        jti=jti,
        defaults={
            "user": user,
            "token": str(token),
            "created_at": token.current_time,
            "expires_at": datetime_from_epoch(token["exp"]),
        },
    )
    BlacklistedToken.objects.get_or_create(token=outstanding)


def revoke_user_tokens(user):
    """Blacklist all outstanding refresh tokens belonging to a user."""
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
