# pyrefly: ignore [missing-import]
from django.shortcuts import render, redirect
# pyrefly: ignore [missing-import]
from django.contrib.auth.decorators import login_required
from django.http import Http404

from students.models import Student
from accounts.context_processors import is_campus_admin, is_supervisor_user


DEMO_ROLES = ("student", "teacher", "hod", "supervisor", "superuser")


def credentials_for_demo_role(role):
    role = (role or "").lower()
    if role not in DEMO_ROLES:
        return None

    if role == "student":
        student = (
            Student.objects.exclude(student_id__iexact="student")
            .filter(user__isnull=False, semester__in=[2, 4, 6, 8])
            .order_by("department", "student_id")
            .first()
        )
        if student is None:
            student = (
                Student.objects.exclude(student_id__iexact="student")
                .filter(user__isnull=False)
                .order_by("student_id")
                .first()
            )
        if not student:
            return None
        return {
            "username": student.login_username(),
            "password": Student.DEFAULT_PASSWORD,
            "label": "Student",
        }

    from teachers.models import Teacher

    if role == "teacher":
        teacher = (
            Teacher.objects.exclude(teacher_id__iexact="teacher")
            .filter(role="TEACHER", user__isnull=False)
            .order_by("teacher_id")
            .first()
        )
        if not teacher:
            return None
        return {
            "username": teacher.teacher_id,
            "password": Teacher.ROLE_LOGIN["TEACHER"],
            "label": "Teacher",
        }

    if role == "hod":
        teacher = (
            Teacher.objects.filter(role="HOD", user__isnull=False)
            .order_by("teacher_id")
            .first()
        )
        if not teacher:
            return None
        return {
            "username": teacher.teacher_id,
            "password": Teacher.ROLE_LOGIN["HOD"],
            "label": "HOD",
        }

    from django.contrib.auth.models import User

    if role == "supervisor":
        if not User.objects.filter(username="Supervisor").exists():
            return None
        return {
            "username": "Supervisor",
            "password": "Supervisor@123",
            "label": "Supervisor",
        }

    if not User.objects.filter(username="Admin").exists():
        return None
    return {
        "username": "Admin",
        "password": "Admin@123",
        "label": "SuperUser",
    }


def demo_login(request, role):
    creds = credentials_for_demo_role(role)
    if creds is None:
        raise Http404("Unknown demo role.")
    return render(
        request,
        "accounts/login.html",
        {
            "prefill_username": creds["username"],
            "prefill_password": creds["password"],
            "autologin": True,
            "demo_role_label": creds["label"],
        },
    )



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
