from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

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
    exclude = ("payment_proof",)
    readonly_fields = ("payment_date", "receipt")
    ordering = (
        "-payment_date",
    )

    @admin.display(description="Receipt")
    def receipt(self, payment):
        if not payment.payment_proof:
            return "-"
        return format_html(
            '<a href="{}" target="_blank">View receipt</a>',
            reverse("fees:payment_receipt", args=[payment.pk]),
        )

    def has_add_permission(self, request):
        return False