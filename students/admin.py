from django.contrib import admin, messages
from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_id",
        "roll_number",
        "first_name",
        "last_name",
        "email",
        "department",
        "semester",
        "status",
    )
    search_fields = (
        "student_id",
        "roll_number",
        "first_name",
        "last_name",
        "email",
    )
    list_filter = (
        "department",
        "semester",
        "status",
    )
    autocomplete_fields = ("user",)
    list_per_page = 50
    ordering = ("student_id",)
    fieldsets = (
        (
            "Identity",
            {
                "fields": (
                    "student_id",
                    "roll_number",
                    "user",
                    "first_name",
                    "last_name",
                    "email",
                    "phone",
                    "blood_group",
                    "date_of_birth",
                )
            },
        ),
        (
            "Academic",
            {
                "fields": (
                    "department",
                    "semester",
                    "status",
                    "admission_date",
                    "leaving_date",
                )
            },
        ),
        (
            "Address",
            {
                "fields": (
                    "permanent_address",
                    "temporary_address",
                )
            },
        ),
        (
            "Guardian",
            {
                "fields": (
                    "guardian_name",
                    "guardian_relationship",
                    "guardian_phone",
                    "guardian_occupation",
                )
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.initial_password:
            messages.warning(
                request,
                f"Login: {obj.user.username} / {obj.initial_password} "
                "- write this password down now, it will not be shown again.",
            )
