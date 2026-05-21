"""JSON payloads for Plotly.js (Chunk 7 dashboards)."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from students.models import AttendanceRecord, Course, Enrollment, Student


_FONT = "Inter, system-ui, sans-serif"
_SLATE_BODY = "#475569"
_SLATE_MUTED = "#64748b"
_SLATE_BORDER = "#e2e8f0"
_GRID = "rgba(148, 163, 184, 0.35)"


def _forbidden():
    return JsonResponse({"error": "forbidden"}, status=403)


def _empty_annotation(text: str) -> dict:
    return {
        "text": text,
        "xref": "paper",
        "yref": "paper",
        "x": 0.5,
        "y": 0.5,
        "showarrow": False,
        "font": {"family": _FONT, "size": 13, "color": _SLATE_MUTED},
    }


def _axis(title: str, *, dtick: float | None = None) -> dict:
    ax = {
        "title": {
            "text": title,
            "font": {"family": _FONT, "size": 12, "color": _SLATE_MUTED},
            "standoff": 12,
        },
        "gridcolor": _GRID,
        "zeroline": False,
        "showline": True,
        "linewidth": 1,
        "linecolor": _SLATE_BORDER,
        "mirror": False,
        "tickfont": {"family": _FONT, "size": 11, "color": _SLATE_MUTED},
    }
    if dtick is not None:
        ax["dtick"] = dtick
    return ax


def _layout(
    *,
    title: str | None,
    xaxis: dict,
    yaxis: dict,
    margin_top: int | None = None,
    hovermode: str = "closest",
) -> dict:
    top = margin_top if margin_top is not None else (52 if title else 28)
    layout = {
        "font": {"family": _FONT, "size": 13, "color": _SLATE_BODY},
        "margin": {"t": top, "b": 52, "l": 56, "r": 20},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(255,255,255,0.65)",
        "hovermode": hovermode,
        "hoverlabel": {
            "bgcolor": "#ffffff",
            "bordercolor": _SLATE_BORDER,
            "font": {"family": _FONT, "size": 12, "color": "#0f172a"},
        },
        "xaxis": xaxis,
        "yaxis": yaxis,
    }
    if title:
        layout["title"] = {
            "text": title,
            "font": {"family": _FONT, "size": 15, "color": "#0f172a"},
            "x": 0,
            "xanchor": "left",
            "pad": {"t": 4, "b": 8},
        }
    return layout


def _student(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return None
    try:
        return request.user.student_profile
    except Student.DoesNotExist:
        return None


@login_required
@require_GET
def student_attendance_chart(request):
    stud = _student(request)
    if stud is None:
        return _forbidden()

    start = timezone.now().date() - timedelta(days=35)
    rows = AttendanceRecord.objects.filter(student=stud, date__gte=start).values_list(
        "date",
        "present",
    )
    by_day: dict = defaultdict(lambda: [0, 0])
    for d, present in rows:
        by_day[d][1] += 1
        if present:
            by_day[d][0] += 1

    days_sorted = sorted(by_day.keys())
    xs = [d.isoformat() for d in days_sorted]
    ys = [
        (by_day[d][0] / by_day[d][1]) if by_day[d][1] else 0.0 for d in days_sorted
    ]

    if not xs:
        fig = {
            "data": [],
            "layout": {
                "annotations": [_empty_annotation("Import CSV or use Admin to add attendance.")],
                **_layout(
                    title="No attendance in this window",
                    xaxis=_axis(""),
                    yaxis=_axis(""),
                    margin_top=40,
                ),
            },
        }
        return JsonResponse(fig)

    fig = {
        "data": [
            {
                "x": xs,
                "y": ys,
                "type": "scatter",
                "mode": "lines+markers",
                "name": "Present rate",
                "line": {"color": "#4f46e5", "width": 2.5, "shape": "spline"},
                "fill": "tozeroy",
                "fillcolor": "rgba(79, 70, 229, 0.14)",
                "marker": {
                    "size": 8,
                    "color": "#6366f1",
                    "line": {"width": 2, "color": "#ffffff"},
                },
                "hovertemplate": "<b>%{x}</b><br>Present: %{y:.0%}<extra></extra>",
            },
        ],
        "layout": _layout(
            title="Daily attendance (last ~5 weeks)",
            xaxis={**_axis("Date"), "tickangle": -35},
            yaxis={**_axis("Present rate"), "tickformat": ".0%", "range": [0, 1.05]},
            hovermode="x unified",
        ),
    }
    return JsonResponse(fig)


@login_required
@require_GET
def teacher_grade_bar_chart(request):
    user = request.user
    if not user.is_authenticated or user.role != "teacher":
        return _forbidden()

    pairs = []
    for course in Course.objects.filter(teacher=user).order_by("code"):
        agg = Enrollment.objects.filter(course=course, grade__isnull=False).aggregate(
            avg_g=Avg("grade"),
        )
        val = agg["avg_g"]
        if val is not None:
            pairs.append((course.code, float(val)))

    if not pairs:
        fig = {
            "data": [],
            "layout": {
                "annotations": [_empty_annotation("Add grades in Admin or CSV ingestion.")],
                **_layout(
                    title="No graded enrollments yet",
                    xaxis=_axis(""),
                    yaxis=_axis(""),
                    margin_top=40,
                ),
            },
        }
        return JsonResponse(fig)

    codes, vals = zip(*pairs)
    fig = {
        "data": [
            {
                "x": list(codes),
                "y": list(vals),
                "type": "bar",
                "name": "Avg grade",
                "marker": {
                    "color": "rgba(99, 102, 241, 0.92)",
                    "line": {"color": "#4338ca", "width": 1},
                    "cornerradius": 6,
                },
                "hovertemplate": "<b>%{x}</b><br>Avg grade: %{y:.1f}<extra></extra>",
            },
        ],
        "layout": _layout(
            title="Average grade by course",
            xaxis=_axis("Course"),
            yaxis=_axis("Avg grade"),
        ),
    }
    return JsonResponse(fig)


@login_required
@require_GET
def analyst_grade_histogram(request):
    user = request.user
    if not user.is_authenticated:
        return _forbidden()
    if user.role not in ("analyst", "admin") and not user.is_superuser:
        return _forbidden()

    grades = [
        float(g)
        for g in Enrollment.objects.filter(grade__isnull=False).values_list("grade", flat=True)
    ]
    if not grades:
        fig = {
            "data": [],
            "layout": {
                **_layout(
                    title="No grades yet",
                    xaxis=_axis("Grade"),
                    yaxis=_axis("Count"),
                    margin_top=36,
                ),
            },
        }
        return JsonResponse(fig)

    fig = {
        "data": [
            {
                "x": grades,
                "type": "histogram",
                "name": "Enrollments",
                "xbins": {"size": 5},
                "marker": {
                    "color": "rgba(99, 102, 241, 0.88)",
                    "line": {"color": "#4338ca", "width": 1},
                },
                "hovertemplate": "<b>Count:</b> %{y}<br>Bin: %{x}<extra></extra>",
            },
        ],
        "layout": _layout(
            title=None,
            xaxis=_axis("Grade", dtick=10),
            yaxis=_axis("Count"),
            margin_top=16,
        ),
    }
    fig["layout"]["bargap"] = 0.08
    return JsonResponse(fig)
