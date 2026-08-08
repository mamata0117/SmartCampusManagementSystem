from django.shortcuts import render
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from students.models import Student

from .forms import PaymentForm
from .models import FeeStructure, Payment


@login_required
def student_fee(request, student_id):

    student = get_object_or_404(
        Student,
        student_id=student_id
    )

    semester = student.semester

    fee_structure = get_object_or_404(
        FeeStructure,
        department=student.department,
        semester=semester
    )

    total_fee = fee_structure.semester_fee

    total_paid = (
        Payment.objects
        .filter(
            student=student,
            semester=semester
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0")
    )

    remaining = total_fee - total_paid

    if remaining <= 0:
        status = "PAID"
    elif total_paid > 0:
        status = "PARTIAL"
    else:
        status = "UNPAID"

    payments = Payment.objects.filter(
        student=student,
        semester=semester
    ).order_by("-payment_date", "-id")

    context = {
        "student": student,
        "fee_structure": fee_structure,
        "semester": semester,
        "total_fee": total_fee,
        "total_paid": total_paid,
        "remaining": remaining,
        "status": status,
        "payments": payments,
    }

    return render(
        request,
        "fees/student_fee.html",
        context
    )


@login_required
def make_payment(request, student_id):

    student = get_object_or_404(
        Student,
        student_id=student_id
    )

    semester = student.semester

    fee_structure = get_object_or_404(
        FeeStructure,
        department=student.department,
        semester=semester
    )

    total_fee = fee_structure.semester_fee

    total_paid = (
        Payment.objects
        .filter(
            student=student,
            semester=semester
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0")
    )

    remaining = total_fee - total_paid

    if request.method == "POST":

        form = PaymentForm(
            request.POST
        )

        if form.is_valid():

            payment = form.save(
                commit=False
            )

            payment.student = student
            payment.semester = semester

            if payment.amount > remaining:
                form.add_error(
                    "amount",
                    "Payment cannot be greater than the remaining fee."
                )

            else:
                payment.save()

                messages.success(
                    request,
                    "Payment recorded successfully."
                )

                return redirect(
                    "fees:student_fee",
                    student_id=student.student_id
                )

    else:

        form = PaymentForm()

    context = {
        "student": student,
        "semester": semester,
        "total_fee": total_fee,
        "total_paid": total_paid,
        "remaining": remaining,
        "form": form,
    }

    return render(
        request,
        "fees/make_payment.html",
        context
    )
