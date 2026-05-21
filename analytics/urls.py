from django.urls import path

from . import chart_api, dashboard, views

urlpatterns = [
    path("ml-status/", views.ml_status, name="analytics_ml_status"),
    path("dashboard/", dashboard.dashboard, name="analytics_dashboard"),
    path(
        "api/charts/student-attendance/",
        chart_api.student_attendance_chart,
        name="analytics_chart_student_attendance",
    ),
    path(
        "api/charts/teacher-grades/",
        chart_api.teacher_grade_bar_chart,
        name="analytics_chart_teacher_grades",
    ),
    path(
        "api/charts/analyst-grades/",
        chart_api.analyst_grade_histogram,
        name="analytics_chart_analyst_grades",
    ),
]
