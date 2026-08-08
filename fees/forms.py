from django import forms

from .models import Payment


class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment

        fields = [
            "amount",
            "payment_method",
            "transaction_id",
            "remarks",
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