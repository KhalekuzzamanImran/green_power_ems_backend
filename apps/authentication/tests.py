from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from apps.authentication.jwt import VersionedJWTAuthentication
from apps.authentication.serializers import LoginSerializer


User = get_user_model()


class AuthenticationTokenVersionTests(TestCase):
    def test_login_token_includes_current_token_version(self):
        user = User.objects.create_user(
            email="user@example.com",
            password="StrongPass123!",
            is_verified=True,
            token_version=3,
        )

        token = LoginSerializer.get_token(user)

        self.assertEqual(token["tv"], 3)

    def test_versioned_authentication_rejects_stale_access_token(self):
        user = User.objects.create_user(
            email="user@example.com",
            password="StrongPass123!",
            is_verified=True,
            token_version=0,
        )
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)

        user.token_version = 1
        user.save(update_fields=["token_version"])

        authentication = VersionedJWTAuthentication()
        validated_token = authentication.get_validated_token(access_token)

        with self.assertRaises(AuthenticationFailed):
            authentication.get_user(validated_token)
