from django.urls import path

from . import views


app_name = "attendance"


urlpatterns = [

    path(
        "",
        views.take_attendance,
        name="take_attendance"
    ),

    path(
        "student/",
        views.student_attendance,
        name="student_attendance"
    ),

]