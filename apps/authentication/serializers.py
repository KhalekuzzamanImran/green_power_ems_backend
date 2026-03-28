from __future__ import annotations

from django.contrib.auth import authenticate, get_user_model, password_validation
from django.contrib.auth.models import update_last_login
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.authentication.tokens import email_verification_token_generator


User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "is_verified",
            "date_joined",
            "last_login",
        )
        read_only_fields = ("id", "email", "full_name", "is_verified", "date_joined", "last_login")


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "full_name", "is_verified")
        read_only_fields = ("id", "email", "full_name", "is_verified")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("email", "password", "password_confirm", "first_name", "last_name")

    def validate_email(self, value):
        return value.lower()

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        password_validation.validate_password(attrs["password"])
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)
        return user


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return value.lower()


class EmailVerificationConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()

    default_error_messages = {
        "invalid": "Invalid or expired verification token.",
    }

    def validate(self, attrs):
        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=user_id)
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            raise serializers.ValidationError({"uid": self.error_messages["invalid"]})

        if not email_verification_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": self.error_messages["invalid"]})

        attrs["user"] = user
        return attrs

    def save(self, **kwargs):
        user = self.validated_data["user"]
        if not user.is_verified:
            user.is_verified = True
            user.save(update_fields=["is_verified", "updated_at"])
        return user


class LoginSerializer(TokenObtainPairSerializer):
    username_field = User.USERNAME_FIELD

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email
        token["tv"] = user.token_version
        return token

    def validate(self, attrs):
        email = (attrs.get(User.USERNAME_FIELD) or "").lower()
        credentials = {
            User.USERNAME_FIELD: email,
            "password": attrs.get("password"),
        }
        self.user = authenticate(
            request=self.context.get("request"),
            **credentials,
        )
        if not self.user:
            raise AuthenticationFailed("Invalid credentials.", code="authorization")
        if not self.user.is_active:
            raise AuthenticationFailed("User account is disabled.", code="user_inactive")
        if not self.user.is_verified:
            raise AuthenticationFailed("Email address is not verified.", code="email_not_verified")
        refresh = self.get_token(self.user)
        data = {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }
        if api_settings.UPDATE_LAST_LOGIN:
            update_last_login(None, self.user)
        data["user"] = UserSerializer(self.user).data
        return data


class RefreshTokenSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        refresh = RefreshToken(attrs["refresh"])
        user_id = refresh.get("user_id")
        token_version = refresh.get("tv")

        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist as exc:
            raise AuthenticationFailed("User does not exist.", code="user_not_found") from exc

        if not user.is_active:
            raise AuthenticationFailed("User account is disabled.", code="user_inactive")
        if not user.is_verified:
            raise AuthenticationFailed("Email address is not verified.", code="email_not_verified")
        if token_version != user.token_version:
            raise AuthenticationFailed("Token is no longer valid.", code="token_not_valid")

        data = super().validate(attrs)
        self.user = user
        data["user"] = UserSerializer(user).data
        return data


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def save(self, **kwargs):
        token = RefreshToken(self.validated_data["refresh"])
        request_user = self.context["request"].user
        if str(token.get("user_id")) != str(request_user.pk):
            raise AuthenticationFailed("Refresh token does not belong to the authenticated user.")
        token.blacklist()


class LogoutAllSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=False, allow_blank=True)

    @transaction.atomic
    def save(self, **kwargs):
        user = self.context["request"].user
        user.token_version = F("token_version") + 1
        user.save(update_fields=["token_version"])
        user.refresh_from_db(fields=["token_version"])

        refresh_token = self.validated_data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                if str(token.get("user_id")) == str(user.pk):
                    token.blacklist()
            except Exception:
                pass
        return user


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["old_password"]):
            raise serializers.ValidationError({"old_password": "Current password is incorrect."})
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": "Passwords do not match."})
        password_validation.validate_password(attrs["new_password"], user=user)
        return attrs

    @transaction.atomic
    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.last_password_change_at = timezone.now()
        user.token_version += 1
        user.save(update_fields=["password", "last_password_change_at", "token_version"])
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return value.lower()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    default_error_messages = {
        "invalid_uid": "Invalid user identifier.",
        "invalid_token": "Invalid or expired reset token.",
    }

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": "Passwords do not match."})

        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=user_id)
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            raise serializers.ValidationError({"uid": self.error_messages["invalid_uid"]})

        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": self.error_messages["invalid_token"]})

        password_validation.validate_password(attrs["new_password"], user=user)
        attrs["user"] = user
        return attrs

    @transaction.atomic
    def save(self, **kwargs):
        user = self.validated_data["user"]
        user.set_password(self.validated_data["new_password"])
        user.last_password_change_at = timezone.now()
        user.token_version += 1
        user.save(update_fields=["password", "last_password_change_at", "token_version"])
        return user
