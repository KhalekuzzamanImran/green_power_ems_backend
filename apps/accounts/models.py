from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

from apps.core.models import BaseModel
from apps.accounts.managers import CustomUserManager

# Create your models here.
class CustomUser(AbstractBaseUser, PermissionsMixin, BaseModel):
    email = models.EmailField(_("Email"), unique=True)
    first_name = models.CharField(_("First Name"), max_length=64, blank=True, null=True)
    last_name = models.CharField(_("Last Name"), max_length=64, blank=True, null=True)
    is_active = models.BooleanField(
        default=True,
        help_text="Mark as inactive instead of deleting to preserve historical data."
    )
    is_staff = models.BooleanField(
        default=False,
        help_text=_("Designates whether the user can log into this admin site."),
    )
    is_verified = models.BooleanField(default=False)
    date_joined = models.DateTimeField(_("date joined"), default=timezone.now)
    last_password_change_at = models.DateTimeField(default=timezone.now)
    token_version = models.PositiveIntegerField(default=0)
    token_version = models.PositiveIntegerField(default=0)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("user")
        verbose_name_plural = _("users")

    def __str__(self) -> str:
        return self.email
    
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

