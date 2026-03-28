from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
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
from apps.authentication.services import log_auth_event, send_password_reset_email, send_verification_email
from apps.authentication.throttles import (
    AuthBurstRateThrottle,
    AuthSustainedRateThrottle,
    PasswordResetRateThrottle,
    VerificationRateThrottle,
)


User = get_user_model()


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthBurstRateThrottle, AuthSustainedRateThrottle]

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

    def post(self, request, *args, **kwargs):
        serializer = EmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user and not user.is_verified:
            send_verification_email(user, request=request)
            log_auth_event(request, AuthEvent.Event.VERIFICATION_RESENT, user=user)
        return Response(
            {"message": "If the account exists, a verification email has been sent."},
            status=status.HTTP_200_OK,
        )


class VerifyEmailConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [VerificationRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = EmailVerificationConfirmSerializer(data=request.data or request.query_params)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_auth_event(request, AuthEvent.Event.EMAIL_VERIFIED, user=user)
        return Response({"message": "Email verified successfully."}, status=status.HTTP_200_OK)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthBurstRateThrottle, AuthSustainedRateThrottle]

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

    def post(self, request, *args, **kwargs):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        log_auth_event(request, AuthEvent.Event.TOKEN_REFRESHED, user=serializer.user)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    throttle_classes = [AuthBurstRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = LogoutSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_auth_event(request, AuthEvent.Event.LOGOUT, user=request.user)
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class LogoutAllView(APIView):
    throttle_classes = [AuthBurstRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = LogoutAllSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_auth_event(request, AuthEvent.Event.LOGOUT_ALL, user=request.user)
        return Response({"message": "All active sessions have been revoked."}, status=status.HTTP_200_OK)


class PasswordChangeView(APIView):
    throttle_classes = [AuthBurstRateThrottle]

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

    def post(self, request, *args, **kwargs):
        serializer = PasswordResetConfirmSerializer(data=request.data or request.query_params)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_auth_event(request, AuthEvent.Event.PASSWORD_RESET_COMPLETED, user=user)
        return Response({"message": "Password has been reset successfully."}, status=status.HTTP_200_OK)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer

    def get_object(self):
        return self.request.user
