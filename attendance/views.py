from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse
from datetime import datetime

from accounts.context_processors import is_operational_staff
from students.models import Student
from teachers.models import Teacher, TeacherAssignment, Subject
from .models import Attendance


@login_required
def get_subjects(request):
    department = request.GET.get('department')
    semester = request.GET.get('semester')
    
    if not department or not semester:
        return JsonResponse({'subjects': []})
        
    is_admin = is_operational_staff(request.user)
    teacher = None
    if not is_admin:
        teacher = Teacher.for_user(request.user)
        if teacher is None:
            return JsonResponse({'error': 'Unauthorized'}, status=403)
            
    try:
        semester_int = int(semester)
    except ValueError:
        return JsonResponse({'subjects': []})

    if is_admin:
        subjects = Subject.objects.filter(department=department, semester=semester_int).order_by('subject_code')
    else:
        assignments = TeacherAssignment.objects.filter(
            teacher=teacher,
            subject__department=department,
            subject__semester=semester_int
        ).select_related('subject').order_by('subject__subject_code')
        subjects = [assignment.subject for assignment in assignments]
        
    data = [
        {
            'id': sub.id,
            'subject_code': sub.subject_code,
            'subject_name': sub.subject_name
        }
        for sub in subjects
    ]
    return JsonResponse({'subjects': data})


