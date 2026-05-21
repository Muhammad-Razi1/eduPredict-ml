from .models import Notification


def unread_notifications(request):
    if not request.user.is_authenticated:
        return {}
    n = Notification.objects.filter(user=request.user, read_at__isnull=True).count()
    return {"unread_notification_count": n}
