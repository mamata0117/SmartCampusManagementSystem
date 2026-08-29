from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from students.models import Student


class StudentLoginTestCase(TestCase):

    def setUp(self):
        self.client = Client()
        self.student = Student.objects.create(
            student_id="C1-001",
            first_name="Ada",
            last_name="Lovelace",
            email="ada@campus.test",
            phone="9812345678",
            department="Computer",
            semester=1,
            admission_date=timezone.localdate(),
        )

    def test_student_login_uses_roll_number_from_db(self):
        roll = self.student.roll_number
        self.assertEqual(roll, self.student.get_roll_number())
        self.assertEqual(self.student.user.username, roll)
        self.assertTrue(
            User.objects.filter(username=roll).exists()
        )
        self.assertTrue(
            self.client.login(username=roll, password=Student.DEFAULT_PASSWORD)
        )
        self.assertFalse(
            self.client.login(username="C1-001", password=Student.DEFAULT_PASSWORD)
        )

    def test_own_profile_resolves_by_user_not_student_id_username(self):
        self.client.login(
            username=self.student.roll_number,
            password=Student.DEFAULT_PASSWORD,
        )
        response = self.client.get("/students/profile/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ada")
        response = self.client.get(f"/students/{self.student.student_id}/")
        self.assertEqual(response.status_code, 200)

    def test_even_term_student_keeps_even_semester_and_roll(self):
        student = Student.objects.create(
            student_id="C1-003",
            first_name="Alan",
            last_name="Turing",
            email="alan@campus.test",
            phone="9812345680",
            department="Computer",
            semester=2,
            admission_date=timezone.localdate(),
        )
        self.assertEqual(student.semester, 2)
        self.assertEqual(student.roll_number, "81203")
        self.assertEqual(student.user.username, "81203")

    def test_campus_ai_feature_removed(self):
        with self.assertRaises(NoReverseMatch):
            reverse("students:campus_ai")
        self.client.login(
            username=self.student.roll_number,
            password=Student.DEFAULT_PASSWORD,
        )
        response = self.client.get("/")
        self.assertNotContains(response, "Campus AI")
        self.assertNotContains(response, "campus-ai")

