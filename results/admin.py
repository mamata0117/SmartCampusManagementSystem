from django.contrib import admin
from .models import Result, ResultConfig, ResultAuditLog


@admin.register(ResultConfig)
class ResultConfigAdmin(admin.ModelAdmin):
    list_display = (
        "program",
        "internal_weight",
        "external_weight",
        "internal_pass_percent",
        "external_pass_percent",
        "final_pass_percent",
    )
    search_fields = ("program",)


@admin.register(ResultAuditLog)
class ResultAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "action",
        "student",
        "subject",
        "attempt_number",
        "timestamp",
    )
    list_filter = (
        "action",
        "timestamp",
    )
    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
        "subject__subject_code",
    )
    readonly_fields = (
        "user",
        "action",
        "student",
        "subject",
        "attempt_number",
        "old_internal",
        "new_internal",
        "old_external",
        "new_external",
        "old_status",
        "new_status",
        "timestamp",
        "reason",
    )


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "student_department",
        "student_semester",
        "subject_code",
        "subject_name",
        "internal_marks",
        "external_marks",
        "obtained_marks",
        "grade",
        "grade_point",
        "status",
        "workflow_status",
    )

    list_filter = (
        "subject__semester",
        "student__department",
        "grade",
        "status",
        "workflow_status",
    )

    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
        "subject__subject_code",
        "subject__subject_name",
    )

    autocomplete_fields = (
        "student",
        "subject",
        "teacher",
    )

    list_per_page = 50

    readonly_fields = (
        "obtained_marks",
        "grade",
        "grade_point",
        "submitted_by",
        "submitted_at",
        "approved_by",
        "approved_at",
        "published_by",
        "published_at",
        "created_at",
        "updated_at",
    )

    ordering = (
        "student__student_id",
        "subject__semester",
        "subject__subject_code",
        "attempt_number",
    )

    fieldsets = (
        (
            "Student, Subject & Teacher",
            {
                "fields": (
                    "student",
                    "subject",
                    "teacher",
                    "academic_year",
                    "attempt_number",
                )
            },
        ),

        (
            "Marks & Evaluation",
            {
                "fields": (
                    "internal_marks",
                    "external_marks",
                    "max_internal",
                    "max_external",
                    "obtained_marks",
                    "grade",
                    "grade_point",
                    "status",
                )
            },
        ),

        (
            "Workflow & Auditing Logs",
            {
                "fields": (
                    "workflow_status",
                    "rejection_reason",
                    "submitted_by",
                    "submitted_at",
                    "approved_by",
                    "approved_at",
                    "published_by",
                    "published_at",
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

    @admin.display(ordering="student__department", description="Department")
    def student_department(self, obj):
        return obj.student.department

    @admin.display(ordering="student__semester", description="Student Semester")
    def student_semester(self, obj):
        return obj.student.semester

    @admin.display(ordering="subject__subject_code", description="Subject Code")
    def subject_code(self, obj):
        return obj.subject.subject_code

    @admin.display(ordering="subject__subject_name", description="Subject Name")
    def subject_name(self, obj):
        return obj.subject.subject_name

    @admin.display(ordering="subject__credit_hours", description="Credit Hours")
    def credit_hours(self, obj):
        return obj.subject.credit_hours