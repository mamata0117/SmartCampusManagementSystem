from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required

from students.models import Student


@login_required
def home(request):

    student = None

    try:
        student = Student.objects.get(
            student_id=request.user.username
        )
    except Student.DoesNotExist:
        pass

    return render(
        request,
        "accounts/home.html",
        {
            "student": student,
        }
    )


def register(request):

    if request.method == "POST":

        form = UserCreationForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("login")

    else:
        form = UserCreationForm()

    return render(
        request,
        "accounts/register.html",
        {
            "form": form
        }
    )
