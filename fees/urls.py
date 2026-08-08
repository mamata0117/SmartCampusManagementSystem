from django.urls import path

from . import views


app_name = "fees"


urlpatterns = [

    path(
        "student/<str:student_id>/",
        views.student_fee,
        name="student_fee"
    ),

    path(
        "student/<str:student_id>/payment/",
        views.make_payment,
        name="make_payment"
    ),

]