from django.urls import path

from . import views


app_name = "results"


urlpatterns = [
    path(
        "student/<str:student_id>/",
        views.student_result,
        name="student_result",
    ),
]