"""Aggregate ORM rows into pandas matrices for sklearn."""

from __future__ import annotations

import numpy as np
import pandas as pd
from django.db.models import Avg, Count, Q

from students.models import AttendanceRecord, Enrollment, LMSActivity, Student

STUDENT_FEATURE_COLS = ["attendance_rate", "avg_minutes", "avg_clicks", "avg_grade"]
GRADE_FEATURE_COLS = ["attendance_rate", "avg_minutes", "avg_clicks"]


def student_training_frame() -> pd.DataFrame:
    """One row per Student (classification / anomaly features)."""
    ids = list(Student.objects.values_list("pk", flat=True))
    if not ids:
        return pd.DataFrame()

    base = pd.DataFrame({"student_id": ids})

    att_rows = list(
        AttendanceRecord.objects.values("student_id")
        .annotate(n=Count("pk"), present_n=Count("pk", filter=Q(present=True)))
        .iterator(),
    )
    if att_rows:
        att_df = pd.DataFrame(att_rows)
        att_df["attendance_rate"] = np.where(att_df["n"] > 0, att_df["present_n"] / att_df["n"], np.nan)
        att_small = att_df[["student_id", "attendance_rate"]]
    else:
        att_small = pd.DataFrame(columns=["student_id", "attendance_rate"])

    lms_rows = list(
        LMSActivity.objects.values("student_id")
        .annotate(
            avg_minutes=Avg("minutes_active"),
            avg_clicks=Avg("clicks"),
        )
        .iterator(),
    )
    if lms_rows:
        lms_df = pd.DataFrame(lms_rows)
    else:
        lms_df = pd.DataFrame(columns=["student_id", "avg_minutes", "avg_clicks"])

    grade_rows = list(
        Enrollment.objects.filter(grade__isnull=False)
        .values("student_id")
        .annotate(avg_grade=Avg("grade"))
        .iterator(),
    )
    if grade_rows:
        gr_df = pd.DataFrame(grade_rows)
    else:
        gr_df = pd.DataFrame(columns=["student_id", "avg_grade"])

    df = base.merge(att_small, on="student_id", how="left")
    df = df.merge(lms_df, on="student_id", how="left")
    df = df.merge(gr_df, on="student_id", how="left")

    df["avg_minutes"] = df["avg_minutes"].fillna(0.0)
    df["avg_clicks"] = df["avg_clicks"].fillna(0.0)

    return df


def add_dropout_proxy(df: pd.DataFrame) -> pd.DataFrame:
    """Synthetic binary label for demos — no real dropout column in DB yet."""
    out = df.copy()
    med = out["avg_grade"].median(skipna=True)
    if pd.isna(med):
        med = 70.0
    grade_filled = out["avg_grade"].fillna(med)
    out["at_risk"] = (
        ((out["attendance_rate"].fillna(0.5) < 0.72) & (out["avg_minutes"] < 28))
        | (grade_filled < 58)
    ).astype(int)
    return out


def enrollment_grade_training_frame() -> pd.DataFrame:
    """Graded enrollments + course-level attendance/LMS averages."""
    en_rows = list(
        Enrollment.objects.filter(grade__isnull=False).values(
            "pk",
            "student_id",
            "course_id",
            "grade",
        ).iterator(),
    )
    if not en_rows:
        return pd.DataFrame()

    eng = pd.DataFrame(en_rows)

    att = pd.DataFrame(
        list(AttendanceRecord.objects.values("student_id", "course_id", "present")),
    )
    if att.empty:
        eng["attendance_rate"] = np.nan
    else:
        g1 = (
            att.groupby(["student_id", "course_id"], as_index=False)["present"]
            .mean()
            .rename(columns={"present": "attendance_rate"})
        )
        eng = eng.merge(g1, on=["student_id", "course_id"], how="left")

    lms = pd.DataFrame(
        list(LMSActivity.objects.values("student_id", "course_id", "minutes_active", "clicks")),
    )
    if lms.empty:
        eng["avg_minutes"] = np.nan
        eng["avg_clicks"] = np.nan
    else:
        g2 = (
            lms.groupby(["student_id", "course_id"], as_index=False)
            .agg(avg_minutes=("minutes_active", "mean"), avg_clicks=("clicks", "mean"))
        )
        eng = eng.merge(g2, on=["student_id", "course_id"], how="left")

    eng["grade"] = eng["grade"].astype(float)
    return eng


def student_inference_row(student_id: int) -> pd.DataFrame | None:
    df = student_training_frame()
    row = df.loc[df["student_id"] == student_id]
    if row.empty:
        return None
    return row[STUDENT_FEATURE_COLS].copy()


def course_pair_features(student_id: int, course_id: int) -> pd.DataFrame:
    """Single-row frame used by the grade regressor at inference time."""
    att_qs = AttendanceRecord.objects.filter(student_id=student_id, course_id=course_id)
    n = att_qs.count()
    att_rate = att_qs.filter(present=True).count() / n if n else np.nan

    agg = LMSActivity.objects.filter(student_id=student_id, course_id=course_id).aggregate(
        avg_minutes=Avg("minutes_active"),
        avg_clicks=Avg("clicks"),
    )

    return pd.DataFrame(
        [
            {
                "attendance_rate": att_rate,
                "avg_minutes": agg["avg_minutes"],
                "avg_clicks": agg["avg_clicks"],
            },
        ],
    )
