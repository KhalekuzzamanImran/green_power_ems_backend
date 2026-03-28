import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AuthEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "event",
                    models.CharField(
                        choices=[
                            ("registered", "Registered"),
                            ("email_verified", "Email verified"),
                            ("login_success", "Login success"),
                            ("login_failed", "Login failed"),
                            ("token_refreshed", "Token refreshed"),
                            ("logout", "Logout"),
                            ("logout_all", "Logout all"),
                            ("password_changed", "Password changed"),
                            ("password_reset_requested", "Password reset requested"),
                            ("password_reset_completed", "Password reset completed"),
                            ("verification_resent", "Verification resent"),
                        ],
                        max_length=64,
                    ),
                ),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True)),
                ("user_agent", models.CharField(blank=True, max_length=255)),
                ("extra", models.JSONField(blank=True, default=dict)),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="auth_events",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="authevent",
            index=models.Index(fields=["event", "-created_at"], name="authenticat_event_adbd31_idx"),
        ),
        migrations.AddIndex(
            model_name="authevent",
            index=models.Index(fields=["user", "-created_at"], name="authenticat_user_id_5fa023_idx"),
        ),
    ]
