from django.contrib import admin
from django.contrib import messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.http import quote

from apps.accounts.models import CustomUser
from apps.accounts.forms import UserCreationForm, UserChangeForm
from apps.authentication.services import send_verification_email


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    model = CustomUser

    list_display = (
        "email",
        "first_name",
        "last_name",
        "is_verified",
        "is_active",
        "is_staff",
        "created_at",
    )
    list_filter = ("is_staff", "is_active", "is_superuser", "groups")
    search_fields = ("email", "first_name", "last_name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "is_verified", "created_at", "updated_at", "last_login")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Profile",
            {
                "fields": (
                    "first_name",
                    "last_name",
                )
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_verified",
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (
            "Important dates",
            {
                "fields": (
                    "last_login",
                    "date_joined",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "password1", "password2", "is_staff", "is_superuser"),
            },
        ),
    )

    def save_form(self, request, form, change):
        if change:
            return super().save_form(request, form, change)
        return form.save()

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change:
            return

        if obj.is_verified:
            self.message_user(
                request,
                f"User {obj.email} was created already verified. No verification email was sent.",
                level=messages.WARNING,
            )
            return

        try:
            send_verification_email(obj, request=request)
        except Exception as exc:
            self.message_user(
                request,
                f"User {obj.email} was created, but the verification email could not be sent: {exc}",
                level=messages.ERROR,
            )
            return

        self.message_user(
            request,
            f"User {obj.email} was created and the verification email was sent successfully.",
            level=messages.SUCCESS,
        )

    def response_add(self, request, obj, post_url_continue=None):
        if "_popup" in request.POST:
            return super().response_add(request, obj, post_url_continue)

        opts = obj._meta
        change_url = reverse(
            f"admin:{opts.app_label}_{opts.model_name}_change",
            args=(quote(str(obj.pk)),),
            current_app=self.admin_site.name,
        )

        if "_addanother" in request.POST:
            return HttpResponseRedirect(request.path)

        if "_continue" in request.POST or "_saveasnew" in request.POST:
            return HttpResponseRedirect(change_url)

        return self.response_post_save_add(request, obj)
