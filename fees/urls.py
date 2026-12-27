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

    path(
        "dashboard/",
        views.admin_fee_dashboard,
        name="admin_dashboard"
    ),

    path(
        "payment/<int:payment_id>/review/",
        views.review_payment,
        name="review_payment"
    ),

    path(
        "payment/<int:payment_id>/receipt/",
        views.payment_receipt,
        name="payment_receipt"
    ),

    path(
        "structures/add/",
        views.fee_structure_create,
        name="fee_structure_add"
    ),

    path(
        "structures/<int:pk>/edit/",
        views.fee_structure_edit,
        name="fee_structure_edit"
    ),

    path(
        "structures/<int:pk>/toggle/",
        views.fee_structure_toggle_active,
        name="fee_structure_toggle"
    ),

]