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
            self.client.login(username=roll, password=self.student.initial_password)
        )
        self.assertFalse(
            self.client.login(username="C1-001", password=self.student.initial_password)
        )

    def test_own_profile_resolves_by_user_not_student_id_username(self):
        self.client.login(
            username=self.student.roll_number,
            password=self.student.initial_password,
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
            password=self.student.initial_password,
        )
        response = self.client.get("/")
        self.assertNotContains(response, "Campus AI")
        self.assertNotContains(response, "campus-ai")


class StudentPasswordTest(TestCase):

    DATA = {
        "student_id": "C1-050",
        "first_name": "Mary",
        "last_name": "Jackson",
        "email": "mary@campus.test",
        "phone": "9812345670",
        "admission_date": timezone.localdate().isoformat(),
        "department": "Computer",
        "semester": 1,
        "status": "ACTIVE",
    }

    def setUp(self):
        self.client.force_login(User.objects.create_superuser(username="boss"))

    def check_shown_once(self, url, data):
        response = self.client.post(url, data, follow=True)
        student = Student.objects.get(student_id="C1-050")
        shown = [str(m) for m in response.context["messages"] if "Login:" in str(m)]
        self.assertEqual(len(shown), 1)
        password = shown[0].split(" / ")[1].split(" ")[0]
        self.assertNotEqual(password, "Student@123")
        self.assertTrue(student.user.check_password(password))
        self.assertIsNone(student.initial_password)
        self.assertNotContains(self.client.get("/students/"), password)

    def test_new_student_password_is_random_and_shown_once(self):
        self.check_shown_once("/students/add/", self.DATA)

    def test_student_added_in_django_admin_gets_password_shown_once(self):
        self.check_shown_once("/admin/students/student/add/", self.DATA)

    def test_each_student_gets_a_different_password(self):
        passwords = set()
        for number in (1, 2):
            student = Student.objects.create(
                student_id=f"C1-06{number}",
                first_name="A",
                last_name="B",
                email=f"s{number}@campus.test",
                phone="9812345670",
                department="Computer",
            )
            passwords.add(student.initial_password)
        self.assertEqual(len(passwords), 2)
