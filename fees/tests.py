import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from students.models import Student
from fees.models import FeeStructure, Payment
from fees.forms import PaymentForm
from decimal import Decimal

class FeeViewsTestCase(TestCase):

    def setUp(self):
        # Create users
        self.user1 = User.objects.create_user(username="S001", password="password")
        self.user2 = User.objects.create_user(username="S002", password="password")
        self.admin_user = User.objects.create_user(username="admin", password="password", is_staff=True)
        self.teacher_user = User.objects.create_user(username="teacher", password="password")
        
        # Create students
        self.student1 = Student.objects.create(
            student_id="S001",
            first_name="Alice",
            last_name="Smith",
            email="alice@smith.com",
            phone="9876543210",
            department="Computer",
            semester=1
        )
        self.student2 = Student.objects.create(
            student_id="S002",
            first_name="Bob",
            last_name="Johnson",
            email="bob@johnson.com",
            phone="9876543211",
            department="Computer",
            semester=1
        )
        
        # Create teacher
        from teachers.models import Teacher
        self.teacher = Teacher.objects.create(
            teacher_id="T001",
            user=self.teacher_user,
            first_name="Jane",
            last_name="Doe",
            email="jane@doe.com",
            phone="9876543222",
            department="Computer",
            role="TEACHER"
        )
        
        # Create fee structure
        self.fee_structure = FeeStructure.objects.create(
            department="Computer",
            semester=1,
            semester_fee=10000.00
        )

    def test_fee_views_idor_restricted(self):
        self.client.login(username="S001", password="password")
        
        # S001 viewing own fee page -> 200 OK
        response = self.client.get(f"/fees/student/{self.student1.student_id}/")
        self.assertEqual(response.status_code, 200)
        
        # S001 viewing S002 fee page -> 403 Forbidden
        response = self.client.get(f"/fees/student/{self.student2.student_id}/")
        self.assertEqual(response.status_code, 403)
        
        # S001 making payment page for S002 -> 403 Forbidden
        response = self.client.get(f"/fees/student/{self.student2.student_id}/payment/")
        self.assertEqual(response.status_code, 403)

    def test_payment_form_validation(self):
        # Remaining is 10000.00
        form_data = {
            "amount": 15000.00,  # Exceeds remaining
            "payment_method": "ESEWA",
            "transaction_id": "TXN123",
            "remarks": "Test payment"
        }
        form = PaymentForm(data=form_data, remaining=Decimal("10000.00"))
        self.assertFalse(form.is_valid())
        self.assertIn("amount", form.errors)
        self.assertEqual(form.errors["amount"][0], "Payment cannot exceed the remaining fee of Rs. 10000.00.")
        
        # Valid payment amount
        form_data_valid = {
            "amount": 5000.00,
            "payment_method": "ESEWA",
            "transaction_id": "TXN123",
            "remarks": "Test payment"
        }
        form_valid = PaymentForm(data=form_data_valid, remaining=Decimal("10000.00"))
        self.assertTrue(form_valid.is_valid())

    def test_admin_cannot_submit_payment(self):
        self.client.login(username="admin", password="password")
        # Try to view payment page -> 403 Forbidden
        response = self.client.get(f"/fees/student/{self.student1.student_id}/payment/")
        self.assertEqual(response.status_code, 403)
        
        # Try to post a payment -> 403 Forbidden
        response = self.client.post(f"/fees/student/{self.student1.student_id}/payment/", {
            "amount": 5000.00,
            "payment_method": "ESEWA",
            "transaction_id": "TXN123"
        })
        self.assertEqual(response.status_code, 403)

    def test_student_cannot_approve_payment(self):
        payment = Payment.objects.create(
            student=self.student1,
            semester=1,
            amount=5000.00,
            payment_method="ESEWA",
            transaction_id="TXN123",
            status="PENDING"
        )
        self.client.login(username="S001", password="password")
        response = self.client.post(f"/fees/payment/{payment.id}/review/", {
            "action": "approve"
        })
        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_approve_payment(self):
        payment = Payment.objects.create(
            student=self.student1,
            semester=1,
            amount=5000.00,
            payment_method="ESEWA",
            transaction_id="TXN123",
            status="PENDING"
        )
        self.client.login(username="teacher", password="password")
        response = self.client.post(f"/fees/payment/{payment.id}/review/", {
            "action": "approve"
        })
        self.assertEqual(response.status_code, 403)

    def test_admin_approval_and_rejection_workflow(self):
        payment = Payment.objects.create(
            student=self.student1,
            semester=1,
            amount=5000.00,
            payment_method="ESEWA",
            transaction_id="TXN123",
            status="PENDING"
        )
        
        # 1. Admin logs in and approves
        self.client.login(username="admin", password="password")
        response = self.client.post(f"/fees/payment/{payment.id}/review/", {
            "action": "approve"
        })
        self.assertEqual(response.status_code, 302)
        
        payment.refresh_from_db()
        self.assertEqual(payment.status, "APPROVED")
        
        # Verify student fee view balance updates
        response = self.client.get(f"/fees/student/{self.student1.student_id}/")
        self.assertEqual(response.context["total_paid"], Decimal("5000.00"))
        self.assertEqual(response.context["remaining"], Decimal("5000.00"))
        
        # 2. Reset payment to pending and test rejection validation
        payment.status = "PENDING"
        payment.save()
        
        response = self.client.post(f"/fees/payment/{payment.id}/review/", {
            "action": "reject"
        })
        payment.refresh_from_db()
        self.assertEqual(payment.status, "PENDING")
        
        # Reject with valid reason
        response = self.client.post(f"/fees/payment/{payment.id}/review/", {
            "action": "reject",
            "rejection_reason": "Invalid reference number"
        })
        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "REJECTED")
        self.assertEqual(payment.rejection_reason, "Invalid reference number")
        
        # Verify rejected payment does not reduce balance
        response = self.client.get(f"/fees/student/{self.student1.student_id}/")
        self.assertEqual(response.context["total_paid"], Decimal("0.00"))

    def test_payment_methods_are_bank_esewa_khalti(self):
        labels = [label for _, label in Payment.PAYMENT_METHOD_CHOICES]
        self.assertEqual(labels, ["Bank", "eSewa", "Khalti"])
        self.client.login(username="S001", password="password")
        response = self.client.get(f"/fees/student/{self.student1.student_id}/payment/")
        self.assertContains(response, "Bank")
        self.assertContains(response, "eSewa")
        self.assertContains(response, "Khalti")
        self.assertNotContains(response, "Nabil Bank")
        self.assertNotContains(response, "Global IME")
        self.assertNotContains(response, "NIC ASIA")

    def test_archiving_fees_is_post_only(self):
        url = f"/fees/structures/{self.fee_structure.pk}/toggle/"
        self.client.force_login(self.admin_user)

        self.assertEqual(self.client.get(url).status_code, 405)
        self.fee_structure.refresh_from_db()
        self.assertTrue(self.fee_structure.is_active)

        self.assertContains(
            self.client.get("/fees/dashboard/"), f'<form method="post" action="{url}"'
        )
        self.assertEqual(self.client.post(url).status_code, 302)
        self.fee_structure.refresh_from_db()
        self.assertFalse(self.fee_structure.is_active)


