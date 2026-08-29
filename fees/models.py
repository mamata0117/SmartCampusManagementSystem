from django.db import models
from django.core.validators import MinValueValidator

from students.models import Student


class FeeStructure(models.Model):

    DEPARTMENT_CHOICES = [
        ("Computer", "Computer"),
        ("Architecture", "Architecture"),
        ("Electrical", "Electrical"),
    ]

    semester_choices = [
        (1, "Semester 1"),
        (2, "Semester 2"),
        (3, "Semester 3"),
        (4, "Semester 4"),
        (5, "Semester 5"),
        (6, "Semester 6"),
        (7, "Semester 7"),
        (8, "Semester 8"),
    ]

    department = models.CharField(
        max_length=100,
        choices=DEPARTMENT_CHOICES
    )

    semester = models.PositiveIntegerField(
        choices=semester_choices
    )

    semester_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=100000,
        validators=[
            MinValueValidator(0)
        ]
    )

    academic_year = models.CharField(
        max_length=20,
        default="2026"
    )

    tuition_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0)
        ]
    )

    library_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0)
        ]
    )

    exam_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0)
        ]
    )

    lab_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0)
        ]
    )

    is_active = models.BooleanField(
        default=True
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=["department", "semester", "academic_year"],
                name="unique_dept_sem_year_fee"
            )
        ]

        ordering = [
            "department",
            "semester"
        ]

    def save(self, *args, **kwargs):
        total_components = self.tuition_fee + self.library_fee + self.exam_fee + self.lab_fee
        if total_components > 0:
            self.semester_fee = total_components
        else:
            self.tuition_fee = self.semester_fee
        super().save(*args, **kwargs)

    def __str__(self):

        return (
            f"{self.department} - "
            f"Semester {self.semester} ({self.academic_year}) - "
            f"Rs. {self.semester_fee}"
        )


class Payment(models.Model):

    PAYMENT_METHOD_CHOICES = [
        ("BANK", "Bank"),
        ("ESEWA", "eSewa"),
        ("KHALTI", "Khalti"),
    ]

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="payments"
    )

    semester = models.PositiveIntegerField()

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(1)
        ]
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES
    )

    transaction_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    payment_date = models.DateField(
        auto_now_add=True
    )

    remarks = models.TextField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    rejection_reason = models.TextField(
        blank=True,
        null=True
    )

    payment_proof = models.FileField(
        upload_to="payment_proofs/",
        blank=True,
        null=True
    )

    def __str__(self):

        return (
            f"{self.student.student_id} - "
            f"Semester {self.semester} - "
            f"Rs. {self.amount} ({self.status})"
        )