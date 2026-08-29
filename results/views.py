from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.forms import modelformset_factory
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.db import models
from django.db import transaction
from django.http import HttpResponse
from decimal import Decimal

from students.models import Student
from teachers.models import Teacher, Subject, TeacherAssignment

# ReportLab imports for generating official PDF reports
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from .models import Result, ResultConfig, ResultAuditLog, calculate_grade_details
from .forms import ResultBulkEntryForm, ResultForm


def is_supervisor(user):
    """Helper to check if user has Supervisor permissions."""
    if not user.is_authenticated:
        return False
    return (
        user.is_superuser or
        user.groups.filter(name="Supervisors").exists() or
        user.has_perm("results.publish_results")
    )


def get_student_gpa_data(student, is_admin_or_staff=False):
    # Fetch results
    if is_admin_or_staff:
        results = Result.objects.filter(student=student).select_related("subject").order_by(
            "subject__semester", "subject__subject_code", "attempt_number"
        )
    else:
        results = Result.objects.filter(student=student, workflow_status="PUBLISHED").select_related("subject").order_by(
            "subject__semester", "subject__subject_code", "attempt_number"
        )

    best_attempts = {}
    for r in results:
        # Only count approved/published results for GPA calculation
        if r.workflow_status not in ["APPROVED", "PUBLISHED"]:
            continue
            
        sub_id = r.subject_id
        if sub_id not in best_attempts:
            best_attempts[sub_id] = r
        else:
            if r.grade_point > best_attempts[sub_id].grade_point:
                best_attempts[sub_id] = r
            elif r.grade_point == best_attempts[sub_id].grade_point and r.attempt_number > best_attempts[sub_id].attempt_number:
                best_attempts[sub_id] = r

    cgpa_points = 0
    cgpa_credits = 0
    for sub_id, r in best_attempts.items():
        cgpa_points += float(r.grade_point) * r.subject.credit_hours
        cgpa_credits += r.subject.credit_hours

    cgpa = round(cgpa_points / cgpa_credits, 2) if cgpa_credits > 0 else 0.00

    semester_data = {}
    for r in results:
        semester_data.setdefault(r.subject.semester, []).append(r)

    semester_results = []
    for semester in sorted(semester_data.keys()):
        subjects_list = semester_data[semester]
        
        sem_best = {}
        has_failed = False
        for r in subjects_list:
            if r.workflow_status not in ["APPROVED", "PUBLISHED"]:
                continue
            sub_id = r.subject_id
            if sub_id not in sem_best or r.grade_point > sem_best[sub_id].grade_point:
                sem_best[sub_id] = r

        total_points = 0
        total_credits = 0
        for sub_id, r in sem_best.items():
            total_points += float(r.grade_point) * r.subject.credit_hours
            total_credits += r.subject.credit_hours
            if r.status in ["FAIL", "NOT_QUALIFIED", "ABSENT"]:
                has_failed = True

        sgpa = round(total_points / total_credits, 2) if total_credits > 0 else 0.00

        semester_results.append({
            "semester": semester,
            "subjects": subjects_list,
            "gpa": sgpa,
            "credits": total_credits,
            "status": "FAIL" if has_failed else "PASS",
        })

    passed_subjects = {sub_id for sub_id, r in best_attempts.items() if r.status == "PASS"}
    backlogs = []
    for r in results:
        if r.subject_id not in passed_subjects and r.status in ["FAIL", "NOT_QUALIFIED", "ABSENT", "INCOMPLETE"]:
            backlogs.append(r)

    return semester_results, cgpa, backlogs


