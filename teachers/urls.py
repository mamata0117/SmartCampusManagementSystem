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

    # Teacher Detail
    path(
        "<str:teacher_id>/",
        views.teacher_detail,
        name="detail"
    ),

]