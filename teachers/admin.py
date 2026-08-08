from django.contrib import admin

from .models import Teacher, Subject, TeacherAssignment


# =================================================
# TEACHER ADMIN
# =================================================

@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):

    list_display = (
        "teacher_id",
        "first_name",
        "last_name",
        "department",
        "role",
        "qualification",
        "phone",
        "date_of_birth",
        "age",
        "joining_date",
        "blood_group",
        "salary",
        "salary_type",
        "status",
    )

    list_filter = (
        "department",
        "role",
        "status",
        "salary_type",
        "blood_group",
    )

    search_fields = (
        "teacher_id",
        "first_name",
        "last_name",
        "email",
        "phone",
    )

    @admin.display(
        description="Age",
        ordering="date_of_birth"
    )
    def age(self, obj):

        age = obj.calculate_age()

        if age is not None:
            return f"{age} years"

        return "—"


# =================================================
# SUBJECT ADMIN
# =================================================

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


# =================================================
# TEACHER ASSIGNMENT ADMIN
# =================================================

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