@login_required
def student_result(request, student_id):
    is_staff = request.user.is_staff or request.user.is_superuser or is_supervisor(request.user)
    is_teacher = Teacher.for_user(request.user) is not None
    is_self = Student.is_self(request.user, student_id)
    
    if not (is_staff or is_teacher or is_self):
        raise PermissionDenied("You do not have permission to view these results.")

    student = get_object_or_404(Student, student_id=student_id)

    semester_results, cgpa, backlogs = get_student_gpa_data(student, is_admin_or_staff=is_staff)

    current_semester_details = next((item for item in semester_results if item["semester"] == student.semester), None)
    
    published_results = Result.objects.filter(student=student, workflow_status="PUBLISHED", status="PASS")
    earned_credits = Subject.objects.filter(results__in=published_results).distinct().aggregate(total=models.Sum("credit_hours"))["total"] or 0

    return render(
        request,
        "results/student_result.html",
        {
            "student": student,
            "semester_results": semester_results,
            "cgpa": cgpa,
            "backlogs": backlogs,
            "current_semester_details": current_semester_details,
            "earned_credits": earned_credits,
        }
    )


@login_required
def student_transcript(request, student_id):
    is_staff = request.user.is_staff or request.user.is_superuser or is_supervisor(request.user)
    is_self = Student.is_self(request.user, student_id)
    
    if not (is_staff or is_self):
        raise PermissionDenied("You do not have permission to view this transcript.")

    student = get_object_or_404(Student, student_id=student_id)
    
    semester_results, cgpa, _ = get_student_gpa_data(student, is_admin_or_staff=False)
    
    published_results = Result.objects.filter(student=student, workflow_status="PUBLISHED", status="PASS")
    cumulative_credits = Subject.objects.filter(results__in=published_results).distinct().aggregate(total=models.Sum("credit_hours"))["total"] or 0

    return render(
        request,
        "results/student_transcript.html",
        {
            "student": student,
            "semester_results": semester_results,
            "cgpa": cgpa,
            "cumulative_credits": cumulative_credits,
            "current_date": timezone.localdate(),
        }
    )


