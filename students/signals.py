"""Keep `Student` profiles in sync when staff assign role `student` on a User."""

from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Student

User = get_user_model()


@receiver(post_save, sender=User)
def ensure_student_profile(sender, instance, **kwargs):
    """Every account with role `student` gets a linked `Student` row for enrollments, etc."""
    if instance.role != "student":
        return
    Student.objects.get_or_create(user=instance)
