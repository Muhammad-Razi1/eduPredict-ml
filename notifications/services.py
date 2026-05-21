"""Side-effects such as automated alerts after ML training."""

from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from students.models import Student

from .models import Notification

ALERT_PREFIX = "[EduPredict risk alert]"


def notify_high_dropout_risk_after_training(threshold: float = 0.55) -> int:
    """Create in-app notifications for students whose proxy dropout score exceeds ``threshold``.

    Skips spam: no new unread alert with the same prefix in the last ~20 hours for that user.
    Call after ``train_models`` so ``dropout_risk_probability`` reads fresh weights.
    """
    from analytics.ml.predict import dropout_risk_probability

    window_start = timezone.now() - timedelta(hours=20)
    created = 0

    for student in Student.objects.select_related("user").iterator():
        prob = dropout_risk_probability(student.pk)
        if prob is None or prob < threshold:
            continue

        user = student.user
        already = Notification.objects.filter(
            user=user,
            read_at__isnull=True,
            message__startswith=ALERT_PREFIX,
            created_at__gte=window_start,
        ).exists()
        if already:
            continue

        Notification.objects.create(
            user=user,
            level=Notification.LEVEL_WARNING,
            message=(
                f"{ALERT_PREFIX} Estimated at-risk probability is about {prob:.0%}. "
                "Review your dashboard and speak with your instructor if needed."
            ),
        )
        created += 1

    return created
