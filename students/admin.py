from django.contrib import admin

from .models import AttendanceRecord, Course, Enrollment, LMSActivity, Student


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("user", "external_id")
    search_fields = ("user__username", "user__email", "external_id")
    autocomplete_fields = ("user",)
    inlines = [EnrollmentInline]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "teacher")
    search_fields = ("code", "title")
    autocomplete_fields = ("teacher",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "semester", "grade")
    list_filter = ("semester", "course")
    search_fields = ("student__user__username", "course__code")
    autocomplete_fields = ("student", "course")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "date", "present")
    list_filter = ("present", "course", "date")
    search_fields = ("student__user__username", "course__code")
    autocomplete_fields = ("student", "course")
    date_hierarchy = "date"


@admin.register(LMSActivity)
class LMSActivityAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "date", "minutes_active", "clicks")
    list_filter = ("course", "date")
    search_fields = ("student__user__username", "course__code")
    autocomplete_fields = ("student", "course")
    date_hierarchy = "date"
