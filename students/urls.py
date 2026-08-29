# pyrefly: ignore [missing-import]
from django.urls import path
from . import views

app_name = "students"

urlpatterns = [
    # Main student pages
    path("", views.student_list, name="list"),
    path("add/", views.student_create, name="add"),
    path("profile/", views.my_profile, name="my_profile"),

    # Student features
    path("schedule/", views.student_schedule, name="schedule"),
    path("courses/", views.student_courses, name="courses"),

    # Student-specific pages
    path("<str:student_id>/edit/", views.student_update, name="edit"),
    path("<str:student_id>/delete/", views.student_delete, name="delete"),
    path("<str:student_id>/", views.student_detail, name="detail"),
]