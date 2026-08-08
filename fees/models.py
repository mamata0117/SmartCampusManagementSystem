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

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=["department", "semester"],
                name="unique_department_semester_fee"
            )
        ]

        ordering = [
            "department",
            "semester"
        ]

    def __str__(self):

        return (
            f"{self.department} - "
            f"Semester {self.semester} - "
            f"Rs. {self.semester_fee}"
        )


class Payment(models.Model):

    PAYMENT_METHOD_CHOICES = [

        # Bank Payments
        ("NABIL", "Nabil Bank"),
        ("GLOBAL_IME", "Global IME Bank"),
        ("NIC_ASIA", "NIC ASIA Bank"),

        # Digital Wallets
        ("ESEWA", "eSewa"),
        ("KHALTI", "Khalti"),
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

    def __str__(self):

        return (
            f"{self.student.student_id} - "
            f"Semester {self.semester} - "
            f"Rs. {self.amount}"
        )