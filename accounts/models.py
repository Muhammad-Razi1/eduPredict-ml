from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLES = [
        ('admin', 'Administrator'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
        ('analyst', 'Analyst'),
    ]
    # Default admin: matches superuser/createsuperuser; admins pick another role on the register form.
    role = models.CharField(max_length=20, choices=ROLES, default='admin')
    institution = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"
