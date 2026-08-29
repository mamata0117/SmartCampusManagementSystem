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
        ("SUPERVISOR", "Supervisor"),
    ]

    ROLE_LOGIN = {
        "TEACHER": "Teacher@123",
        "HOD": "HOD@123",
        "SUPERVISOR": "Supervisor@123",
    }

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("ON_LEAVE", "On Leave"),
        ("LEFT", "Left College"),
    ]

    DEPARTMENT_CHOICES = [
        ("Computer", "Computer"),
        ("Architecture", "Architecture"),
        ("Electrical", "Electrical"),
        ("Civil", "Civil Engineering"),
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

    @classmethod
    def manager_for(cls, user):
        teacher = cls.for_user(user)
        if teacher and teacher.role == "HOD":
            return teacher
        return None

    def can_manage(self, other):
        if self.role != "HOD" or other is None:
            return False
        if other.role == "SUPERVISOR":
            return False
        return other.department == self.department

    @classmethod
    def login_for_role(cls, role, teacher_id, exclude_user=None):
        password = cls.ROLE_LOGIN.get(role, f"{role.title()}@123")
        return teacher_id, password

    @classmethod
    def for_user(cls, user):
        if not user or not getattr(user, "is_authenticated", False):
            return None
        try:
            return user.teacher_profile
        except cls.DoesNotExist:
            pass
        return cls.objects.filter(teacher_id=user.username).first()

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
# PROGRAM & SEMESTER
# =================================================

class Program(models.Model):
    name = models.CharField(max_length=150, unique=True)
    department = models.CharField(max_length=100, choices=Teacher.DEPARTMENT_CHOICES)

    def __str__(self):
        return self.name


class Semester(models.Model):
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="semesters")
    semester_number = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.program.name} - Semester {self.semester_number}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["program", "semester_number"],
                name="unique_program_semester_num"
            )
        ]


# =================================================
# SUBJECT / COURSE
# =================================================

class Subject(models.Model):

    COURSE_TYPE_CHOICES = [
        ("Theory", "Theory"),
        ("Practical", "Practical"),
        ("Lab", "Lab"),
        ("Project", "Project"),
        ("Elective", "Elective"),
    ]

    COURSE_STATUS_CHOICES = [
        ("Active", "Active"),
        ("Inactive", "Inactive"),
    ]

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

    program_ref = models.ForeignKey(
        Program,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subjects"
    )

    program = models.CharField(
        max_length=150,
        default="Bachelor of Civil Engineering"
    )

    course_type = models.CharField(
        max_length=50,
        choices=COURSE_TYPE_CHOICES,
        default="Theory"
    )

    status = models.CharField(
        max_length=20,
        choices=COURSE_STATUS_CHOICES,
        default="Active"
    )

    def __str__(self):

        return (
            f"{self.subject_code} - "
            f"{self.subject_name} "
            f"(Semester {self.semester})"
        )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["subject_code", "program"],
                name="unique_subject_code_program"
            )
        ]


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