from django import forms

from .models import Result


class ResultForm(forms.ModelForm):

    class Meta:

        model = Result

        fields = [
            "student",
            "semester",
            "subject_code",
            "subject_name",
            "credit_hours",
            "full_marks",
            "obtained_marks",
            "published",
        ]

        widgets = {

            "student": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "semester": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "subject_code": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Example: CSC201",
                }
            ),

            "subject_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Example: Data Structures",
                }
            ),

            "credit_hours": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "1",
                }
            ),

            "full_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "1",
                }
            ),

            "obtained_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                    "max": "100",
                    "step": "0.01",
                }
            ),

            "published": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }