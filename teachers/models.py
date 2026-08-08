from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator, MinValueValidator
from django.utils import timezone


# =================================================
# TEACHER
# =================================================

class Teacher(models.Model):

    ROLE_CHOICES = [
        ("TEACHER", "Teacher"),
        ("HOD", "Head of Department"),
    ]

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("ON_LEAVE", "On Leave"),
        ("LEFT", "Left College"),
    ]

    DEPARTMENT_CHOICES = [
        ("Computer", "Computer"),
        ("Architecture", "Architecture"),
        ("Electrical", "Electrical"),
    ]

    BLOOD_GROUP_CHOICES = [
        ("A+", "A+"),
        ("A-", "A-"),
        ("B+", "B+"),
        ("B-", "B-"),
        ("AB+", "AB+"),
        ("AB-", "AB-"),
        ("O+", "O+"),
        ("O-", "O-"),
    ]

    teacher_id = models.CharField(
        max_length=20,
        unique=True
    )
    user = models.OneToOneField(
    User,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="teacher_profile"
    )
    first_name = models.CharField(
        max_length=100
    )

    last_name = models.CharField(
        max_length=100
    )

    email = models.EmailField(
        unique=True
    )

    phone = models.CharField(
        max_length=10,
        validators=[
            RegexValidator(
                regex=r"^(97|98)\d{8}$",
                message="Phone number must be 10 digits and start with 97 or 98."
            )
        ]
    )

    date_of_birth = models.DateField(
        blank=True,
        null=True
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BLOOD_GROUP_CHOICES,
        blank=True
    )

    department = models.CharField(
        max_length=100,
        choices=DEPARTMENT_CHOICES
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="TEACHER"
    )

    qualification = models.CharField(
        max_length=200,
        blank=True
    )

    specialization = models.CharField(
        max_length=200,
        blank=True
    )

    joining_date = models.DateField(
        default=timezone.localdate
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="ACTIVE"
    )

    address = models.TextField(
        blank=True
    )

    # =================================================
    # SALARY
    # =================================================

    salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0)
        ]
    )

    salary_type = models.CharField(
        max_length=20,
        choices=[
            ("MONTHLY", "Monthly"),
            ("HOURLY", "Hourly"),
        ],
        default="MONTHLY"
    )

    # =================================================
    # AGE CALCULATION
    # =================================================

    def calculate_age(self):

        if not self.date_of_birth:
            return None

        today = timezone.localdate()

        age = (
            today.year
            - self.date_of_birth.year
        )

        if (
            (today.month, today.day)
            <
            (
                self.date_of_birth.month,
                self.date_of_birth.day
            )
        ):
            age -= 1

        return age

    # =================================================
    # STRING REPRESENTATION
    # =================================================

    def __str__(self):

        return (
            f"{self.teacher_id} - "
            f"{self.first_name} {self.last_name}"
        )


# =================================================
# SUBJECT
# =================================================

class Subject(models.Model):

    department = models.CharField(
        max_length=100,
        choices=Teacher.DEPARTMENT_CHOICES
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

    def __str__(self):

        return (
            f"{self.subject_code} - "
            f"{self.subject_name} "
            f"(Semester {self.semester})"
        )


# =================================================
# TEACHER ASSIGNMENT
# =================================================

class TeacherAssignment(models.Model):

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name="assignments"
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="assignments"
    )

    academic_year = models.CharField(
        max_length=20,
        default="2026"
    )

    def __str__(self):

        return (
            f"{self.teacher} → "
            f"{self.subject}"
        )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "teacher",
                    "subject",
                    "academic_year",
                ],
                name="unique_teacher_subject_year"
            )
        ]