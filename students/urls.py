from django.urls import path
from . import views

app_name = "students"

urlpatterns = [

    path(
        "",
        views.student_list,
        name="list"
    ),

    path(
        "add/",
        views.student_create,
        name="add"
    ),

    path(
        "profile/",
        views.my_profile,
        name="my_profile"
    ),

    path(
        "<str:student_id>/",
        views.student_detail,
        name="detail"
    ),

    path(
        "<str:student_id>/edit/",
        views.student_update,
        name="edit"
    ),

    path(
        "<str:student_id>/delete/",
        views.student_delete,
        name="delete"
    ),
]