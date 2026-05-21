from django.urls import path

from . import views

urlpatterns = [
    path("read-all/", views.notification_mark_all_read, name="notification_mark_all_read"),
    path("<int:pk>/read/", views.notification_mark_read, name="notification_mark_read"),
    path("", views.notification_list, name="notification_list"),
]
