from django.test import TestCase
from django.contrib.admin.sites import AdminSite
from django.contrib.messages import get_messages
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory
from unittest.mock import patch

from apps.accounts.admin import CustomUserAdmin
from apps.accounts.forms import UserChangeForm, UserCreationForm
from apps.accounts.models import CustomUser


class CustomUserVerificationTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.admin_site = AdminSite()

    def _build_admin_request(self, path="/admin/accounts/customuser/add/"):
        request = self.factory.post(path)
        setattr(request, "session", self.client.session)
        messages = FallbackStorage(request)
        setattr(request, "_messages", messages)
        request.user = type("AdminRequestUser", (), {"has_perm": lambda self, perm: True})()
        return request

    def test_regular_user_is_not_verified_by_default(self):
        user = CustomUser.objects.create_user(
            email="user@example.com",
            password="StrongPass123!",
        )

        self.assertFalse(user.is_verified)

    def test_staff_user_created_via_manager_is_not_verified(self):
        user = CustomUser.objects.create_user(
            email="staff@example.com",
            password="StrongPass123!",
            is_staff=True,
        )

        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_verified)

    def test_superuser_is_verified(self):
        user = CustomUser.objects.create_superuser(
            email="admin@example.com",
            password="StrongPass123!",
        )

        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_verified)

    def test_admin_creation_form_keeps_staff_user_unverified(self):
        form = UserCreationForm(
            data={
                "email": "ops@example.com",
                "first_name": "Ops",
                "last_name": "Admin",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "is_staff": True,
                "is_superuser": False,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        form.save_m2m()

        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_verified)

    def test_admin_change_form_does_not_expose_is_verified(self):
        user = CustomUser.objects.create_user(
            email="editor@example.com",
            password="StrongPass123!",
        )

        form = UserChangeForm(
            data={
                "email": user.email,
                "password": user.password,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_active": True,
                "is_staff": True,
                "is_superuser": False,
            },
            instance=user,
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn("is_verified", form.fields)

    @patch("apps.accounts.admin.send_verification_email")
    def test_admin_add_sends_verification_email_for_regular_user(self, send_verification_email_mock):
        form = UserCreationForm(
            data={
                "email": "newuser@example.com",
                "first_name": "New",
                "last_name": "User",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "is_staff": False,
                "is_superuser": False,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        admin = CustomUserAdmin(CustomUser, self.admin_site)
        request = self._build_admin_request()

        admin.save_model(request, user, form, change=False)
        response = admin.response_add(request, user)

        send_verification_email_mock.assert_called_once_with(user, request=request)
        messages = [message.message for message in get_messages(request)]
        self.assertEqual(
            messages,
            [f"User {user.email} was created and the verification email was sent successfully."],
        )
        self.assertEqual(response.status_code, 302)

    @patch("apps.accounts.admin.send_verification_email")
    def test_admin_add_sends_verification_email_for_staff_user(self, send_verification_email_mock):
        form = UserCreationForm(
            data={
                "email": "staffer@example.com",
                "first_name": "Staff",
                "last_name": "User",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "is_staff": True,
                "is_superuser": False,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        admin = CustomUserAdmin(CustomUser, self.admin_site)
        request = self._build_admin_request()

        admin.save_model(request, user, form, change=False)

        send_verification_email_mock.assert_called_once_with(user, request=request)
        messages = [message.message for message in get_messages(request)]
        self.assertIn(
            f"User {user.email} was created and the verification email was sent successfully.",
            messages,
        )

    @patch("apps.accounts.admin.send_verification_email", side_effect=RuntimeError("SMTP connection failed"))
    def test_admin_add_shows_error_message_when_verification_email_fails(self, send_verification_email_mock):
        form = UserCreationForm(
            data={
                "email": "broken@example.com",
                "first_name": "Broken",
                "last_name": "Mail",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "is_staff": False,
                "is_superuser": False,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        admin = CustomUserAdmin(CustomUser, self.admin_site)
        request = self._build_admin_request()

        admin.save_model(request, user, form, change=False)

        send_verification_email_mock.assert_called_once_with(user, request=request)
        messages = [message.message for message in get_messages(request)]
        self.assertIn(
            f"User {user.email} was created, but the verification email could not be sent: SMTP connection failed",
            messages,
        )

    @patch("apps.accounts.admin.send_verification_email")
    def test_admin_add_sends_verification_email_for_superuser(self, send_verification_email_mock):
        form = UserCreationForm(
            data={
                "email": "alreadyverified@example.com",
                "first_name": "Already",
                "last_name": "Verified",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "is_staff": True,
                "is_superuser": True,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        admin = CustomUserAdmin(CustomUser, self.admin_site)
        request = self._build_admin_request()

        admin.save_model(request, user, form, change=False)

        send_verification_email_mock.assert_called_once_with(user, request=request)
        messages = [message.message for message in get_messages(request)]
        self.assertIn(
            f"User {user.email} was created and the verification email was sent successfully.",
            messages,
        )
