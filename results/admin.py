from django.contrib import admin

from .models import Result


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "department",
        "semester",
        "subject_code",
        "subject_name",
        "credit_hours",
        "obtained_marks",
        "grade",
        "grade_point",
        "published",
    )

    list_filter = (
        "semester",
        "student__department",
        "grade",
        "published",
    )

    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
        "subject_code",
        "subject_name",
    )

    list_editable = (
        "published",
    )

    readonly_fields = (
        "grade",
        "grade_point",
        "created_at",
        "updated_at",
    )

    ordering = (
        "student__student_id",
        "semester",
        "subject_code",
    )

    fieldsets = (
        (
            "Student & Semester",
            {
                "fields": (
                    "student",
                    "semester",
                )
            },
        ),

        (
            "Subject Information",
            {
                "fields": (
                    "subject_code",
                    "subject_name",
                    "credit_hours",
                )
            },
        ),

        (
            "Marks",
            {
                "fields": (
                    "full_marks",
                    "obtained_marks",
                    "grade",
                    "grade_point",
                )
            },
        ),

        (
            "Publication",
            {
                "fields": (
                    "published",
                )
            },
        ),

        (
            "System Information",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
    )

    def department(self, obj):
        return obj.student.department

    department.short_description = "Department"