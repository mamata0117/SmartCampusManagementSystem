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
        "get-subjects/",
        views.get_subjects,
        name="get_subjects"
    ),

    path(
        "student/",
        views.student_attendance,
        name="student_attendance"
    ),

]