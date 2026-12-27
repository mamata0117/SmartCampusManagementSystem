from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.core.exceptions import PermissionDenied

from accounts.context_processors import is_operational_staff
from .forms import StudentForm
from .models import Student


@login_required
def student_list(request):
    is_staff = is_operational_staff(request.user)
    from teachers.models import Teacher
    is_teacher = Teacher.for_user(request.user) is not None
    
    if not (is_staff or is_teacher):
        raise PermissionDenied("You do not have permission to view the student list.")
        
    students = Student.objects.all().order_by("student_id")

    return render(request, "students/student_list.html", {
        "students": students
    })


@login_required
def student_detail(request, student_id):
    is_staff = is_operational_staff(request.user)
    from teachers.models import Teacher
    is_teacher = Teacher.for_user(request.user) is not None
    is_self = Student.is_self(request.user, student_id)
    
    if not (is_staff or is_teacher or is_self):
        raise PermissionDenied("You do not have permission to view this student profile.")
        
    student = get_object_or_404(Student, student_id=student_id)

    return render(request, "students/student_detail.html", {
        "student": student
    })


from django.contrib import messages

@login_required
def student_create(request):
    if not is_operational_staff(request.user):
        messages.error(request, "Only administrators and staff can register new students.")
        return redirect("students:list")

    if request.method == "POST":
        form = StudentForm(request.POST)

        if form.is_valid():
            student = form.save()
            messages.success(
                request,
                f"Student {student.first_name} {student.last_name} was registered."
            )
            if student.initial_password:
                messages.warning(
                    request,
                    f"Login: {student.user.username} / {student.initial_password} "
                    "- write this password down now, it will not be shown again."
                )
            return redirect("students:list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = StudentForm()

    return render(request, "students/student_form.html", {
        "form": form,
        "title": "Add Student",
    })


@login_required
def student_update(request, student_id):
    if not is_operational_staff(request.user):
        messages.error(request, "Only administrators and staff can edit student records.")
        return redirect("students:list")

    student = get_object_or_404(Student, student_id=student_id)

    if request.method == "POST":
        form = StudentForm(request.POST, instance=student)

        if form.is_valid():
            form.save()
            messages.success(request, f"Student {student.first_name} {student.last_name} was successfully updated.")
            return redirect(
                "students:detail",
                student_id=student.student_id
            )
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = StudentForm(instance=student)

    return render(request, "students/student_form.html", {
        "form": form,
        "title": "Edit Student",
        "student": student,
    })


@login_required
def student_delete(request, student_id):
    if not is_operational_staff(request.user):
        messages.error(request, "Only administrators and staff can delete student records.")
        return redirect("students:list")

    student = get_object_or_404(Student, student_id=student_id)

    if request.method == "POST":
        login_user = student.user
        student.delete()
        if login_user:
            login_user.delete()
        messages.success(request, "Student record was successfully deleted.")
        return redirect("students:list")

    return render(request, "students/student_confirm_delete.html", {
        "student": student
    })
@login_required
def my_profile(request):
    student = Student.for_user(request.user)
    if student is None:
        raise PermissionDenied("No student profile is linked to this login.")
    return render(request, "students/my_profile.html", {"student": student})


from teachers.models import Subject


@login_required
def student_schedule(request):
    student = Student.for_user(request.user)
    if student is None:
        raise PermissionDenied("No student profile is linked to this login.")
    subjects = Subject.objects.filter(department=student.department, semester=student.semester).order_by("subject_code")
    return render(request, "students/schedule.html", {
        "student": student,
        "subjects": subjects,
    })


@login_required
def student_courses(request):
    student = Student.for_user(request.user)
    if student is None:
        raise PermissionDenied("No student profile is linked to this login.")
    subjects = Subject.objects.filter(department=student.department).order_by("semester", "subject_code")
    return render(request, "students/courses.html", {
        "student": student,
        "subjects": subjects,
    })