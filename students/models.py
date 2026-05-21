from django.conf import settings
from django.db import models


class Student(models.Model):
    """Learner linked 1:1 to a login (`accounts.User`)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    external_id = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
        help_text="Optional ID from your institution or LMS import.",
    )

    class Meta:
        ordering = ["user__username"]

    def __str__(self):
        name = self.user.get_full_name().strip()
        return name or self.user.username


class Course(models.Model):
    """A taught module students can enroll in."""

    code = models.CharField(max_length=32, unique=True)
    title = models.CharField(max_length=200)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="courses_teaching",
        limit_choices_to=models.Q(role="teacher"),
        help_text='Only users with role "teacher" are selectable.',
    )

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} — {self.title}"


class Enrollment(models.Model):
    """Student × course for a given term, with an optional grade."""

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    semester = models.CharField(
        max_length=32,
        help_text='e.g. "2026-Spring"',
    )
    grade = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Numeric grade if available.",
    )

    class Meta:
        ordering = ["-semester", "course__code"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course", "semester"],
                name="students_enrollment_unique_per_semester",
            ),
        ]

    def __str__(self):
        return f"{self.student} — {self.course.code} ({self.semester})"


class AttendanceRecord(models.Model):
    """One row per student × course × calendar day."""

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="attendance",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    date = models.DateField()
    present = models.BooleanField(default=True)

    class Meta:
        ordering = ["-date", "course__code"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course", "date"],
                name="students_attendance_unique_per_day",
            ),
        ]

    def __str__(self):
        status = "present" if self.present else "absent"
        return f"{self.student} — {self.course.code} {self.date} ({status})"


class LMSActivity(models.Model):
    """Aggregated LMS engagement for one student × course × day."""

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="lms_activity",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="lms_activity",
    )
    date = models.DateField()
    minutes_active = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-date", "course__code"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course", "date"],
                name="students_lms_activity_unique_per_day",
            ),
        ]

    def __str__(self):
        return f"{self.student} — {self.course.code} {self.date}"
