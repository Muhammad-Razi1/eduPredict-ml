from pathlib import Path

from django.conf import settings
from django.shortcuts import render
from django.utils import timezone as dj_tz

from accounts.decorators import role_required

MODEL_FILES = [
    ("dropout_risk.joblib", "Dropout risk (proxy labels)"),
    ("grade_predictor.joblib", "Grade predictor"),
    ("anomaly_detector.joblib", "Anomaly detector (IsolationForest)"),
]


@role_required("admin", "analyst")
def ml_status(request):
    root = Path(settings.MEDIA_ROOT) / "models"
    rows = []
    zone = dj_tz.get_current_timezone()
    for fname, label in MODEL_FILES:
        p = root / fname
        exists = p.exists()
        mtime = None
        size_kb = None
        if exists:
            st = p.stat()
            size_kb = round(st.st_size / 1024, 1)
            mtime = dj_tz.datetime.fromtimestamp(st.st_mtime, tz=zone)
        rows.append(
            {
                "label": label,
                "filename": fname,
                "exists": exists,
                "size_kb": size_kb,
                "mtime": mtime,
            },
        )
    return render(request, "analytics/ml_status.html", {"models": rows})
