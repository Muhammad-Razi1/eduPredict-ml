"""
Generate large attendance + LMS CSVs from existing Enrollment rows.

Use when you want synthetic bulk data for demos without scraping external datasets.

Example::

    python manage.py generate_bulk_csv_demo --days 60 --output-dir seed_data/bulk_demo

Then use Upload CSV → Attendance / LMS with those files.
"""

from datetime import timedelta
import random
from pathlib import Path

import pandas as pd
from django.core.management.base import BaseCommand
from django.utils import timezone

from students.models import Enrollment


class Command(BaseCommand):
    help = "Write bulk attendance.csv + lms_activity.csv using enrollments already in the database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=21,
            help="How many calendar days of history per enrollment (default: 21).",
        )
        parser.add_argument(
            "--output-dir",
            type=str,
            default="seed_data/bulk_demo",
            help="Folder under project root for CSV output.",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=42,
            help="RNG seed for reproducible pseudo-random data.",
        )

    def handle(self, *args, **options):
        rng = random.Random(options["seed"])
        enrollments = list(
            Enrollment.objects.select_related("student__user", "course").all(),
        )
        if not enrollments:
            self.stderr.write(
                self.style.ERROR(
                    "No enrollments found. Add Courses and Enrollments in Admin first.",
                ),
            )
            return

        today = timezone.now().date()
        days_back = options["days"]

        attendance_rows = []
        lms_rows = []

        for en in enrollments:
            username = en.student.user.username
            code = en.course.code
            for i in range(days_back):
                day = today - timedelta(days=i)
                present = rng.random() < 0.88
                attendance_rows.append(
                    {
                        "student_username": username,
                        "course_code": code,
                        "date": day.isoformat(),
                        "present": 1 if present else 0,
                    },
                )
                minutes = rng.randint(20, 95) if present else rng.randint(0, 20)
                clicks = rng.randint(40, 250) if present else rng.randint(0, 40)
                lms_rows.append(
                    {
                        "student_username": username,
                        "course_code": code,
                        "date": day.isoformat(),
                        "minutes_active": minutes,
                        "clicks": clicks,
                    },
                )

        out = Path(options["output_dir"])
        out.mkdir(parents=True, exist_ok=True)

        att_path = out / "bulk_attendance.csv"
        lms_path = out / "bulk_lms_activity.csv"
        pd.DataFrame(attendance_rows).to_csv(att_path, index=False)
        pd.DataFrame(lms_rows).to_csv(lms_path, index=False)

        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {len(attendance_rows)} attendance rows → {att_path}\n"
                f"Wrote {len(lms_rows)} LMS rows → {lms_path}\n"
                f"(from {len(enrollments)} enrollment(s), last {days_back} days each)",
            ),
        )
