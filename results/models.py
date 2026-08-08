from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

from students.models import Student


class Result(models.Model):

    GRADE_CHOICES = [
        ("A+", "A+"),
        ("A", "A"),
        ("B+", "B+"),
        ("B", "B"),
        ("C+", "C+"),
        ("C", "C"),
        ("D", "D"),
        ("F", "F"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="results"
    )

    semester = models.PositiveIntegerField(
        choices=[
            (1, "Semester 1"),
            (2, "Semester 2"),
            (3, "Semester 3"),
            (4, "Semester 4"),
            (5, "Semester 5"),
            (6, "Semester 6"),
            (7, "Semester 7"),
            (8, "Semester 8"),
        ]
    )

    subject_code = models.CharField(
        max_length=20
    )

    subject_name = models.CharField(
        max_length=150
    )

    credit_hours = models.PositiveIntegerField(
        default=3
    )

    full_marks = models.PositiveIntegerField(
        default=100
    )

    obtained_marks = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ]
    )

    grade = models.CharField(
        max_length=2,
        choices=GRADE_CHOICES,
        blank=True
    )

    grade_point = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )

    published = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        ordering = [
            "semester",
            "subject_code"
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "student",
                    "semester",
                    "subject_code"
                ],
                name="unique_student_semester_subject"
            )
        ]

    def calculate_grade(self):

        marks = float(self.obtained_marks)

        if marks >= 90:
            return "A+", 4.0

        elif marks >= 80:
            return "A", 3.6

        elif marks >= 70:
            return "B+", 3.2

        elif marks >= 60:
            return "B", 2.8

        elif marks >= 50:
            return "C+", 2.4

        elif marks >= 40:
            return "C", 2.0

        elif marks >= 30:
            return "D", 1.6

        else:
            return "F", 0.0

    def save(self, *args, **kwargs):

        self.grade, self.grade_point = self.calculate_grade()

        super().save(*args, **kwargs)

    def __str__(self):

        return (
            f"{self.student.student_id} - "
            f"Semester {self.semester} - "
            f"{self.subject_name}"
        )
