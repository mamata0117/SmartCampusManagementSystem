from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_GET, require_POST
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.core.exceptions import PermissionDenied

from accounts.context_processors import is_operational_staff
from students.models import Student
from .forms import PaymentForm, FeeStructureForm
from .models import FeeStructure, Payment
from .receipts import receipt_content_type


@login_required
def student_fee(request, student_id):
    is_staff = is_operational_staff(request.user)
    is_self = Student.is_self(request.user, student_id)
    
    if not (is_staff or is_self):
        raise PermissionDenied("You do not have permission to view these fee details.")

    student = get_object_or_404(
        Student,
        student_id=student_id
    )

    semester = student.semester

    # Retrieve the latest active fee structure
    fee_structure = FeeStructure.objects.filter(
        department=student.department,
        semester=semester,
        is_active=True
    ).order_by("-academic_year").first()

    if not fee_structure:
        fee_structure = get_object_or_404(
            FeeStructure,
            department=student.department,
            semester=semester
        )

    total_fee = fee_structure.semester_fee

    # Calculate approved payments
    total_paid = (
        Payment.objects
        .filter(
            student=student,
            semester=semester,
            status="APPROVED"
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0")
    )

    # Calculate pending payments
    pending_amount = (
        Payment.objects
        .filter(
            student=student,
            semester=semester,
            status="PENDING"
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

    # Fee breakdown component details
    tuition = fee_structure.tuition_fee
    library = fee_structure.library_fee
    exam = fee_structure.exam_fee
    lab = fee_structure.lab_fee
    other = total_fee - (tuition + library + exam + lab)

    context = {
        "student": student,
        "fee_structure": fee_structure,
        "semester": semester,
        "total_fee": total_fee,
        "total_paid": total_paid,
        "pending_amount": pending_amount,
        "remaining": remaining,
        "status": status,
        "payments": payments,
        "tuition": tuition,
        "library": library,
        "exam": exam,
        "lab": lab,
        "other": other,
    }

    return render(
        request,
        "fees/student_fee.html",
        context
    )


@login_required
def make_payment(request, student_id):
    # Admins are NOT allowed to make payment
    if request.user.is_staff or request.user.is_superuser:
        raise PermissionDenied("Administrators cannot submit payments on behalf of students.")

    # Students can only make payments on their own account
    if not Student.is_self(request.user, student_id):
        raise PermissionDenied("You can only submit payment requests for your own account.")

    student = get_object_or_404(
        Student,
        student_id=student_id
    )

    semester = student.semester

    fee_structure = FeeStructure.objects.filter(
        department=student.department,
        semester=semester,
        is_active=True
    ).order_by("-academic_year").first()

    if not fee_structure:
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
            semester=semester,
            status="APPROVED"
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0")
    )

    remaining = total_fee - total_paid

    if request.method == "POST":
        form = PaymentForm(
            request.POST,
            request.FILES,
            remaining=remaining
        )

        if form.is_valid():
            payment = form.save(commit=False)
            payment.student = student
            payment.semester = semester
            payment.status = "PENDING"
            payment.save()

            messages.success(
                request,
                "Payment request submitted successfully and is pending admin approval."
            )

            return redirect(
                "fees:student_fee",
                student_id=student.student_id
            )
    else:
        form = PaymentForm(remaining=remaining)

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


@login_required
@require_GET
def payment_receipt(request, payment_id):
    """Open an uploaded receipt. Only staff and the paying student may see it."""
    payment = get_object_or_404(Payment.objects.select_related("student"), pk=payment_id)
    if not (
        is_operational_staff(request.user)
        or Student.is_self(request.user, payment.student.student_id)
    ):
        raise PermissionDenied("You do not have permission to view this receipt.")

    if not payment.payment_proof:
        raise Http404("No receipt was uploaded.")
    try:
        receipt = payment.payment_proof.open("rb")
    except FileNotFoundError:
        raise Http404("The receipt file is missing.")

    content_type = receipt_content_type(payment.payment_proof.name, receipt)
    if content_type is None:
        receipt.close()
        raise Http404("The receipt is not a PDF or an image.")

    response = FileResponse(receipt, content_type=content_type)
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
def admin_fee_dashboard(request):
    if not is_operational_staff(request.user):
        raise PermissionDenied("Only administrators can view the fee dashboard.")

    # 1. Expected and Collected calculations
    active_students = Student.objects.filter(status="ACTIVE")
    all_structures = FeeStructure.objects.filter(is_active=True)
    
    # Store latest active structure per (dept, sem)
    latest_structs = {}
    for fs in all_structures:
        key = (fs.department, fs.semester)
        if key not in latest_structs or fs.academic_year > latest_structs[key].academic_year:
            latest_structs[key] = fs

    total_expected = Decimal("0")
    for student in active_students:
        key = (student.department, student.semester)
        if key in latest_structs:
            total_expected += latest_structs[key].semester_fee

    total_collected = (
        Payment.objects.filter(status="APPROVED").aggregate(total=Sum("amount"))["total"]
        or Decimal("0")
    )

    outstanding = total_expected - total_collected
    pending_approvals_count = Payment.objects.filter(status="PENDING").count()

    # 2. Tabs queries
    fee_structures = FeeStructure.objects.all().order_by("department", "semester", "-academic_year")
    pending_payments = Payment.objects.filter(status="PENDING").select_related("student").order_by("-payment_date", "-id")
    approved_payments = Payment.objects.filter(status="APPROVED").select_related("student").order_by("-payment_date", "-id")
    rejected_payments = Payment.objects.filter(status="REJECTED").select_related("student").order_by("-payment_date", "-id")

    # 3. Reports: Student Balances report
    student_reports = []
    for s in active_students:
        key = (s.department, s.semester)
        fee_amt = latest_structs[key].semester_fee if key in latest_structs else Decimal("0")
        
        paid_amt = (
            Payment.objects.filter(student=s, semester=s.semester, status="APPROVED")
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0")
        )
        
        balance_amt = fee_amt - paid_amt
        if balance_amt <= 0:
            bal_status = "PAID"
        elif paid_amt > 0:
            bal_status = "PARTIAL"
        else:
            bal_status = "UNPAID"

        student_reports.append({
            "student": s,
            "semester": s.semester,
            "total_fee": fee_amt,
            "paid": paid_amt,
            "outstanding": balance_amt,
            "status": bal_status
        })

    context = {
        "total_expected": total_expected,
        "total_collected": total_collected,
        "outstanding": outstanding,
        "pending_approvals_count": pending_approvals_count,
        "fee_structures": fee_structures,
        "pending_payments": pending_payments,
        "approved_payments": approved_payments,
        "rejected_payments": rejected_payments,
        "student_reports": student_reports,
    }

    return render(
        request,
        "fees/admin_fee_dashboard.html",
        context
    )


@login_required
def review_payment(request, payment_id):
    if not is_operational_staff(request.user):
        raise PermissionDenied("Only administrators can review payments.")

    payment = get_object_or_404(Payment, pk=payment_id)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "approve":
            payment.status = "APPROVED"
            payment.rejection_reason = None
            payment.save()
            messages.success(request, f"Payment request from {payment.student} has been approved.")
            return redirect("fees:admin_dashboard")

        elif action == "reject":
            reason = request.POST.get("rejection_reason", "").strip()
            if not reason:
                messages.error(request, "A rejection reason must be provided when rejecting a payment.")
            else:
                payment.status = "REJECTED"
                payment.rejection_reason = reason
                payment.save()
                messages.success(request, f"Payment request from {payment.student} has been rejected.")
                return redirect("fees:admin_dashboard")

    return render(
        request,
        "fees/review_payment.html",
        {"payment": payment}
    )


@login_required
def fee_structure_create(request):
    if not is_operational_staff(request.user):
        raise PermissionDenied("Only administrators can manage fee structures.")

    if request.method == "POST":
        form = FeeStructureForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Fee structure created successfully.")
            return redirect("fees:admin_dashboard")
    else:
        form = FeeStructureForm()

    return render(
        request,
        "fees/fee_structure_form.html",
        {"form": form, "title": "Create Fee Structure"}
    )


@login_required
def fee_structure_edit(request, pk):
    if not is_operational_staff(request.user):
        raise PermissionDenied("Only administrators can manage fee structures.")

    structure = get_object_or_404(FeeStructure, pk=pk)

    if request.method == "POST":
        form = FeeStructureForm(request.POST, instance=structure)
        if form.is_valid():
            form.save()
            messages.success(request, "Fee structure updated successfully.")
            return redirect("fees:admin_dashboard")
    else:
        form = FeeStructureForm(instance=structure)

    return render(
        request,
        "fees/fee_structure_form.html",
        {"form": form, "title": "Edit Fee Structure", "structure": structure}
    )


@login_required
@require_POST
def fee_structure_toggle_active(request, pk):
    if not is_operational_staff(request.user):
        raise PermissionDenied("Only administrators can manage fee structures.")

    structure = get_object_or_404(FeeStructure, pk=pk)
    structure.is_active = not structure.is_active
    structure.save()

    status_str = "activated" if structure.is_active else "archived"
    messages.success(request, f"Fee structure has been {status_str}.")
    return redirect("fees:admin_dashboard")
