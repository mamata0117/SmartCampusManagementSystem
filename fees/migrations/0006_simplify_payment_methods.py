from django.db import migrations, models


OLD_BANKS = ("NABIL", "GLOBAL_IME", "NIC_ASIA")


def map_named_banks_to_bank(apps, schema_editor):
    Payment = apps.get_model("fees", "Payment")
    Payment.objects.filter(payment_method__in=OLD_BANKS).update(payment_method="BANK")


class Migration(migrations.Migration):

    dependencies = [
        ("fees", "0005_remove_feestructure_unique_department_semester_fee_and_more"),
    ]

    operations = [
        migrations.RunPython(map_named_banks_to_bank, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="payment",
            name="payment_method",
            field=models.CharField(
                choices=[
                    ("BANK", "Bank"),
                    ("ESEWA", "eSewa"),
                    ("KHALTI", "Khalti"),
                ],
                max_length=20,
            ),
        ),
    ]
