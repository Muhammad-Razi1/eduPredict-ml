from django.shortcuts import render

from accounts.decorators import role_required

from .models import Enrollment, Student


@role_required("student")
def my_courses(request):
    """Courses the logged-in student is enrolled in (from `Enrollment` rows)."""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        student = None

    enrollments = []
    if student is not None:
        enrollments = (
            Enrollment.objects.filter(student=student)
            .select_related("course")
            .order_by("-semester", "course__code")
        )

    return render(
        request,
        "students/my_courses.html",
        {
            "student_record": student,
            "enrollments": enrollments,
        },
    )
