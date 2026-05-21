"""Load CSV rows into EduPredict tables using Pandas."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pandas as pd

from students.models import AttendanceRecord, Course, Enrollment, LMSActivity, Student


def _student_from_row(row: pd.Series, by_username: dict[str, Student], by_external: dict[str, Student]) -> Student | None:
    raw_u = row.get("student_username")
    if raw_u is not None and not (isinstance(raw_u, float) and pd.isna(raw_u)):
        key = str(raw_u).strip().lower()
        if key:
            return by_username.get(key)
    raw_e = row.get("external_id")
    if raw_e is not None and not (isinstance(raw_e, float) and pd.isna(raw_e)):
        key = str(raw_e).strip()
        if key:
            return by_external.get(key)
    return None


def _course_from_cell(raw: Any, by_code: dict[str, Course]) -> Course | None:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    return by_code.get(str(raw).strip().upper())


def _as_bool_present(raw: Any) -> bool:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return False
    s = str(raw).strip().lower()
    return s in ("1", "true", "t", "yes", "y", "present", "p")


def _as_positive_int(raw: Any, default: int = 0) -> int:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return default
    try:
        return max(0, int(round(float(raw))))
    except (TypeError, ValueError):
        return default


def _as_grade(raw: Any) -> Decimal | None:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    s = str(raw).strip()
    if s == "":
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _require_student_identifier_columns(df: pd.DataFrame) -> None:
    if "student_username" not in df.columns and "external_id" not in df.columns:
        raise ValueError("CSV must include a student_username column and/or external_id.")


def load_student_course_caches() -> tuple[dict[str, Student], dict[str, Student], dict[str, Course]]:
    by_username = {s.user.username.lower(): s for s in Student.objects.select_related("user").iterator()}
    by_external = {
        s.external_id: s
        for s in Student.objects.exclude(external_id="").iterator()
        if s.external_id
    }
    by_course = {c.code.upper(): c for c in Course.objects.iterator()}
    return by_username, by_external, by_course


def parse_attendance_csv(path: Path | str) -> dict[str, Any]:
    path = Path(path)
    df = _normalize_columns(pd.read_csv(path))
    need = {"course_code", "date", "present"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    _require_student_identifier_columns(df)

    by_u, by_e, by_c = load_student_course_caches()
    errors: list[str] = []
    created = updated = 0

    for row_num, (_, row) in enumerate(df.iterrows(), start=2):
        student = _student_from_row(row, by_u, by_e)
        if student is None:
            errors.append(f"Line {row_num}: no Student matched student_username / external_id.")
            continue
        course = _course_from_cell(row["course_code"], by_c)
        if course is None:
            errors.append(f"Line {row_num}: unknown course_code {row['course_code']!r}.")
            continue
        dt = pd.to_datetime(row["date"], errors="coerce")
        if pd.isna(dt):
            errors.append(f"Line {row_num}: invalid date {row['date']!r}.")
            continue
        day = dt.date()
        present = _as_bool_present(row["present"])
        _, was_created = AttendanceRecord.objects.update_or_create(
            student=student,
            course=course,
            date=day,
            defaults={"present": present},
        )
        if was_created:
            created += 1
        else:
            updated += 1

    return {"kind": "attendance", "rows": len(df), "created": created, "updated": updated, "errors": errors}


def parse_lms_csv(path: Path | str) -> dict[str, Any]:
    path = Path(path)
    df = _normalize_columns(pd.read_csv(path))
    need = {"course_code", "date", "minutes_active", "clicks"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    _require_student_identifier_columns(df)

    by_u, by_e, by_c = load_student_course_caches()
    errors: list[str] = []
    created = updated = 0

    for row_num, (_, row) in enumerate(df.iterrows(), start=2):
        student = _student_from_row(row, by_u, by_e)
        if student is None:
            errors.append(f"Line {row_num}: no Student matched student_username / external_id.")
            continue
        course = _course_from_cell(row["course_code"], by_c)
        if course is None:
            errors.append(f"Line {row_num}: unknown course_code {row['course_code']!r}.")
            continue
        dt = pd.to_datetime(row["date"], errors="coerce")
        if pd.isna(dt):
            errors.append(f"Line {row_num}: invalid date {row['date']!r}.")
            continue
        day = dt.date()
        minutes = _as_positive_int(row["minutes_active"])
        clicks = _as_positive_int(row["clicks"])
        _, was_created = LMSActivity.objects.update_or_create(
            student=student,
            course=course,
            date=day,
            defaults={"minutes_active": minutes, "clicks": clicks},
        )
        if was_created:
            created += 1
        else:
            updated += 1

    return {"kind": "lms", "rows": len(df), "created": created, "updated": updated, "errors": errors}


def parse_enrollment_csv(path: Path | str) -> dict[str, Any]:
    path = Path(path)
    df = _normalize_columns(pd.read_csv(path))
    need = {"course_code", "semester"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    _require_student_identifier_columns(df)

    by_u, by_e, by_c = load_student_course_caches()
    errors: list[str] = []
    created = updated = 0
    has_grade_col = "grade" in df.columns

    for row_num, (_, row) in enumerate(df.iterrows(), start=2):
        student = _student_from_row(row, by_u, by_e)
        if student is None:
            errors.append(f"Line {row_num}: no Student matched student_username / external_id.")
            continue
        course = _course_from_cell(row["course_code"], by_c)
        if course is None:
            errors.append(f"Line {row_num}: unknown course_code {row['course_code']!r}.")
            continue
        semester = str(row["semester"]).strip()
        if not semester:
            errors.append(f"Line {row_num}: empty semester.")
            continue

        defaults: dict[str, Any] = {}
        if has_grade_col:
            raw_g = row["grade"]
            if raw_g is None or (isinstance(raw_g, float) and pd.isna(raw_g)) or str(raw_g).strip() == "":
                defaults["grade"] = None
            else:
                grade = _as_grade(raw_g)
                if grade is None:
                    errors.append(f"Line {row_num}: invalid grade {raw_g!r}.")
                    continue
                defaults["grade"] = grade

        _, was_created = Enrollment.objects.update_or_create(
            student=student,
            course=course,
            semester=semester,
            defaults=defaults,
        )
        if was_created:
            created += 1
        else:
            updated += 1

    return {"kind": "enrollment", "rows": len(df), "created": created, "updated": updated, "errors": errors}


def run_parser(kind: str, path: Path) -> dict[str, Any]:
    if kind == "attendance":
        return parse_attendance_csv(path)
    if kind == "lms":
        return parse_lms_csv(path)
    if kind == "enrollment":
        return parse_enrollment_csv(path)
    raise ValueError(f"Unknown dataset type: {kind!r}")
