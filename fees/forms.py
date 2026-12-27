from django import forms

from .models import Payment
from .receipts import ACCEPT, receipt_content_type


class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment

        fields = [
            "amount",
            "payment_method",
            "transaction_id",
            "remarks",
            "payment_proof",
        ]

        widgets = {

            "amount": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter payment amount",
                    "min": "1",
                    "step": "1",
                }
            ),

            "payment_method": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "transaction_id": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter transaction / reference number",
                }
            ),

            "remarks": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Optional remarks",
                }
            ),

            "payment_proof": forms.FileInput(
                attrs={
                    "class": "form-control",
                    "accept": ACCEPT,
                }
            ),
        }

    def __init__(self, *args, **kwargs):

        self.remaining = kwargs.pop("remaining", None)

        super().__init__(*args, **kwargs)

    def clean_amount(self):

        amount = self.cleaned_data.get("amount")

        if amount is None:
            return amount

        if amount <= 0:
            raise forms.ValidationError(
                "Payment amount must be greater than zero."
            )

        if self.remaining is not None and amount > self.remaining:
            raise forms.ValidationError(
                f"Payment cannot exceed the remaining fee of "
                f"Rs. {self.remaining:.2f}."
            )

        return amount

    def clean_payment_proof(self):

        proof = self.cleaned_data.get("payment_proof")

        if proof and receipt_content_type(proof.name, proof) is None:
            raise forms.ValidationError(
                "Upload a PDF or an image (JPG, PNG, GIF or WebP)."
            )

        return proof

    def clean(self):

        cleaned_data = super().clean()

        payment_method = cleaned_data.get("payment_method")
        transaction_id = cleaned_data.get("transaction_id")

        if payment_method and not transaction_id:

            self.add_error(
                "transaction_id",
                "Transaction / reference number is required."
            )

        return cleaned_data


from .models import FeeStructure

class FeeStructureForm(forms.ModelForm):
    class Meta:
        model = FeeStructure
        fields = [
            "department",
            "semester",
            "academic_year",
            "tuition_fee",
            "library_fee",
            "exam_fee",
            "lab_fee",
            "is_active",
        ]
        widgets = {
            "department": forms.Select(attrs={"class": "form-select"}),
            "semester": forms.Select(attrs={"class": "form-select"}),
            "academic_year": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 2082/83"}),
            "tuition_fee": forms.NumberInput(attrs={"class": "form-control", "min": "0", "placeholder": "0.00"}),
            "library_fee": forms.NumberInput(attrs={"class": "form-control", "min": "0", "placeholder": "0.00"}),
            "exam_fee": forms.NumberInput(attrs={"class": "form-control", "min": "0", "placeholder": "0.00"}),
            "lab_fee": forms.NumberInput(attrs={"class": "form-control", "min": "0", "placeholder": "0.00"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
