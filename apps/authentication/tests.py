from django.contrib.auth import get_user_model
from django.test import override_settings
from django.test import TestCase
from django.urls import reverse
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from unittest.mock import patch

from apps.authentication.models import AuthEvent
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


@override_settings(EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS=300)
class VerificationEmailRequestTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="pending@example.com",
            password="StrongPass123!",
            is_verified=False,
        )
        self.url = reverse("auth:verify-email-request")

    @patch("apps.authentication.views.send_verification_email")
    def test_repeated_requests_do_not_resend_within_cooldown(self, send_verification_email_mock):
        first_response = self.client.post(self.url, {"email": self.user.email}, format="json")
        second_response = self.client.post(self.url, {"email": self.user.email}, format="json")

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(first_response.json()["message"], "A verification email has been sent.")
        self.assertEqual(
            second_response.json()["message"],
            "A verification email was sent recently. Please wait before requesting another link.",
        )
        self.assertEqual(send_verification_email_mock.call_count, 1)
        self.assertEqual(
            AuthEvent.objects.filter(user=self.user, event=AuthEvent.Event.VERIFICATION_RESENT).count(),
            1,
        )

    @patch("apps.authentication.views.send_verification_email")
    def test_verified_user_does_not_receive_resend(self, send_verification_email_mock):
        self.user.is_verified = True
        self.user.save(update_fields=["is_verified"])

        response = self.client.post(self.url, {"email": self.user.email}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"],
            "This email address is already verified. You can sign in.",
        )
        send_verification_email_mock.assert_not_called()
