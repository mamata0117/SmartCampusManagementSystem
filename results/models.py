from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from decimal import Decimal

from students.models import Student
from teachers.models import Teacher, Subject


class ResultConfig(models.Model):
    program = models.CharField(
        max_length=100,
        unique=True,
        help_text="e.g. Computer, Architecture, Electrical"
    )
    internal_weight = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.50")
    )
    external_weight = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.50")
    )
    internal_pass_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("45.00")
    )
    external_pass_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("45.00")
    )
    final_pass_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("45.00")
    )

    def __str__(self):
        return f"{self.program} Config"


MARK_HALF_STEP = Decimal("0.5")
MARK_HALF_STEP_MESSAGE = "Marks must be in steps of 0.5 (for example 40.0 or 40.5)."


def is_half_step_mark(value):
    if value is None:
        return True
    return Decimal(value) % MARK_HALF_STEP == 0


def calculate_grade_details(obtained_marks):
    """Centralized grading service for Purbanchal University Undergraduate Engineering."""
    marks = float(obtained_marks)
    if marks >= 90:
        return "A+", Decimal("4.00")
    elif marks >= 80:
        return "A", Decimal("3.75")
    elif marks >= 70:
        return "B+", Decimal("3.50")
    elif marks >= 60:
        return "B", Decimal("3.00")
    elif marks >= 50:
        return "C", Decimal("2.50")
    elif marks >= 40:
        return "D", Decimal("1.75")
    else:
        return "F", Decimal("0.00")


class Result(models.Model):

    GRADE_CHOICES = [
        ("A+", "A+"),
        ("A", "A"),
        ("B+", "B+"),
        ("B", "B"),
        ("C", "C"),
        ("D", "D"),
        ("F", "F"),
    ]

    STATUS_CHOICES = [
        ("PASS", "Pass"),
        ("FAIL", "Fail"),
        ("NOT_QUALIFIED", "Not Qualified"),
        ("INCOMPLETE", "Incomplete"),
        ("WITHHELD", "Withheld"),
        ("ABSENT", "Absent"),
    ]

    WORKFLOW_STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("SUBMITTED", "Submitted"),
        ("CORRECTION_REQUIRED", "Correction Required"),
        ("APPROVED", "Approved"),
        ("PUBLISHED", "Published"),
        ("WITHHELD", "Withheld"),
        ("INCOMPLETE", "Incomplete"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="results"
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="results"
    )

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="results"
    )

    full_marks = models.PositiveIntegerField(
        default=100
    )

    obtained_marks = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00")
    )

    internal_marks = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    external_marks = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    max_internal = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("50.00")
    )

    max_external = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("50.00")
    )

    academic_year = models.CharField(
        max_length=20,
        default="2026"
    )

    attempt_number = models.IntegerField(
        default=1
    )

    grade = models.CharField(
        max_length=2,
        choices=GRADE_CHOICES,
        blank=True
    )

    grade_point = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("0.00")
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="INCOMPLETE"
    )

    workflow_status = models.CharField(
        max_length=25,
        choices=WORKFLOW_STATUS_CHOICES,
        default="DRAFT"
    )

    rejection_reason = models.TextField(
        blank=True,
        null=True
    )

    # Workflow tracking details
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="results_submitted"
    )
    submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="results_approved"
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )
    published_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="results_published"
    )
    published_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def clean(self):
        super().clean()
        if self.student and self.subject:
            # Enforce department validation
            if self.student.department != self.subject.department:
                raise ValidationError(
                    f"Student belongs to '{self.student.department}' department, "
                    f"but subject belongs to '{self.subject.department}' department."
                )
            # Enforce student semester check
            if self.student.semester < self.subject.semester:
                raise ValidationError(
                    f"Student is in Semester {self.student.semester}, "
                    f"but subject is for Semester {self.subject.semester}."
                )
        mark_errors = {}
        if self.internal_marks is not None:
            if self.internal_marks < 0 or self.internal_marks > self.max_internal:
                mark_errors["internal_marks"] = (
                    f"Internal marks must be between 0 and {self.max_internal}."
                )
            elif not is_half_step_mark(self.internal_marks):
                mark_errors["internal_marks"] = MARK_HALF_STEP_MESSAGE
        if self.external_marks is not None:
            if self.external_marks < 0 or self.external_marks > self.max_external:
                mark_errors["external_marks"] = (
                    f"External marks must be between 0 and {self.max_external}."
                )
            elif not is_half_step_mark(self.external_marks):
                mark_errors["external_marks"] = MARK_HALF_STEP_MESSAGE
        if mark_errors:
            raise ValidationError(mark_errors)

    def save(self, *args, **kwargs):
        self.clean()
        
        # Load config details
        try:
            config = ResultConfig.objects.get(program=self.subject.department)
            i_weight = config.internal_weight
            e_weight = config.external_weight
            i_pass_p = config.internal_pass_percent
            e_pass_p = config.external_pass_percent
            f_pass_p = config.final_pass_percent
        except Exception:
            i_weight = Decimal("0.50")
            e_weight = Decimal("0.50")
            i_pass_p = Decimal("40.00")
            e_pass_p = Decimal("40.00")
            f_pass_p = Decimal("40.00")

        # Perform system evaluations - Ignoring incoming tampered values
        if self.internal_marks is not None and self.external_marks is not None:
            contrib_i = (self.internal_marks / self.max_internal) * 100 * i_weight
            contrib_e = (self.external_marks / self.max_external) * 100 * e_weight
            self.obtained_marks = contrib_i + contrib_e

            # Percentage pass rules checks
            internal_pct = (self.internal_marks / self.max_internal) * 100
            external_pct = (self.external_marks / self.max_external) * 100

            internal_passed = internal_pct >= i_pass_p
            external_passed = external_pct >= e_pass_p
            final_passed = self.obtained_marks >= f_pass_p

            if not internal_passed:
                self.status = "NOT_QUALIFIED"
                self.grade = "F"
                self.grade_point = Decimal("0.00")
            elif not external_passed:
                self.status = "FAIL"
                self.grade = "F"
                self.grade_point = Decimal("0.00")
            elif not final_passed:
                self.status = "FAIL"
                self.grade = "F"
                self.grade_point = Decimal("0.00")
            else:
                self.status = "PASS"
                self.grade, self.grade_point = calculate_grade_details(self.obtained_marks)
        else:
            self.obtained_marks = Decimal("0.00")
            self.grade = "F"
            self.grade_point = Decimal("0.00")
            self.status = "INCOMPLETE"

        # Special overrides
        if self.status in ["ABSENT", "WITHHELD"]:
            self.obtained_marks = Decimal("0.00")
            self.grade = "F"
            self.grade_point = Decimal("0.00")

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.student_id} - {self.subject.subject_code} (Att: {self.attempt_number})"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "student",
                    "subject",
                    "attempt_number",
                ],
                name="unique_student_subject_attempt"
            )
        ]
        ordering = [
            "subject__semester",
            "subject__subject_code",
            "attempt_number",
        ]


class ResultAuditLog(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True
    )
    action = models.CharField(
        max_length=200
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE
    )
    attempt_number = models.IntegerField(
        default=1
    )
    old_internal = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )
    new_internal = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )
    old_external = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )
    new_external = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )
    old_status = models.CharField(
        max_length=20,
        null=True,
        blank=True
    )
    new_status = models.CharField(
        max_length=20,
        null=True,
        blank=True
    )
    timestamp = models.DateTimeField(
        auto_now_add=True
    )
    reason = models.TextField(
        blank=True,
        null=True
    )

    def __str__(self):
        return f"Audit log: {self.action} at {self.timestamp}"