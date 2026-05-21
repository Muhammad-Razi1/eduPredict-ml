"""Load saved models and score rows from live DB features."""

from __future__ import annotations

from pathlib import Path

import joblib
from django.conf import settings

from .features import GRADE_FEATURE_COLS, course_pair_features, student_inference_row


def _models_dir() -> Path:
    return Path(settings.MEDIA_ROOT) / "models"


def _load(name: str):
    path = _models_dir() / name
    if not path.exists():
        return None
    return joblib.load(path)


def dropout_risk_probability(student_id: int) -> float | None:
    """P(at_risk) using proxy-trained classifier; None if model missing."""
    bundle = _load("dropout_risk.joblib")
    if bundle is None:
        return None
    row = student_inference_row(student_id)
    if row is None:
        return None
    pipe = bundle["pipeline"]
    proba_row = pipe.predict_proba(row)[0]
    classes = list(pipe.named_steps["model"].classes_)
    if 1 not in classes:
        return None
    return float(proba_row[classes.index(1)])


def anomaly_score(student_id: int) -> float | None:
    """IsolationForest decision_function (higher ≈ more typical). None if unavailable."""
    bundle = _load("anomaly_detector.joblib")
    if bundle is None:
        return None
    row = student_inference_row(student_id)
    if row is None:
        return None
    med_fill = bundle.get("median_grade_fill", 70.0)
    row = row.copy()
    row["avg_grade"] = row["avg_grade"].fillna(med_fill)
    model = bundle["model"]
    return float(model.decision_function(row.values)[0])


def predicted_grade(student_id: int, course_id: int) -> float | None:
    """Regression estimate for numeric grade in this course context."""
    bundle = _load("grade_predictor.joblib")
    if bundle is None:
        return None
    X = course_pair_features(student_id, course_id)[GRADE_FEATURE_COLS].copy()
    pipe = bundle["pipeline"]
    pred = pipe.predict(X)[0]
    return float(pred)
