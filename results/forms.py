from django import forms
from .models import Result


class ResultForm(forms.ModelForm):

    class Meta:
        model = Result
        fields = [
            "student",
            "subject",
            "internal_marks",
            "external_marks",
            "max_internal",
            "max_external",
            "academic_year",
            "attempt_number",
            "status",
        ]
        widgets = {
            "student": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
            "subject": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
            "internal_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.5",
                    "min": "0",
                }
            ),
            "external_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.5",
                    "min": "0",
                }
            ),
            "max_internal": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "min": "0",
                }
            ),
            "max_external": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "min": "0",
                }
            ),
            "academic_year": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. 2026",
                }
            ),
            "attempt_number": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "1",
                }
            ),
            "status": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
        }


class ResultBulkEntryForm(forms.ModelForm):

    class Meta:
        model = Result
        fields = [
            "internal_marks",
            "external_marks",
            "status",
            "attempt_number",
        ]
        widgets = {
            "internal_marks": forms.NumberInput(
                attrs={
                    "class": "form-control form-control-sm",
                    "step": "0.5",
                    "min": "0",
                    "placeholder": "e.g. 40.0 or 40.5",
                }
            ),
            "external_marks": forms.NumberInput(
                attrs={
                    "class": "form-control form-control-sm",
                    "step": "0.5",
                    "min": "0",
                    "placeholder": "e.g. 40.0 or 40.5",
                }
            ),
            "status": forms.Select(
                attrs={
                    "class": "form-select form-select-sm",
                }
            ),
            "attempt_number": forms.NumberInput(
                attrs={
                    "class": "form-control form-control-sm",
                    "min": "1",
                }
            ),
        }