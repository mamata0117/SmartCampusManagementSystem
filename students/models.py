from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from accounts.passwords import generate_password


class Student(models.Model):

    # Set only on the instance that just created its login account, so the
    # random password can be shown once. It is never stored.
    initial_password = None

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("GRADUATED", "Graduated"),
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

    # -------------------------------------------------
    # BASIC STUDENT INFORMATION
    # -------------------------------------------------

    student_id = models.CharField(
        max_length=20,
        unique=True
    )

    roll_number = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile",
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
                message=(
                    "Phone number must be 10 digits "
                    "and start with 97 or 98."
                ),
            )
        ],
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BLOOD_GROUP_CHOICES,
        blank=True
    )

    # -------------------------------------------------
    # DATE OF BIRTH
    # -------------------------------------------------

    # Existing students may have NULL DOB.
    # We will fill those manually later.
    date_of_birth = models.DateField(
        null=True,
        blank=True
    )

    admission_date = models.DateField(
        default=timezone.localdate
    )

    # -------------------------------------------------
    # ACADEMIC INFORMATION
    # -------------------------------------------------

    department = models.CharField(
        max_length=100,
        choices=DEPARTMENT_CHOICES
    )

    # Student's current semester.
    semester = models.IntegerField(
        default=1
    )

    # Original semester when the student was registered.
    starting_semester = models.IntegerField(
        default=1,
        editable=False
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="ACTIVE"
    )

    leaving_date = models.DateField(
        null=True,
        blank=True
    )

    # -------------------------------------------------
    # ADDRESS INFORMATION
    # -------------------------------------------------

    permanent_address = models.TextField(
        blank=True
    )

    temporary_address = models.TextField(
        blank=True
    )

    # -------------------------------------------------
    # GUARDIAN INFORMATION
    # -------------------------------------------------

    guardian_name = models.CharField(
        max_length=150,
        blank=True
    )

    guardian_relationship = models.CharField(
        max_length=50,
        blank=True
    )

    guardian_phone = models.CharField(
        max_length=10,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^(97|98)\d{8}$",
                message=(
                    "Guardian phone number must be 10 digits "
                    "and start with 97 or 98."
                ),
            )
        ],
    )

    guardian_occupation = models.CharField(
        max_length=100,
        blank=True
    )

    # -------------------------------------------------
    # AUTOMATIC SEMESTER CALCULATION
    # -------------------------------------------------

    def calculate_semester(self):

        # Graduated or left students do not progress.
        if self.status != "ACTIVE":
            return self.semester

        if not self.admission_date:
            return self.semester

        today = timezone.localdate()

        months = (
            (today.year - self.admission_date.year) * 12
            + (today.month - self.admission_date.month)
        )

        if today.day < self.admission_date.day:
            months -= 1

        semesters_passed = months // 6

        current_semester = (
            self.starting_semester
            + semesters_passed
        )

        # Maximum semester is 8.
        return min(current_semester, 8)

    # -------------------------------------------------
    # AUTOMATIC ROLL NUMBER
    # -------------------------------------------------

    def get_roll_number(self):

        department_codes = {
            "Computer": "81",
            "Architecture": "61",
            "Electrical": "71",
        }

        department_code = department_codes.get(
            self.department
        )

        if not department_code:
            return None

        if not self.student_id:
            return None

        try:
            # C1-001 → 001
            # A1-015 → 015
            # E1-020 → 020

            sequence = int(
                self.student_id.split("-")[-1]
            )

        except (ValueError, AttributeError):

            return None

        return (
            f"{department_code}"
            f"{self.semester}"
            f"{sequence:02d}"
        )

    @classmethod
    def for_user(cls, user):
        if not user or not getattr(user, "is_authenticated", False):
            return None
        try:
            return user.student_profile
        except cls.DoesNotExist:
            pass
        return cls.objects.filter(
            models.Q(roll_number=user.username) | models.Q(student_id=user.username)
        ).first()

    @classmethod
    def is_self(cls, user, student_id):
        profile = cls.for_user(user)
        return bool(profile and profile.student_id == student_id)

    def login_username(self):
        return self.roll_number or self.student_id

    def _ensure_login_account(self):
        username = self.login_username()
        if not username:
            return

        user = self.user
        if user is None:
            user = User.objects.filter(username=username).first()
            if user is None and self.student_id != username:
                user = User.objects.filter(username=self.student_id).first()
            if user is None:
                self.initial_password = generate_password()
                user = User.objects.create_user(
                    username=username,
                    email=self.email or "",
                    password=self.initial_password,
                    first_name=self.first_name,
                    last_name=self.last_name,
                )
            type(self).objects.filter(pk=self.pk).update(user=user)
            self.user = user

        fields = []
        if user.username != username:
            if not User.objects.filter(username=username).exclude(pk=user.pk).exists():
                user.username = username
                fields.append("username")
        if user.first_name != self.first_name:
            user.first_name = self.first_name
            fields.append("first_name")
        if user.last_name != self.last_name:
            user.last_name = self.last_name
            fields.append("last_name")
        if self.email and user.email != self.email:
            user.email = self.email
            fields.append("email")
        if fields:
            user.save(update_fields=fields)

    # -------------------------------------------------
    # AUTOMATIC AGE CALCULATION
    # -------------------------------------------------

    def calculate_age(self):

        # Student has no DOB yet.
        if not self.date_of_birth:
            return None

        today = timezone.localdate()

        age = (
            today.year
            - self.date_of_birth.year
        )

        # Birthday has not happened yet this year.
        if (
            (today.month, today.day)
            < (
                self.date_of_birth.month,
                self.date_of_birth.day
            )
        ):
            age -= 1

        return age

    # -------------------------------------------------
    # SAVE
    # -------------------------------------------------

    def save(self, *args, **kwargs):

        # Remember starting semester
        # when student is first created.
        if not self.pk:

            self.starting_semester = (
                self.semester
            )

        # Automatically progress semester
        # while student is active.
        if self.status == "ACTIVE":

            self.semester = (
                self.calculate_semester()
            )

        self.roll_number = self.get_roll_number() or self.student_id

        super().save(*args, **kwargs)
        self._ensure_login_account()

    # -------------------------------------------------
    # STRING REPRESENTATION
    # -------------------------------------------------

    @property
    def get_attendance_percentage(self):
        total = self.attendance_records.count()
        if total > 0:
            present = self.attendance_records.filter(status="PRESENT").count()
            return round((present / total) * 100, 2)
        return 0.0

    def __str__(self):

        return (
            f"{self.first_name} "
            f"{self.last_name}"
        )