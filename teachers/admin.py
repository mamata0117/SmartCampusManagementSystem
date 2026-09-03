from django.contrib import admin

from .models import Teacher, Subject, TeacherAssignment


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):

    list_display = (
        "teacher_id",
        "first_name",
        "last_name",
        "department",
        "role",
        "phone",
        "status",
    )
    list_filter = (
        "department",
        "role",
        "status",
    )
    search_fields = (
        "teacher_id",
        "first_name",
        "last_name",
        "email",
        "phone",
    )
    autocomplete_fields = ("user",)
    list_per_page = 50
    fieldsets = (
        (
            "Identity",
            {
                "fields": (
                    "teacher_id",
                    "user",
                    "first_name",
                    "last_name",
                    "email",
                    "phone",
                    "date_of_birth",
                    "blood_group",
                )
            },
        ),
        (
            "Academic",
            {
                "fields": (
                    "department",
                    "role",
                    "qualification",
                    "specialization",
                    "joining_date",
                    "status",
                    "address",
                )
            },
        ),
        (
            "Salary",
            {
                "fields": (
                    "salary",
                    "salary_type",
                )
            },
        ),
    )


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):

    list_display = (
        "subject_code",
        "subject_name",
        "department",
        "semester",
        "credit_hours",
    )
    list_filter = (
        "department",
        "semester",
    )
    search_fields = (
        "subject_code",
        "subject_name",
    )
    list_per_page = 50


@admin.register(TeacherAssignment)
class TeacherAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        "teacher",
        "subject",
        "academic_year",
    )
    list_filter = (
        "academic_year",
        "subject__department",
        "subject__semester",
    )
    search_fields = (
        "teacher__teacher_id",
        "teacher__first_name",
        "teacher__last_name",
        "subject__subject_code",
        "subject__subject_name",
    )
    autocomplete_fields = (
        "teacher",
        "subject",
    )
    list_per_page = 50
