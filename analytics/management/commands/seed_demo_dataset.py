"""
Populate synthetic students/teachers/courses/enrollments/attendance/LMS so ML training has signal.

All rows use predictable prefixes so you can purge safely:

    python manage.py seed_demo_dataset --purge
    python manage.py seed_demo_dataset

Default password for seeded accounts: edupredict123
"""

from __future__ import annotations

import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from students.models import AttendanceRecord, Course, Enrollment, LMSActivity, Student

User = get_user_model()

USER_PREFIX = "EDPDEMO_"
COURSE_PREFIX = "EDPDEMO"
DEFAULT_PASSWORD = "edupredict123"


class Command(BaseCommand):
    help = "Insert EDPDEMO_* synthetic data suitable for train_models (multiple students & courses)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--purge",
            action="store_true",
            help=f"Delete users {USER_PREFIX}* (cascades enrollments/attendance/LMS) and courses {COURSE_PREFIX}*.",
        )
        parser.add_argument(
            "--no-train",
            action="store_true",
            help="Do not run train_models after seeding.",
        )

    def handle(self, *args, **options):
        if options["purge"]:
            self._purge()

        self._seed()

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo dataset ready. Log in any seeded student as USERNAME / password `{DEFAULT_PASSWORD}`.",
            ),
        )

        if not options["no_train"]:
            from analytics.ml.train import train_all
            from notifications.services import notify_high_dropout_risk_after_training

            self.stdout.write("Running train_models…")
            summary = train_all()
            for key, msg in summary.items():
                self.stdout.write(self.style.NOTICE(f"  {key}: {msg}"))
            n_alert = notify_high_dropout_risk_after_training()
            self.stdout.write(self.style.NOTICE(f"  high-risk alerts: {n_alert}"))

    def _purge(self) -> None:
        deleted_users, _ = User.objects.filter(username__startswith=USER_PREFIX).delete()
        deleted_courses, _ = Course.objects.filter(code__startswith=COURSE_PREFIX).delete()
        self.stdout.write(
            self.style.WARNING(
                f"Purge removed {deleted_users} user-related rows (cascade) and {deleted_courses} leftover demo courses.",
            ),
        )

    def _seed(self) -> None:
        rng = random.Random(42)
        today = timezone.now().date()

        teachers: list[User] = []
        for i in range(1, 4):
            teachers.append(self._ensure_user(f"{USER_PREFIX}teacher{i}", "teacher"))

        students_qs: list[Student] = []
        for i in range(1, 11):
            user = self._ensure_user(f"{USER_PREFIX}student{i}", "student")
            students_qs.append(Student.objects.get(user=user))

        course_specs = [
            ("EDPDEMO-CS101", "Intro Programming", 0),
            ("EDPDEMO-WEB", "Web Development", 1),
            ("EDPDEMO-MATH", "Applied Mathematics", 2),
            ("EDPDEMO-DATA", "Data Literacy", 0),
            ("EDPDEMO-BIZ", "Business IT", 1),
        ]
        courses: list[Course] = []
        for code, title, ti in course_specs:
            course, _ = Course.objects.get_or_create(
                code=code,
                defaults={"title": title, "teacher": teachers[ti]},
            )
            updated = False
            if course.title != title:
                course.title = title
                updated = True
            if course.teacher_id != teachers[ti].id:
                course.teacher = teachers[ti]
                updated = True
            if updated:
                course.save()
            courses.append(course)

        # Spread numeric grades so dropout proxy labels get both classes after train_models.
        target_grades = [93, 87, 78, 69, 61, 54, 46, 41, 91, 73]

        for idx, stud in enumerate(students_qs):
            target_grade = target_grades[idx % len(target_grades)]
            picks = rng.sample(courses, k=min(4, len(courses)))
            for j, co in enumerate(picks):
                swing = rng.randint(-8, 8)
                grade_val = max(36, min(99, target_grade + swing - j))
                Enrollment.objects.update_or_create(
                    student=stud,
                    course=co,
                    semester="2026-Spring",
                    defaults={"grade": grade_val},
                )

        att_objs: list[AttendanceRecord] = []
        lms_objs: list[LMSActivity] = []

        enrollments = Enrollment.objects.filter(
            student__user__username__startswith=USER_PREFIX,
        ).select_related("student", "course")

        for en in enrollments:
            grade_val = float(en.grade) if en.grade is not None else 72.0
            profile_att = 0.42 + (grade_val / 110.0) * 0.52
            profile_att = max(0.35, min(0.96, profile_att))

            for k in range(55):
                day = today - timedelta(days=k)
                present = rng.random() < profile_att + rng.uniform(-0.06, 0.06)
                present = present if rng.random() > 0.03 else not present
                att_objs.append(
                    AttendanceRecord(
                        student=en.student,
                        course=en.course,
                        date=day,
                        present=present,
                    ),
                )
                minutes_active = rng.randint(48, 110) if present else rng.randint(0, 25)
                clicks = rng.randint(55, 260) if present else rng.randint(5, 55)
                lms_objs.append(
                    LMSActivity(
                        student=en.student,
                        course=en.course,
                        date=day,
                        minutes_active=minutes_active,
                        clicks=clicks,
                    ),
                )

        AttendanceRecord.objects.bulk_create(att_objs, ignore_conflicts=True, batch_size=800)
        LMSActivity.objects.bulk_create(lms_objs, ignore_conflicts=True, batch_size=800)

        self.stdout.write(
            f"Queued ~{len(att_objs)} attendance + ~{len(lms_objs)} LMS rows "
            "(duplicates skipped via DB constraints if you re-run without --purge).",
        )

    def _ensure_user(self, username: str, role: str) -> User:
        email = f"{username.lower()}@demo.local"
        user, _created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "first_name": username.replace(USER_PREFIX, ""),
                "last_name": "Demo",
                "role": role,
            },
        )
        user.email = email
        user.role = role
        user.set_password(DEFAULT_PASSWORD)
        user.save()
        return user