@login_required
def student_result_pdf(request, student_id):
    """Secure PDF generator using ReportLab."""
    is_staff_or_supervisor = request.user.is_staff or request.user.is_superuser or is_supervisor(request.user)
    is_self = Student.is_self(request.user, student_id)
    
    if not (is_staff_or_supervisor or is_self):
        raise PermissionDenied("You do not have permission to download this PDF transcript.")

    student = get_object_or_404(Student, student_id=student_id)
    
    # Retrieve only PUBLISHED results for PDF transcript
    results = Result.objects.filter(student=student, workflow_status="PUBLISHED").select_related("subject", "published_by").order_by(
        "subject__semester", "subject__subject_code", "attempt_number"
    )

    if not results.exists():
        return HttpResponse("No published results available to generate a PDF for this student.", status=403)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Result_{student.student_id}.pdf"'

    # SimpleDocTemplate setup
    doc = SimpleDocTemplate(response, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    story = []

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'PUTitle',
        parent=styles['Heading1'],
        fontName='Times-Bold',
        fontSize=18,
        leading=22,
        alignment=1,
        spaceAfter=5
    )
    subtitle_style = ParagraphStyle(
        'PUSubtitle',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=11,
        leading=14,
        alignment=1,
        spaceAfter=3
    )
    normal_style = ParagraphStyle(
        'PUNormal',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=9.5,
        leading=12
    )
    bold_style = ParagraphStyle(
        'PUBold',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=9.5,
        leading=12
    )

    # University branding
    story.append(Paragraph("PURBANCHAL UNIVERSITY", title_style))
    story.append(Paragraph("SmartCampus School of Engineering & Technology", subtitle_style))
    story.append(Paragraph("Official Semester Academic Record", ParagraphStyle('DocTitle', parent=subtitle_style, fontSize=13, spaceAfter=20)))

    # Info grid
    info_data = [
        [Paragraph("<b>Student Name:</b>", normal_style), Paragraph(f"{student.first_name} {student.last_name}", normal_style),
         Paragraph("<b>Student ID:</b>", normal_style), Paragraph(student.student_id, normal_style)],
        [Paragraph("<b>Program:</b>", normal_style), Paragraph(f"Bachelor of Engineering ({student.department})", normal_style),
         Paragraph("<b>Roll Number:</b>", normal_style), Paragraph(str(student.get_roll_number() or ''), normal_style)],
        [Paragraph("<b>Date of Issue:</b>", normal_style), Paragraph(timezone.localdate().strftime('%B %d, %Y'), normal_style),
         Paragraph("<b>Academic Year:</b>", normal_style), Paragraph("2026", normal_style)]
    ]
    info_table = Table(info_data, colWidths=[90, 210, 90, 130])
    info_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 15))

    # GPA aggregates
    semester_results, cgpa, _ = get_student_gpa_data(student, is_admin_or_staff=False)
    
    published_passes = Result.objects.filter(student=student, workflow_status="PUBLISHED", status="PASS")
    cumulative_credits = Subject.objects.filter(results__in=published_passes).distinct().aggregate(total=models.Sum("credit_hours"))["total"] or 0

    # Semester tables
    for item in semester_results:
        story.append(Paragraph(f"<b>SEMESTER {item['semester']} DETAILS</b>", ParagraphStyle('SemT', parent=bold_style, fontSize=10, spaceAfter=6)))
        
        table_headers = [
            [
                Paragraph("<b>Course Code</b>", bold_style),
                Paragraph("<b>Course Name</b>", bold_style),
                Paragraph("<b>Credits</b>", bold_style),
                Paragraph("<b>Letter Grade</b>", bold_style),
                Paragraph("<b>Grade Point</b>", bold_style)
            ]
        ]
        
        for r in item["subjects"]:
            table_headers.append([
                Paragraph(r.subject.subject_code, normal_style),
                Paragraph(r.subject.subject_name, normal_style),
                Paragraph(str(r.subject.credit_hours), normal_style),
                Paragraph(r.grade or "F", normal_style),
                Paragraph(f"{r.grade_point:.2f}", normal_style)
            ])
            
        sem_table = Table(table_headers, colWidths=[80, 250, 60, 60, 70])
        sem_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#475569')),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
            ('ALIGN', (2,0), (-1,-1), 'CENTER'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(sem_table)
        story.append(Spacer(1, 6))
        
        # Summary row
        summary_line = f"<b>Semester Credits:</b> {item['credits']} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <b>SGPA:</b> {item['gpa']:.2f} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <b>Result:</b> {item['status']}"
        story.append(Paragraph(summary_line, normal_style))
        story.append(Spacer(1, 15))

    # Overall Cumulative block
    story.append(Spacer(1, 10))
    summary_data = [
        [Paragraph(f"<b>Total Credits Earned:</b> {cumulative_credits}", bold_style),
         Paragraph(f"<b>Cumulative CGPA:</b> {cgpa:.2f}", bold_style)]
    ]
    summary_table = Table(summary_data, colWidths=[260, 260])
    summary_table.setStyle(TableStyle([
        ('LINEABOVE', (0,0), (-1,-1), 1.5, colors.HexColor('#1e293b')),
        ('LINEBELOW', (0,0), (-1,-1), 1.5, colors.HexColor('#1e293b')),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(summary_table)

    # Signatures
    story.append(Spacer(1, 55))
    sig_data = [
        [Paragraph("_______________________<br/>Prepared By", normal_style),
         Paragraph("_______________________<br/>Checked By", normal_style),
         Paragraph("_______________________<br/>Controller of Examinations", normal_style)]
    ]
    sig_table = Table(sig_data, colWidths=[170, 170, 180])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    story.append(sig_table)

    doc.build(story)
    return response


@login_required
def manage_results(request):
    is_admin = request.user.is_superuser or request.user.is_staff
    is_sup = is_supervisor(request.user)
    teacher = None

    if not (is_admin or is_sup):
        teacher = Teacher.for_user(request.user)
        if teacher is None:
            messages.error(request, "Teacher profile not found for this account.")
            return redirect("home")

    if is_admin or is_sup:
        assignments = TeacherAssignment.objects.all().select_related(
            "teacher", "subject"
        ).order_by(
            "subject__semester",
            "subject__subject_code"
        )
    else:
        assignments = TeacherAssignment.objects.filter(
            teacher=teacher
        ).select_related(
            "subject"
        ).order_by(
            "subject__semester",
            "subject__subject_code"
        )

    # Process status badges
    for assignment in assignments:
        res_statuses = set(Result.objects.filter(subject=assignment.subject).values_list("workflow_status", flat=True))
        if not res_statuses:
            assignment.results_status = "No Entry"
            assignment.status_badge = "secondary"
        elif "DRAFT" in res_statuses:
            assignment.results_status = "Draft"
            assignment.status_badge = "secondary"
        elif "CORRECTION_REQUIRED" in res_statuses:
            assignment.results_status = "Correction Required"
            assignment.status_badge = "danger"
        elif "SUBMITTED" in res_statuses:
            assignment.results_status = "Submitted"
            assignment.status_badge = "warning"
        elif "APPROVED" in res_statuses:
            assignment.results_status = "Approved"
            assignment.status_badge = "info"
        elif "PUBLISHED" in res_statuses:
            assignment.results_status = "Published"
            assignment.status_badge = "success"
        else:
            assignment.results_status = "Draft"
            assignment.status_badge = "secondary"

    # Dashboard aggregates
    total_students = Student.objects.count()
    results_pending = Result.objects.filter(workflow_status="SUBMITTED").values("subject").distinct().count()
    results_approved = Result.objects.filter(workflow_status="APPROVED").values("subject").distinct().count()
    results_published = Result.objects.filter(workflow_status="PUBLISHED").values("subject").distinct().count()
    results_corrections = Result.objects.filter(workflow_status="CORRECTION_REQUIRED").values("subject").distinct().count()

    return render(
        request,
        "results/manage_subjects.html",
        {
            "teacher": teacher,
            "assignments": assignments,
            "is_admin": is_admin,
            "is_supervisor": is_sup,
            "total_students": total_students,
            "results_pending": results_pending,
            "results_approved": results_approved,
            "results_published": results_published,
            "results_corrections": results_corrections,
        }
    )


@login_required
def enter_results(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    is_admin = request.user.is_superuser or request.user.is_staff
    teacher = None

    if not is_admin:
        teacher = Teacher.for_user(request.user)
        if teacher is None:
            messages.error(request, "Teacher profile not found for this account.")
            return redirect("home")

        assigned = TeacherAssignment.objects.filter(
            teacher=teacher,
            subject=subject
        ).exists()

        if not assigned:
            raise PermissionDenied("You are not assigned to enter results for this subject.")

    results_query = Result.objects.filter(subject=subject)
    first_result = results_query.first()
    wf_state = first_result.workflow_status if first_result else "DRAFT"

    students = Student.objects.filter(
        department=subject.department,
        semester=subject.semester,
        status="ACTIVE"
    ).order_by("student_id")

    if not students.exists():
        messages.warning(
            request,
            f"No active students found in department '{subject.department}' for Semester {subject.semester}."
        )

    for student in students:
        Result.objects.get_or_create(
            student=student,
            subject=subject,
            defaults={
                "internal_marks": Decimal("0.00"),
                "external_marks": Decimal("0.00"),
                "workflow_status": "DRAFT",
                "status": "INCOMPLETE",
                "teacher": teacher,
            }
        )

    queryset = Result.objects.filter(
        subject=subject,
        student__in=students
    ).select_related("student").order_by("student__student_id")

    ResultFormSet = modelformset_factory(
        Result,
        form=ResultBulkEntryForm,
        extra=0
    )

    if request.method == "POST":
        formset = ResultFormSet(request.POST, queryset=queryset)
        if formset.is_valid():
            action = request.POST.get("action", "save_draft")
            if action == "submit_review":
                wf_status = "SUBMITTED"
            elif wf_state in ("SUBMITTED", "APPROVED", "PUBLISHED"):
                wf_status = wf_state
            else:
                wf_status = "DRAFT"

            with transaction.atomic():
                instances = formset.save(commit=False)
                for instance in instances:
                    if teacher:
                        instance.teacher = teacher
                    instance.workflow_status = wf_status
                    if wf_status == "SUBMITTED":
                        instance.rejection_reason = None
                        instance.submitted_by = request.user
                        instance.submitted_at = timezone.now()
                    # Backend safety: obtained_marks, grade, grade_point, status get recalculated in save()
                    instance.save()

                action_desc = "Teacher submitted marks" if wf_status == "SUBMITTED" else "Teacher saved results draft"
                for instance in instances:
                    ResultAuditLog.objects.create(
                        user=request.user,
                        action=action_desc,
                        student=instance.student,
                        subject=instance.subject,
                        attempt_number=instance.attempt_number,
                        new_internal=instance.internal_marks,
                        new_external=instance.external_marks,
                        new_status=instance.status,
                        reason="Saved via bulk grade entry screen"
                    )

            status_msg = "submitted to the Supervisor" if wf_status == "SUBMITTED" else "saved successfully as draft"
            messages.success(request, f"Results for {subject.subject_code} {status_msg}.")
            return redirect("results:enter_results", subject_id=subject.id)
        else:
            messages.error(request, "Error saving results. Please resolve the issues below.")
    else:
        formset = ResultFormSet(queryset=queryset)

    return render(
        request,
        "results/enter_results.html",
        {
            "subject": subject,
            "formset": formset,
            "teacher": teacher,
            "is_admin": is_admin,
            "workflow_status": wf_state,
        }
    )


@login_required
def admin_review_subject_results(request, subject_id):
    if not (request.user.is_superuser or request.user.is_staff or is_supervisor(request.user)):
        raise PermissionDenied("Only supervisors can review results.")

    subject = get_object_or_404(Subject, id=subject_id)
    results = Result.objects.filter(subject=subject).select_related("student").order_by("student__student_id")
    first_res = results.first()
    wf_state = first_res.workflow_status if first_res else "DRAFT"

    return render(
        request,
        "results/review_subject_results.html",
        {
            "subject": subject,
            "results": results,
            "workflow_status": wf_state,
        }
    )


@login_required
def admin_approve_subject_results(request, subject_id):
    if not (request.user.is_superuser or request.user.is_staff or is_supervisor(request.user)):
        raise PermissionDenied("Only supervisors can approve results.")

    subject = get_object_or_404(Subject, id=subject_id)
    results = Result.objects.filter(subject=subject)

    with transaction.atomic():
        for r in results:
            r.workflow_status = "APPROVED"
            r.rejection_reason = None
            r.approved_by = request.user
            r.approved_at = timezone.now()
            r.save()
            ResultAuditLog.objects.create(
                user=request.user,
                action="Supervisor approved results",
                student=r.student,
                subject=r.subject,
                attempt_number=r.attempt_number,
                new_internal=r.internal_marks,
                new_external=r.external_marks,
                new_status=r.status,
                reason="Supervisor approved grade sheet"
            )

    messages.success(request, f"Results for {subject.subject_code} have been approved.")
    return redirect("results:manage_results")


@login_required
def admin_reject_subject_results(request, subject_id):
    if not (request.user.is_superuser or request.user.is_staff or is_supervisor(request.user)):
        raise PermissionDenied("Only supervisors can request correction.")

    subject = get_object_or_404(Subject, id=subject_id)
    reason = request.POST.get("rejection_reason", "").strip()

    if not reason:
        messages.error(request, "Correction request reason must be provided.")
        return redirect("results:admin_review_subject_results", subject_id=subject.id)

    results = Result.objects.filter(subject=subject)

    with transaction.atomic():
        for r in results:
            r.workflow_status = "CORRECTION_REQUIRED"
            r.rejection_reason = reason
            r.save()
            ResultAuditLog.objects.create(
                user=request.user,
                action="Supervisor requested correction",
                student=r.student,
                subject=r.subject,
                attempt_number=r.attempt_number,
                new_internal=r.internal_marks,
                new_external=r.external_marks,
                new_status=r.status,
                reason=f"Correction requested: {reason}"
            )

    messages.warning(request, f"Results for {subject.subject_code} returned for correction.")
    return redirect("results:manage_results")


@login_required
def admin_publish_subject_results_confirm(request, subject_id):
    """Supervisor Publish Confirmation Screen."""
    if not is_supervisor(request.user):
        raise PermissionDenied("Only supervisors can publish results.")

    subject = get_object_or_404(Subject, id=subject_id)
    results = Result.objects.filter(subject=subject)

    total_students = results.count()
    passed_count = results.filter(status="PASS").count()
    failed_count = results.filter(status__in=["FAIL", "NOT_QUALIFIED", "ABSENT"]).count()
    
    avg_score = results.aggregate(avg=models.Avg("obtained_marks"))["avg"] or 0.00
    avg_score = round(avg_score, 1)

    return render(
        request,
        "results/publish_confirm.html",
        {
            "subject": subject,
            "total_students": total_students,
            "passed_count": passed_count,
            "failed_count": failed_count,
            "avg_score": avg_score,
        }
    )


@login_required
def admin_publish_subject_results(request, subject_id):
    if not is_supervisor(request.user):
        raise PermissionDenied("Only supervisors can publish results.")

    if request.method != "POST":
        return redirect("results:admin_publish_subject_results_confirm", subject_id=subject_id)

    subject = get_object_or_404(Subject, id=subject_id)
    results = Result.objects.filter(subject=subject)

    with transaction.atomic():
        for r in results:
            r.workflow_status = "PUBLISHED"
            r.published_by = request.user
            r.published_at = timezone.now()
            r.save()
            ResultAuditLog.objects.create(
                user=request.user,
                action="Supervisor published result",
                student=r.student,
                subject=r.subject,
                attempt_number=r.attempt_number,
                new_internal=r.internal_marks,
                new_external=r.external_marks,
                new_status=r.status,
                reason="Published by Supervisor"
            )

    messages.success(request, f"Results for {subject.subject_code} have been successfully published.")
    return redirect("results:manage_results")


@login_required
def admin_change_published_mark(request, result_id):
    if not (request.user.is_superuser or request.user.is_staff or is_supervisor(request.user)):
        raise PermissionDenied("Only administrators/supervisors can modify published results.")

    result = get_object_or_404(Result, id=result_id)
    old_internal = result.internal_marks
    old_external = result.external_marks
    old_status = result.status

    if request.method == "POST":
        form = ResultForm(request.POST, instance=result)
        change_reason = request.POST.get("change_reason", "").strip()

        if not change_reason:
            messages.error(request, "A reason for changes must be supplied for auditing purposes.")
        elif form.is_valid():
            with transaction.atomic():
                result = form.save()
                ResultAuditLog.objects.create(
                    user=request.user,
                    action="Authorized user modified published result",
                    student=result.student,
                    subject=result.subject,
                    attempt_number=result.attempt_number,
                    old_internal=old_internal,
                    new_internal=result.internal_marks,
                    old_external=old_external,
                    new_external=result.external_marks,
                    old_status=old_status,
                    new_status=result.status,
                    reason=change_reason
                )
            messages.success(request, f"Published marks updated successfully.")
            return redirect("results:admin_review_subject_results", subject_id=result.subject.id)
    else:
        form = ResultForm(instance=result)

    return render(
        request,
        "results/change_published_mark.html",
        {
            "result": result,
            "form": form,
        }
    )