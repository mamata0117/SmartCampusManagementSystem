from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import StudentForm
from .models import Student


@login_required
def student_list(request):
    students = Student.objects.all().order_by("student_id")

    return render(request, "students/student_list.html", {
        "students": students
    })


@login_required
def student_detail(request, student_id):
    student = get_object_or_404(Student, student_id=student_id)

    return render(request, "students/student_detail.html", {
        "student": student
    })


@login_required
def student_create(request):
    if request.method == "POST":
        form = StudentForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("students:list")
    else:
        form = StudentForm()

    return render(request, "students/student_form.html", {
        "form": form,
        "title": "Add Student",
    })


@login_required
def student_update(request, student_id):
    student = get_object_or_404(Student, student_id=student_id)

    if request.method == "POST":
        form = StudentForm(request.POST, instance=student)

        if form.is_valid():
            form.save()
            return redirect(
                "students:detail",
                student_id=student.student_id
            )
    else:
        form = StudentForm(instance=student)

    return render(request, "students/student_form.html", {
        "form": form,
        "title": "Edit Student",
        "student": student,
    })


@login_required
def student_delete(request, student_id):
    student = get_object_or_404(Student, student_id=student_id)

    if request.method == "POST":
        student.delete()
        return redirect("students:list")

    return render(request, "students/student_confirm_delete.html", {
        "student": student
    })
@login_required
def my_profile(request):

    student = get_object_or_404(
        Student,
        student_id=request.user.username
    )

    return render(
        request,
        "students/my_profile.html",
        {
            "student": student
        }
    )