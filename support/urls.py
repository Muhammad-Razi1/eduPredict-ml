from django.urls import path

from . import views

urlpatterns = [
    path("", views.ticket_list, name="support_ticket_list"),
    path("new/", views.ticket_create, name="support_ticket_new"),
]