@login_required
def take_attendance(request):
    is_admin = is_operational_staff(request.user)
    teacher = None
    
    if not is_admin:
        teacher = Teacher.for_user(request.user)
        if teacher is None:
            messages.error(request, "You do not have permission to take attendance.")
            return redirect("home")
            
    # GET parameters
    selected_dept = request.GET.get("department", "")
    selected_sem_str = request.GET.get("semester", "")
    selected_sub_id_str = request.GET.get("subject", "")
    selected_date_str = request.GET.get("date", str(timezone.localdate()))
    
    # Parse inputs
    selected_sem = None
    if selected_sem_str:
        try:
            selected_sem = int(selected_sem_str)
        except ValueError:
            pass
            
    selected_sub_id = None
    if selected_sub_id_str:
        try:
            selected_sub_id = int(selected_sub_id_str)
        except ValueError:
            pass
            
    try:
        selected_date = datetime.strptime(selected_date_str, "%Y-%m-%d").date()
    except ValueError:
        selected_date = timezone.localdate()
        
    # Check if date is in the future
    date_error = None
    if selected_date > timezone.localdate():
        date_error = "Future dates are not allowed for attendance."
        messages.error(request, date_error)
        
    students = []
    selected_assignment = None
    existing_attendance = {}
    subjects_list = []
    
    # If department and semester are selected, we pre-populate subjects for the template
    if selected_dept and selected_sem:
        if is_admin:
            subjects_list = Subject.objects.filter(
                department=selected_dept,
                semester=selected_sem
            ).order_by("subject_code")
        else:
            assignments = TeacherAssignment.objects.filter(
                teacher=teacher,
                subject__department=selected_dept,
                subject__semester=selected_sem
            ).select_related("subject").order_by("subject__subject_code")
            subjects_list = [a.subject for a in assignments]
            
    # If all options are selected and date is valid
    if selected_dept and selected_sem and selected_sub_id and not date_error:
        # Get Subject
        subject = Subject.objects.filter(id=selected_sub_id).first()
        if not subject or subject.department != selected_dept or subject.semester != selected_sem:
            messages.error(request, "Invalid subject selected.")
        else:
            # Find TeacherAssignment
            if is_admin:
                selected_assignment = TeacherAssignment.objects.filter(subject=subject).first()
                if not selected_assignment:
                    messages.error(request, "No teacher is assigned to this subject. Please assign a teacher in the Admin panel first.")
            else:
                selected_assignment = TeacherAssignment.objects.filter(teacher=teacher, subject=subject).first()
                if not selected_assignment:
                    messages.error(request, "You are not assigned to take attendance for this subject.")
                    
            if selected_assignment:
                # Load students
                students = Student.objects.filter(
                    department=selected_dept,
                    semester=selected_sem,
                    status="ACTIVE"
                ).order_by("student_id")
                
                # Load existing attendance
                records = Attendance.objects.filter(
                    assignment=selected_assignment,
                    date=selected_date
                )
                existing_attendance = {
                    record.student.id: record.status
                    for record in records
                }
                
    if request.method == "POST" and not date_error:
        post_dept = request.POST.get("department", "")
        post_sem_str = request.POST.get("semester", "")
        post_sub_id_str = request.POST.get("subject", "")
        post_date_str = request.POST.get("date", "")
        
        try:
            post_sem = int(post_sem_str)
            post_sub_id = int(post_sub_id_str)
            post_date = datetime.strptime(post_date_str, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            messages.error(request, "Invalid data submitted.")
            return redirect(reverse("attendance:take_attendance"))
            
        if post_date > timezone.localdate():
            messages.error(request, "Future dates are not allowed for attendance.")
            return redirect(f"{reverse('attendance:take_attendance')}?department={post_dept}&semester={post_sem}&subject={post_sub_id}&date={post_date_str}")
            
        subject = Subject.objects.filter(id=post_sub_id).first()
        if not subject or subject.department != post_dept or subject.semester != post_sem:
            messages.error(request, "Invalid subject configuration.")
            return redirect(reverse("attendance:take_attendance"))
            
        # Find TeacherAssignment
        if is_admin:
            assignment = TeacherAssignment.objects.filter(subject=subject).first()
        else:
            assignment = TeacherAssignment.objects.filter(teacher=teacher, subject=subject).first()
            
        if not assignment:
            messages.error(request, "Invalid teacher assignment for the selected subject.")
            return redirect(reverse("attendance:take_attendance"))
            
        # Load active students
        post_students = Student.objects.filter(
            department=post_dept,
            semester=post_sem,
            status="ACTIVE"
        )
        
        saved_count = 0
        for s in post_students:
            status = request.POST.get(f"student_{s.id}", "ABSENT")
            # Update or create attendance
            Attendance.objects.update_or_create(
                student=s,
                assignment=assignment,
                date=post_date,
                defaults={"status": status}
            )
            saved_count += 1
            
        messages.success(request, f"Successfully saved attendance for {saved_count} students.")
        return redirect(f"{reverse('attendance:take_attendance')}?department={post_dept}&semester={post_sem}&subject={post_sub_id}&date={post_date_str}")
        
    # Filter departments and semesters based on available subjects
    if is_admin:
        available_subjects = Subject.objects.all()
    else:
        available_subjects = Subject.objects.filter(assignments__teacher=teacher)
        
    available_depts = available_subjects.values_list('department', flat=True).distinct()
    available_sems = available_subjects.values_list('semester', flat=True).distinct()
    
    departments_choices = [(code, name) for code, name in Student.DEPARTMENT_CHOICES if code in available_depts]
    semesters_choices = sorted(list(available_sems))

    return render(
        request,
        "attendance/take_attendance.html",
        {
            "is_admin": is_admin,
            "teacher": teacher,
            "departments": departments_choices,
            "semesters": semesters_choices,
            "selected_department": selected_dept,
            "selected_semester": selected_sem,
            "selected_subject_id": selected_sub_id,
            "selected_date": selected_date_str,
            "subjects_list": subjects_list,
            "selected_assignment": selected_assignment,
            "students": students,
            "existing_attendance": existing_attendance,
        }
    )
@login_required
@login_required
def student_attendance(request):

    student = get_object_or_404(Student, user=request.user)

    records = Attendance.objects.filter(
        student=student
    ).select_related(
        "assignment__subject"
    ).order_by(
        "-date"
    )

    subject_data = {}

    for record in records:

        subject = record.assignment.subject

        if subject.id not in subject_data:

            subject_data[subject.id] = {
                "subject": subject,
                "total": 0,
                "present": 0,
                "absent": 0,
            }

        data = subject_data[subject.id]

        data["total"] += 1

        if record.status == "PRESENT":
            data["present"] += 1
        else:
            data["absent"] += 1


    attendance_summary = []

    for data in subject_data.values():

        if data["total"] > 0:

            percentage = (
                data["present"]
                / data["total"]
            ) * 100

        else:

            percentage = 0

        data["percentage"] = round(
            percentage,
            2
        )

        attendance_summary.append(data)


    total_classes = sum(
        item["total"]
        for item in attendance_summary
    )

    total_present = sum(
        item["present"]
        for item in attendance_summary
    )

    total_absent = sum(
        item["absent"]
        for item in attendance_summary
    )


    if total_classes > 0:

        overall_percentage = round(
            (total_present / total_classes) * 100,
            2
        )

    else:

        overall_percentage = 0


    return render(
        request,
        "attendance/student_attendance.html",
        {
            "student": student,
            "attendance_summary": attendance_summary,
            "total_classes": total_classes,
            "total_present": total_present,
            "total_absent": total_absent,
            "overall_percentage": overall_percentage,
        }
    )