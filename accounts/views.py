# pyrefly: ignore [missing-import]
from django.shortcuts import render, redirect
# pyrefly: ignore [missing-import]
from django.contrib.auth.decorators import login_required

from students.models import Student
from accounts.context_processors import is_campus_admin, is_supervisor_user


@login_required
def home(request):
    student = Student.for_user(request.user)
    from teachers.models import Teacher
    teacher = Teacher.for_user(request.user)

    if is_supervisor_user(request.user):
        return redirect("results:manage_results")

    if teacher and not is_campus_admin(request.user):
        return redirect("teachers:dashboard")

    # Calculate statistics safely
    student_count = 0
    teacher_count = 0
    course_count = 0
    attendance_percentage = 0
    subjects = []

    try:
        student_count = Student.objects.count()
    except Exception:
        pass

    try:
        from teachers.models import Teacher, Subject
        teacher_count = Teacher.objects.count()
        course_count = Subject.objects.count()
        if student:
            subjects = list(
                Subject.objects.filter(
                    department=student.department,
                    semester=student.semester,
                ).order_by("subject_code")
            )
    except Exception:
        pass

    try:
        from attendance.models import Attendance
        if student:
            total_attendance = Attendance.objects.filter(student=student).count()
            if total_attendance > 0:
                present_attendance = Attendance.objects.filter(student=student, status="PRESENT").count()
                attendance_percentage = round((present_attendance / total_attendance) * 100)
        else:
            total_attendance = Attendance.objects.count()
            if total_attendance > 0:
                present_attendance = Attendance.objects.filter(status="PRESENT").count()
                attendance_percentage = round((present_attendance / total_attendance) * 100)
    except Exception:
        pass

    return render(
        request,
        "accounts/home.html",
        {
            "student": student,
            "teacher": teacher,
            "student_count": student_count,
            "teacher_count": teacher_count,
            "course_count": course_count,
            "attendance_percentage": attendance_percentage,
            "subjects": subjects,
        }
    )
