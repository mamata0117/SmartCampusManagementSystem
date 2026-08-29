from django.db import models
from django.core.exceptions import ValidationError

from students.models import Student
from teachers.models import TeacherAssignment


class Attendance(models.Model):

    STATUS_CHOICES = [
        ("PRESENT", "Present"),
        ("ABSENT", "Absent"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="attendance_records"
    )

    assignment = models.ForeignKey(
        TeacherAssignment,
        on_delete=models.CASCADE,
        related_name="attendance_records"
    )

    date = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="PRESENT"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def clean(self):

        if self.student.department != self.assignment.subject.department:
            raise ValidationError(
                "Student and subject must belong to the same department."
            )

        if self.student.semester < self.assignment.subject.semester:
            raise ValidationError(
                "Student semester cannot be less than the subject semester."
            )

    class Meta:

        ordering = [
            "-date",
            "student__student_id",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "student",
                    "assignment",
                    "date",
                ],
                name="unique_student_assignment_date"
            )
        ]

    def __str__(self):

        return (
            f"{self.student.student_id} - "
            f"{self.assignment.subject.subject_code} - "
            f"{self.date} - "
            f"{self.status}"
        )