PDF = b"%PDF-1.4 receipt"
PNG = b"\x89PNG\r\n\x1a\n receipt"


class PaymentReceiptTest(TestCase):

    def setUp(self):
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        override = override_settings(MEDIA_ROOT=media.name)
        override.enable()
        self.addCleanup(override.disable)

        self.owner, self.other = [
            Student.objects.create(
                student_id=f"C1-08{number}",
                first_name="Student",
                last_name=str(number),
                email=f"s8{number}@campus.test",
                phone="9812345678",
                department="Computer",
                semester=1,
            )
            for number in (1, 2)
        ]
        FeeStructure.objects.create(department="Computer", semester=1, semester_fee=10000)
        self.staff = User.objects.create_user(username="office", is_staff=True)

    def pay(self, name, content):
        self.client.force_login(self.owner.user)
        return self.client.post(f"/fees/student/{self.owner.student_id}/payment/", {
            "amount": 500,
            "payment_method": "BANK",
            "transaction_id": "TXN1",
            "payment_proof": SimpleUploadedFile(name, content),
        })

    def test_only_staff_and_owner_can_open_receipt(self):
        self.assertEqual(self.pay("receipt.pdf", PDF).status_code, 302)
        payment = Payment.objects.get()
        url = f"/fees/payment/{payment.pk}/receipt/"

        self.client.logout()
        self.assertRedirects(
            self.client.get(url), f"/login/?next={url}", fetch_redirect_response=False
        )

        teacher = User.objects.create_user(username="T880")
        from teachers.models import Teacher
        Teacher.objects.create(
            teacher_id="T880", user=teacher, first_name="A", last_name="B",
            email="t880@campus.test", phone="9812345678", department="Computer",
        )
        for user in (self.other.user, teacher):
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, 403)

        for user in (self.owner.user, self.staff):
            self.client.force_login(user)
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "application/pdf")
            self.assertEqual(response["X-Content-Type-Options"], "nosniff")
            self.assertEqual(b"".join(response.streaming_content), PDF)

        # The old public address no longer works, even for staff.
        self.assertEqual(self.client.get(f"/media/{payment.payment_proof.name}").status_code, 404)

    def test_pages_link_to_protected_receipt(self):
        self.pay("receipt.png", PNG)
        payment = Payment.objects.get()
        url = f"/fees/payment/{payment.pk}/receipt/"
        self.assertContains(self.client.get(f"/fees/student/{self.owner.student_id}/"), url)

        self.client.force_login(User.objects.create_superuser(username="boss"))
        for page in (
            f"/fees/payment/{payment.pk}/review/",
            f"/admin/fees/payment/{payment.pk}/change/",
        ):
            response = self.client.get(page)
            self.assertContains(response, url)
            self.assertNotContains(response, "payment_proofs/")

    def test_only_pdf_or_image_can_be_uploaded(self):
        for name, content in (
            ("page.html", b"<script>alert(1)</script>"),
            ("drawing.svg", b"<svg onload='alert(1)'></svg>"),
            ("notes.docx", b"PK\x03\x04"),
            ("fake.pdf", b"<script>alert(1)</script>"),
            ("fake.png", PDF),
        ):
            with self.subTest(name=name):
                response = self.pay(name, content)
                self.assertContains(response, "Upload a PDF or an image")
        self.assertFalse(Payment.objects.exists())

        for name, content in (("a.PDF", PDF), ("b.png", PNG), ("c.jpg", b"\xff\xd8\xff\xe0 x")):
            with self.subTest(name=name):
                self.assertEqual(self.pay(name, content).status_code, 302)

    def test_older_unsafe_or_missing_files_are_not_served(self):
        payment = Payment.objects.create(
            student=self.owner, semester=1, amount=500, payment_method="BANK",
            payment_proof=SimpleUploadedFile("old.html", b"<script>alert(1)</script>"),
        )
        self.client.force_login(self.staff)
        url = f"/fees/payment/{payment.pk}/receipt/"
        self.assertEqual(self.client.get(url).status_code, 404)
        Payment.objects.filter(pk=payment.pk).update(payment_proof="payment_proofs/gone.pdf")
        self.assertEqual(self.client.get(url).status_code, 404)
