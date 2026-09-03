from django.contrib import admin
from .models import FeeStructure, Payment


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):

    list_display = (
        "department",
        "semester",
        "academic_year",
        "semester_fee",
        "is_active",
    )

    list_filter = (
        "department",
        "semester",
        "academic_year",
        "is_active",
    )

    search_fields = (
        "department",
        "academic_year",
    )

    ordering = (
        "department",
        "semester",
        "-academic_year",
    )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "semester",
        "amount",
        "payment_date",
        "payment_method",
        "status",
    )

    list_filter = (
        "semester",
        "payment_method",
        "payment_date",
        "status",
    )

    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
        "transaction_id",
    )

    autocomplete_fields = ("student",)
    date_hierarchy = "payment_date"
    list_per_page = 50
    readonly_fields = ("payment_date",)
    ordering = (
        "-payment_date",
    )

    def has_add_permission(self, request):
        return False