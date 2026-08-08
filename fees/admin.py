from django.contrib import admin
from .models import FeeStructure, Payment


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):

    list_display = (
        "department",
        "semester",
        "semester_fee",
    )

    list_filter = (
        "department",
        "semester",
    )

    search_fields = (
        "department",
    )

    ordering = (
        "department",
        "semester",
    )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "semester",
        "amount",
        "payment_date",
        "payment_method",
    )

    list_filter = (
        "semester",
        "payment_method",
        "payment_date",
    )

    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
    )

    ordering = (
        "-payment_date",
    )