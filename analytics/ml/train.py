"""Train sklearn models from DB aggregates and save under MEDIA_ROOT/models/."""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from django.conf import settings
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from .features import (
    GRADE_FEATURE_COLS,
    STUDENT_FEATURE_COLS,
    add_dropout_proxy,
    enrollment_grade_training_frame,
    student_training_frame,
)


def models_directory() -> Path:
    p = Path(settings.MEDIA_ROOT) / "models"
    p.mkdir(parents=True, exist_ok=True)
    return p


def train_all() -> dict[str, str]:
    """Fit models when enough data exists; returns human-readable status lines."""
    out: dict[str, str] = {}
    mdir = models_directory()

    df_s = student_training_frame()
    if df_s is None or len(df_s) < 2:
        out["dropout"] = "skipped (< 2 students in DB)."
        out["anomaly"] = "skipped (< 2 students in DB)."
    else:
        df_y = add_dropout_proxy(df_s)
        X = df_y[STUDENT_FEATURE_COLS].copy()
        median_grade = X["avg_grade"].median()
        if pd.isna(median_grade):
            median_grade = 70.0
        X["avg_grade"] = X["avg_grade"].fillna(median_grade)
        y = df_y["at_risk"]

        can_dropout = len(df_s) >= 3 and y.nunique() >= 2
        if can_dropout:
            clf = Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="median")),
                    (
                        "model",
                        RandomForestClassifier(
                            n_estimators=120,
                            max_depth=6,
                            random_state=42,
                            class_weight="balanced",
                        ),
                    ),
                ],
            )
            clf.fit(X, y)
            joblib.dump(
                {
                    "pipeline": clf,
                    "feature_columns": STUDENT_FEATURE_COLS,
                    "note": "Binary risk uses demonstration proxy labels, not real outcomes.",
                },
                mdir / "dropout_risk.joblib",
            )
            out["dropout"] = f"trained on {len(df_s)} students."
        elif len(df_s) < 3:
            out["dropout"] = "skipped (need ≥3 students for stable classifier)."
        else:
            out["dropout"] = (
                "skipped (proxy labels single-class — mix attendance/LMS/grades across students)."
            )

        iso = IsolationForest(n_estimators=120, contamination="auto", random_state=42)
        iso.fit(X.values)
        joblib.dump(
            {
                "model": iso,
                "feature_columns": STUDENT_FEATURE_COLS,
                "median_grade_fill": float(median_grade),
            },
            mdir / "anomaly_detector.joblib",
        )
        out["anomaly"] = f"trained on {len(df_s)} students."

    df_e = enrollment_grade_training_frame()
    if df_e is None or len(df_e) < 2:
        out["grade"] = "skipped (< 2 graded enrollments)."
    else:
        Xe = df_e[GRADE_FEATURE_COLS].copy()
        ye = df_e["grade"]
        reg = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("model", RandomForestRegressor(n_estimators=120, max_depth=8, random_state=42)),
            ],
        )
        reg.fit(Xe, ye)
        joblib.dump(
            {
                "pipeline": reg,
                "feature_columns": GRADE_FEATURE_COLS,
                "note": "Predicts recorded grades from attendance/LMS averages per course.",
            },
            mdir / "grade_predictor.joblib",
        )
        out["grade"] = (
            f"trained on {len(df_e)} graded enrollments "
            "(very small samples are unreliable — aim for dozens later)."
        )

    return out
