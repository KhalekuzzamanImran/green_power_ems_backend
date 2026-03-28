from __future__ import annotations

from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

from apps.authentication.models import AuthEvent
from apps.authentication.tokens import email_verification_token_generator


def get_client_ip(request) -> str | None:
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_auth_event(request, event: str, user=None, extra: dict | None = None) -> None:
    AuthEvent.objects.create(
        user=user,
        event=event,
        ip_address=get_client_ip(request) if request else None,
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:255] if request else ""),
        extra=extra or {},
    )


def build_email_action_url(request, frontend_url: str | None, fallback_route: str, params: dict[str, str]) -> str:
    if frontend_url:
        return f"{frontend_url}?{urlencode(params)}"
    if request:
        return request.build_absolute_uri(f"{reverse(fallback_route)}?{urlencode(params)}")
    api_base = settings.DJANGO_API_BASE_URL
    if api_base:
        return f"{api_base.rstrip('/')}{reverse(fallback_route)}?{urlencode(params)}"
    return f"{reverse(fallback_route)}?{urlencode(params)}"


def can_send_verification_email(user) -> bool:
    cooldown_seconds = settings.EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS
    if cooldown_seconds <= 0:
        return True

    latest_sent_at = (
        AuthEvent.objects.filter(
            user=user,
            event__in=[AuthEvent.Event.REGISTERED, AuthEvent.Event.VERIFICATION_RESENT],
        )
        .order_by("-created_at")
        .values_list("created_at", flat=True)
        .first()
    )

    if latest_sent_at is None:
        return True

    return latest_sent_at <= timezone.now() - timedelta(seconds=cooldown_seconds)


def send_verification_email(user, request=None) -> None:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token_generator.make_token(user)
    action_url = build_email_action_url(
        request=request,
        frontend_url=settings.DJANGO_FRONTEND_VERIFY_EMAIL_URL,
        fallback_route="auth:verify-email-confirm",
        params={"uid": uid, "token": token},
    )
    send_mail(
        subject="Verify your email address",
        message=(
            "Complete your account verification.\n\n"
            f"Verification URL: {action_url}\n"
            f"uid: {uid}\n"
            f"token: {token}\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def send_password_reset_email(user, request=None) -> None:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    action_url = build_email_action_url(
        request=request,
        frontend_url=settings.DJANGO_FRONTEND_PASSWORD_RESET_URL,
        fallback_route="auth:password-reset-confirm",
        params={"uid": uid, "token": token},
    )
    send_mail(
        subject="Reset your password",
        message=(
            "A password reset was requested for your account.\n\n"
            f"Reset URL: {action_url}\n"
            f"uid: {uid}\n"
            f"token: {token}\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )
