from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from students.models import Student

from .models import Teacher, TeacherAssignment


@login_required
def teacher_dashboard(request):

    teacher = get_object_or_404(
        Teacher,
        user=request.user
    )

    # Subjects assigned to this teacher
    assignments = TeacherAssignment.objects.filter(
        teacher=teacher
    ).select_related(
        "subject"
    ).order_by(
        "subject__semester",
        "subject__subject_code"
    )

    # -------------------------------------------------
    # HOD INFORMATION
    # -------------------------------------------------

    department_teachers = Teacher.objects.none()
    department_students = Student.objects.none()
    department_subjects = TeacherAssignment.objects.none()

    if teacher.role == "HOD":

        # Teachers belonging to HOD's department
        department_teachers = Teacher.objects.filter(
            department=teacher.department
        ).order_by(
            "teacher_id"
        )

        # Students belonging to HOD's department
        department_students = Student.objects.filter(
            department=teacher.department
        ).order_by(
            "student_id"
        )

        # Subjects assigned in this department
        department_subjects = TeacherAssignment.objects.filter(
            subject__department=teacher.department
        ).select_related(
            "teacher",
            "subject"
        ).order_by(
            "subject__semester",
            "subject__subject_code"
        )

    return render(
        request,
        "teachers/teacher_dashboard.html",
        {
            "teacher": teacher,
            "assignments": assignments,

            "department_teachers": department_teachers,
            "department_students": department_students,
            "department_subjects": department_subjects,
        }
    )


@login_required
def teacher_list(request):

    teachers = Teacher.objects.all().order_by(
        "department",
        "teacher_id"
    )

    return render(
        request,
        "teachers/teacher_list.html",
        {
            "teachers": teachers,
        }
    )


@login_required
def teacher_detail(request, teacher_id):

    teacher = get_object_or_404(
        Teacher,
        teacher_id=teacher_id
    )

    return render(
        request,
        "teachers/teacher_detail.html",
        {
            "teacher": teacher,
        }
    )
