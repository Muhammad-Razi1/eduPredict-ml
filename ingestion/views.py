"""CSV upload for admins / analysts (Chunk 5 — data ingestion)."""

from pathlib import Path
import time

from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.decorators import role_required

from .forms import DatasetUploadForm
from .parsers import run_parser


@role_required("admin", "analyst")
def upload_csv(request):
    """POST saves the file under MEDIA_ROOT/datasets/ then runs the matching parser."""
    form = DatasetUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        upload = form.cleaned_data["file"]
        kind = form.cleaned_data["dataset_type"]

        safe_name = Path(upload.name).name
        dest_dir = Path(settings.MEDIA_ROOT) / "datasets"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / f"{int(time.time())}_{safe_name}"

        with dest.open("wb") as out:
            for chunk in upload.chunks():
                out.write(chunk)

        try:
            summary = run_parser(kind, dest)
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect("ingestion_upload")
        except Exception as exc:
            messages.error(request, f"Import failed: {exc}")
            return redirect("ingestion_upload")

        messages.success(
            request,
            (
                f"Processed {summary['rows']} rows: {summary['created']} created, "
                f"{summary['updated']} updated."
            ),
        )
        errs = summary["errors"]
        if errs:
            cap = 15
            preview = "; ".join(errs[:cap])
            tail = f" …and {len(errs) - cap} more." if len(errs) > cap else ""
            messages.warning(request, f"{len(errs)} row(s) skipped: {preview}{tail}")

        return redirect("ingestion_upload")

    return render(request, "ingestion/upload.html", {"form": form})
