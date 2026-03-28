from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import generics, permissions, status
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.models import AuthEvent
from apps.authentication.serializers import (
    EmailSerializer,
    EmailVerificationConfirmSerializer,
    LoginSerializer,
    LogoutAllSerializer,
    LogoutSerializer,
    MeSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RefreshTokenSerializer,
    RegisterSerializer,
    UserSerializer,
)
from apps.authentication.services import (
    can_send_verification_email,
    log_auth_event,
    send_password_reset_email,
    send_verification_email,
)
from apps.authentication.throttles import (
    AuthBurstRateThrottle,
    AuthSustainedRateThrottle,
    PasswordResetRateThrottle,
    VerificationRateThrottle,
)


User = get_user_model()

MessageResponseSerializer = inline_serializer(
    name="MessageResponse",
    fields={"message": serializers.CharField()},
)

RegisterResponseSerializer = inline_serializer(
    name="RegisterResponse",
    fields={
        "message": serializers.CharField(),
        "user": UserSerializer(),
    },
)

AuthTokenResponseSerializer = inline_serializer(
    name="AuthTokenResponse",
    fields={
        "refresh": serializers.CharField(),
        "access": serializers.CharField(),
        "user": UserSerializer(),
    },
)


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthBurstRateThrottle, AuthSustainedRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Register a user",
        description="Creates a new user account and sends an email verification link.",
        request=RegisterSerializer,
        responses={
            201: RegisterResponseSerializer,
            400: OpenApiResponse(description="Validation failed."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_verification_email(user, request=request)
        log_auth_event(request, AuthEvent.Event.REGISTERED, user=user)
        return Response(
            {
                "message": "Registration successful. Verify your email address to activate login.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyEmailRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [VerificationRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Request verification email",
        description="Resends the email verification link when the account exists, is not yet verified, and is outside the resend cooldown.",
        request=EmailSerializer,
        responses={
            200: MessageResponseSerializer,
            400: OpenApiResponse(description="Validation failed."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = EmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email, is_active=True).first()

        if user and user.is_verified:
            return Response(
                {"message": "This email address is already verified. You can sign in."},
                status=status.HTTP_200_OK,
            )

        if user and not user.is_verified and not can_send_verification_email(user):
            return Response(
                {"message": "A verification email was sent recently. Please wait before requesting another link."},
                status=status.HTTP_200_OK,
            )

        if user and not user.is_verified:
            send_verification_email(user, request=request)
            log_auth_event(request, AuthEvent.Event.VERIFICATION_RESENT, user=user)
            return Response(
                {"message": "A verification email has been sent."},
                status=status.HTTP_200_OK,
            )

        return Response(
            {"message": "If the account exists and still needs verification, a verification email has been sent."},
            status=status.HTTP_200_OK,
        )


class VerifyEmailConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [VerificationRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Confirm email verification",
        description="Validates the verification token and marks the user email as verified.",
        request=EmailVerificationConfirmSerializer,
        responses={
            200: MessageResponseSerializer,
            400: OpenApiResponse(description="UID or token is invalid."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = EmailVerificationConfirmSerializer(data=request.data or request.query_params)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_auth_event(request, AuthEvent.Event.EMAIL_VERIFIED, user=user)
        return Response({"message": "Email verified successfully."}, status=status.HTTP_200_OK)

    def get(self, request, *args, **kwargs):
        params = {
            "uid": request.query_params.get("uid", ""),
            "token": request.query_params.get("token", ""),
        }
        frontend_url = settings.DJANGO_FRONTEND_VERIFY_EMAIL_URL
        if frontend_url:
            return HttpResponseRedirect(f"{frontend_url}?{urlencode(params)}")
        return HttpResponseRedirect(f"/verify-email/confirm?{urlencode(params)}")


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthBurstRateThrottle, AuthSustainedRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Log in",
        description="Authenticates a verified user and returns access and refresh JWTs.",
        request=LoginSerializer,
        responses={
            200: AuthTokenResponseSerializer,
            401: OpenApiResponse(description="Credentials are invalid or the email is not verified."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            email = request.data.get("email")
            user = User.objects.filter(email__iexact=email).first() if email else None
            log_auth_event(
                request,
                AuthEvent.Event.LOGIN_FAILED,
                user=user,
                extra={"email": email} if email else {},
            )
            raise

        user = serializer.user
        log_auth_event(request, AuthEvent.Event.LOGIN_SUCCESS, user=user)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class RefreshView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthBurstRateThrottle, AuthSustainedRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Refresh access token",
        description="Validates the refresh token and returns a new access token.",
        request=RefreshTokenSerializer,
        responses={
            200: AuthTokenResponseSerializer,
            401: OpenApiResponse(description="Refresh token is invalid, expired, or revoked."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        log_auth_event(request, AuthEvent.Event.TOKEN_REFRESHED, user=serializer.user)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    throttle_classes = [AuthBurstRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Log out",
        description="Blacklists the provided refresh token for the authenticated user.",
        request=LogoutSerializer,
        responses={
            200: MessageResponseSerializer,
            400: OpenApiResponse(description="Refresh token is invalid."),
            401: OpenApiResponse(description="Authentication required."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = LogoutSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_auth_event(request, AuthEvent.Event.LOGOUT, user=request.user)
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class LogoutAllView(APIView):
    throttle_classes = [AuthBurstRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Log out from all sessions",
        description="Invalidates all issued JWTs for the authenticated user by incrementing the token version.",
        request=LogoutAllSerializer,
        responses={
            200: MessageResponseSerializer,
            401: OpenApiResponse(description="Authentication required."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = LogoutAllSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_auth_event(request, AuthEvent.Event.LOGOUT_ALL, user=request.user)
        return Response({"message": "All active sessions have been revoked."}, status=status.HTTP_200_OK)


class PasswordChangeView(APIView):
    throttle_classes = [AuthBurstRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Change password",
        description="Changes the authenticated user's password and invalidates existing JWTs.",
        request=PasswordChangeSerializer,
        responses={
            200: MessageResponseSerializer,
            400: OpenApiResponse(description="Validation failed."),
            401: OpenApiResponse(description="Authentication required."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_auth_event(request, AuthEvent.Event.PASSWORD_CHANGED, user=request.user)
        return Response(
            {"message": "Password changed successfully. Please sign in again."},
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Request password reset",
        description="Sends password reset instructions if the account exists.",
        request=PasswordResetRequestSerializer,
        responses={
            200: MessageResponseSerializer,
            400: OpenApiResponse(description="Validation failed."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            send_password_reset_email(user, request=request)
            log_auth_event(request, AuthEvent.Event.PASSWORD_RESET_REQUESTED, user=user)
        return Response(
            {"message": "If the account exists, password reset instructions have been sent."},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Confirm password reset",
        description="Validates the password reset token and sets a new password.",
        request=PasswordResetConfirmSerializer,
        responses={
            200: MessageResponseSerializer,
            400: OpenApiResponse(description="UID, token, or password is invalid."),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = PasswordResetConfirmSerializer(data=request.data or request.query_params)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_auth_event(request, AuthEvent.Event.PASSWORD_RESET_COMPLETED, user=user)
        return Response({"message": "Password has been reset successfully."}, status=status.HTTP_200_OK)

    def get(self, request, *args, **kwargs):
        params = {
            "uid": request.query_params.get("uid", ""),
            "token": request.query_params.get("token", ""),
        }
        frontend_url = settings.DJANGO_FRONTEND_PASSWORD_RESET_URL
        if frontend_url:
            return HttpResponseRedirect(f"{frontend_url}?{urlencode(params)}")
        return HttpResponseRedirect(f"/password/reset/confirm?{urlencode(params)}")


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer

    @extend_schema(
        tags=["Profile"],
        summary="Get current user profile",
        responses={200: MeSerializer, 401: OpenApiResponse(description="Authentication required.")},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        tags=["Profile"],
        summary="Update current user profile",
        request=MeSerializer,
        responses={200: MeSerializer, 400: OpenApiResponse(description="Validation failed.")},
    )
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    @extend_schema(
        tags=["Profile"],
        summary="Partially update current user profile",
        request=MeSerializer,
        responses={200: MeSerializer, 400: OpenApiResponse(description="Validation failed.")},
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    def get_object(self):
        return self.request.user
