from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "level", "preview", "created_at", "read_at")
    list_filter = ("level", "read_at")
    search_fields = ("user__username", "message")
    readonly_fields = ("created_at",)

    @staticmethod
    def preview(obj):
        return (obj.message[:80] + "…") if len(obj.message) > 80 else obj.message
