from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = (*DjangoUserAdmin.list_display, "role")
    list_filter = (*DjangoUserAdmin.list_filter, "role")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("EduPredict profile", {"fields": ("role", "institution", "phone")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("EduPredict profile", {"fields": ("role", "institution", "phone")}),
    )
