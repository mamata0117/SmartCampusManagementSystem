from django.contrib import admin

from .models import Attendance


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "assignment",
        "date",
        "status",
    )

    list_filter = (
        "date",
        "status",
        "assignment__subject__department",
        "assignment__subject__semester",
    )

    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
        "assignment__subject__subject_code",
        "assignment__subject__subject_name",
    )
    autocomplete_fields = (
        "student",
        "assignment",
    )
    date_hierarchy = "date"
    list_per_page = 50
    list_editable = (
        "status",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )