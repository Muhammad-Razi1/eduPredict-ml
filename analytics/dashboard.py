"""Role-based dashboards with ML summaries (server-rendered + Plotly charts)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.shortcuts import redirect, render

from analytics.ml.predict import anomaly_score, dropout_risk_probability, predicted_grade

from students.models import Course, Enrollment, Student


@login_required
def dashboard(request):
    user = request.user
    if user.role == "student":
        return _student_dashboard(request)
    if user.role == "teacher":
        return _teacher_dashboard(request)
    if user.role in ("analyst", "admin") or user.is_superuser:
        return _analyst_dashboard(request)
    messages.info(request, "No role-specific dashboard is configured yet.")
    return redirect("profile")


def _student_dashboard(request):
    try:
        stud = request.user.student_profile
    except Student.DoesNotExist:
        messages.warning(request, "Link your account to a Student profile to see this dashboard.")
        return redirect("profile")

    enrollments = Enrollment.objects.filter(student=stud).select_related("course").order_by(
        "-semester",
        "course__code",
    )

    rows = []
    for en in enrollments:
        pred = predicted_grade(stud.pk, en.course_id)
        rows.append(
            {
                "enrollment": en,
                "predicted_grade": pred,
            },
        )

    dp = dropout_risk_probability(stud.pk)
    ctx = {
        "student": stud,
        "dropout_prob": dp,
        "dropout_pct": round(dp * 100, 1) if dp is not None else None,
        "anomaly_score": anomaly_score(stud.pk),
        "enrollment_rows": rows,
    }
    return render(request, "analytics/dashboard_student.html", ctx)


def _teacher_dashboard(request):
    courses = list(Course.objects.filter(teacher=request.user).order_by("code"))
    risk_rows = []
    for course in courses:
        for en in Enrollment.objects.filter(course=course).select_related("student__user"):
            sid = en.student_id
            risk = dropout_risk_probability(sid)
            risk_rows.append(
                {
                    "student": en.student,
                    "course": course,
                    "semester": en.semester,
                    "grade": en.grade,
                    "risk": risk,
                },
            )
    risk_rows.sort(
        key=lambda r: (
            r["risk"] is None,
            -(r["risk"] or 0),
            r["student"].user.username,
        ),
    )

    ctx = {
        "courses": courses,
        "risk_rows": risk_rows[:80],
        "risk_truncated": len(risk_rows) > 80,
    }
    return render(request, "analytics/dashboard_teacher.html", ctx)


def _analyst_dashboard(request):
    n_students = Student.objects.count()
    n_courses = Course.objects.count()
    n_enrollments = Enrollment.objects.count()
    graded = Enrollment.objects.filter(grade__isnull=False)
    avg_grade = graded.aggregate(v=Avg("grade"))["v"]

    ctx = {
        "n_students": n_students,
        "n_courses": n_courses,
        "n_enrollments": n_enrollments,
        "n_graded": graded.count(),
        "avg_grade": float(avg_grade) if avg_grade is not None else None,
    }
    return render(request, "analytics/dashboard_analyst.html", ctx)
