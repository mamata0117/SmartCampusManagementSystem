from django import forms
from .models import Student


class StudentForm(forms.ModelForm):

    class Meta:
        model = Student

        fields = [
            "student_id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "blood_group",
            "date_of_birth",
            "admission_date",
            "department",
            "semester",
            "status",
            "leaving_date",
            "permanent_address",
            "temporary_address",
            "guardian_name",
            "guardian_relationship",
            "guardian_phone",
            "guardian_occupation",
        ]

        widgets = {

            # =========================
            # BASIC STUDENT INFORMATION
            # =========================

            "student_id": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Example: A1-001",
                }
            ),

            "first_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter first name",
                }
            ),

            "last_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter last name",
                }
            ),

            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "example@gmail.com",
                }
            ),

            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "98XXXXXXXX",
                }
            ),

            "blood_group": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "date_of_birth": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),


            # =========================
            # ACADEMIC INFORMATION
            # =========================

            "admission_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),

            "department": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "semester": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "1",
                    "max": "8",
                    "placeholder": "Enter current semester",
                }
            ),

            "status": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "leaving_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),


            # =========================
            # ADDRESS INFORMATION
            # =========================

            "permanent_address": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter permanent address",
                }
            ),

            "temporary_address": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter temporary address",
                }
            ),


            # =========================
            # GUARDIAN INFORMATION
            # =========================

            "guardian_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter guardian name",
                }
            ),

            "guardian_relationship": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Example: Father, Mother, Uncle",
                }
            ),

            "guardian_phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "98XXXXXXXX",
                }
            ),

            "guardian_occupation": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Example: Teacher, Farmer, Engineer",
                }
            ),
        }


    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # =========================
        # DATE INPUT FORMATS
        # =========================

        self.fields["date_of_birth"].input_formats = [
            "%Y-%m-%d"
        ]

        self.fields["admission_date"].input_formats = [
            "%Y-%m-%d"
        ]

        self.fields["leaving_date"].input_formats = [
            "%Y-%m-%d"
        ]


        # =========================
        # STUDENT ID
        # =========================
        #
        # Student ID can be entered when
        # creating a student.
        #
        # When editing an existing student,
        # the ID becomes read-only because
        # Student ID is permanent.
        #

        if self.instance and self.instance.pk:

            self.fields["student_id"].widget.attrs["readonly"] = True


        # =========================
        # GUARDIAN PHONE VALIDATION
        # =========================

        self.fields["guardian_phone"].validators = [
            self.validate_guardian_phone
        ]


    def validate_guardian_phone(self, value):

        if not value:
            return value

        import re

        if not re.match(r"^(97|98)\d{8}$", value):

            raise forms.ValidationError(
                "Guardian phone number must be 10 digits "
                "and start with 97 or 98."
            )

        return value

    def clean_semester(self):
        semester = self.cleaned_data.get("semester")
        if semester is not None and (semester < 1 or semester > 8):
            raise forms.ValidationError("Semester must contain a valid value from 1 to 8.")
        return semester