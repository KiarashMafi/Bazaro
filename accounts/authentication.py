from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken


class RevocableJWTAuthentication(JWTAuthentication):
    """JWT authentication that also rejects blacklisted access tokens.

    Simple JWT's token_blacklist app protects refresh tokens on verification,
    but access tokens are otherwise stateless until expiry. Checking the jti
    against BlacklistedToken allows password changes and logout to revoke
    access tokens immediately.
    """

    def get_validated_token(self, raw_token):
        validated = super().get_validated_token(raw_token)
        jti = validated.get(api_settings.JTI_CLAIM)
        if jti and BlacklistedToken.objects.filter(token__jti=jti).exists():
            raise AuthenticationFailed(
                "Token has been revoked.", code="token_revoked"
            )
        return validated
