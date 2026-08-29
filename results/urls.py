# pyrefly: ignore [missing-import]
from django.urls import path
from . import views

app_name = "results"

urlpatterns = [
    # Student results view
    path(
        "student/<str:student_id>/",
        views.student_result,
        name="student_result",
    ),
    # Student transcript view
    path(
        "student/<str:student_id>/transcript/",
        views.student_transcript,
        name="student_transcript",
    ),
    # Student PDF download view
    path(
        "student/<str:student_id>/pdf/",
        views.student_result_pdf,
        name="student_result_pdf",
    ),
    # Teacher/Admin: Manage results dashboard
    path(
        "manage/",
        views.manage_results,
        name="manage_results",
    ),
    # Teacher: Enter results for specific subject
    path(
        "subject/<int:subject_id>/",
        views.enter_results,
        name="enter_results",
    ),
    # Admin: Review results for specific subject
    path(
        "subject/<int:subject_id>/review/",
        views.admin_review_subject_results,
        name="admin_review_subject_results",
    ),
    # Admin: Approve results
    path(
        "subject/<int:subject_id>/approve/",
        views.admin_approve_subject_results,
        name="admin_approve_subject_results",
    ),
    # Admin: Reject results
    path(
        "subject/<int:subject_id>/reject/",
        views.admin_reject_subject_results,
        name="admin_reject_subject_results",
    ),
    # Admin: Publish results confirm
    path(
        "subject/<int:subject_id>/publish-confirm/",
        views.admin_publish_subject_results_confirm,
        name="admin_publish_subject_results_confirm",
    ),
    # Admin: Publish results
    path(
        "subject/<int:subject_id>/publish/",
        views.admin_publish_subject_results,
        name="admin_publish_subject_results",
    ),
    # Admin: Audit modification on published result
    path(
        "change-published/<int:result_id>/",
        views.admin_change_published_mark,
        name="admin_change_published_mark",
    ),
]