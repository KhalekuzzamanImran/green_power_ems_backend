from django.contrib import admin

from apps.authentication.models import AuthEvent


@admin.register(AuthEvent)
class AuthEventAdmin(admin.ModelAdmin):
    list_display = ("event", "user", "ip_address", "created_at")
    list_filter = ("event", "created_at")
    search_fields = ("user__email", "ip_address", "user_agent")
    readonly_fields = ("user", "event", "ip_address", "user_agent", "extra", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

