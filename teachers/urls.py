from django.urls import path

from . import views


app_name = "teachers"


urlpatterns = [

    # Teacher Dashboard
    path(
        "dashboard/",
        views.teacher_dashboard,
        name="dashboard"
    ),

    # Teacher List
    path(
        "",
        views.teacher_list,
        name="list"
    ),

    # Add Teacher
    path(
        "add/",
        views.add_teacher,
        name="add_teacher"
    ),

    # Teacher Detail
    path(
        "<str:teacher_id>/",
        views.teacher_detail,
        name="detail"
    ),

    # Edit Teacher
    path(
        "<str:teacher_id>/edit/",
        views.edit_teacher,
        name="edit_teacher"
    ),

]