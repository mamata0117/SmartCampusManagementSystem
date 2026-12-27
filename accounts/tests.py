import csv
import json
import os
import subprocess
import sys
import tempfile
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase

from attendance.models import Attendance
from accounts.passwords import RETIRED_DEFAULT_PASSWORDS, generate_password
from config.db import database_config
from config.secrets import resolve_secret_key
from fees.models import Payment
from results.models import Result
from students.models import Student
from teachers.models import Subject, Teacher


def printed_logins(output):
    """Map username to the password printed by sync_login_credentials."""
    logins = {}
    for line in output.splitlines():
        if " -> " in line and " / " in line:
            username, password = line.split(" -> ")[1].split(" / ")
            logins[username] = password
    return logins


class LoginCredentialsCommandTest(TestCase):

    def setUp(self):
        self.student = Student.objects.create(
            student_id="C1-002",
            first_name="Grace",
            last_name="Hopper",
            email="grace@campus.test",
            phone="9812345679",
            department="Computer",
            semester=1,
        )
        self.student.user.set_password("Student@123")
        self.student.user.save()
        self.teacher_user = User.objects.create_user(username="T900", password="Teacher@123")
        Teacher.objects.create(
            teacher_id="T900",
            user=self.teacher_user,
            first_name="Jane",
            last_name="Doe",
            email="jane@campus.test",
            phone="9812345680",
            department="Computer",
            role="TEACHER",
        )

    def sync(self):
        out = StringIO()
        call_command("sync_login_credentials", stdout=out)
        return out.getvalue()

    def test_sync_replaces_defaults_with_random_passwords_shown_once(self):
        output = self.sync()
        logins = printed_logins(output)
        self.assertEqual(
            set(logins), {self.student.roll_number, "T900", "Supervisor", "Admin"}
        )
        self.assertEqual(len(set(logins.values())), 4)
        for default in RETIRED_DEFAULT_PASSWORDS:
            self.assertNotIn(default, output)
        for username, password in logins.items():
            self.assertTrue(self.client.login(username=username, password=password))
        self.assertFalse(self.client.login(username="T900", password="Teacher@123"))

        # A second run changes nothing and shows no password again.
        self.assertEqual(printed_logins(self.sync()), {})
        self.assertTrue(self.client.login(username="T900", password=logins["T900"]))

    def test_sync_keeps_private_passwords(self):
        self.teacher_user.set_password("my own secret")
        self.teacher_user.save()
        self.assertNotIn("T900", printed_logins(self.sync()))
        self.assertTrue(self.client.login(username="T900", password="my own secret"))

    def test_sync_does_not_add_admin_or_reactivate_accounts(self):
        User.objects.create_superuser(username="owner", password="my own secret")
        self.sync()
        self.assertFalse(User.objects.filter(username="Admin").exists())

        admin = User.objects.create_superuser(username="Admin", password="x", is_active=False)
        self.sync()
        admin.refresh_from_db()
        self.assertFalse(admin.is_active)


class ResetDefaultPasswordsTest(TestCase):

    def setUp(self):
        self.default_user = User.objects.create_user(username="T1", password="HOD@123")
        self.private_user = User.objects.create_user(username="T2", password="my own secret")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "passwords.csv"

    def reset(self, **options):
        call_command("reset_default_passwords", stdout=StringIO(), **options)
        self.default_user.refresh_from_db()
        self.private_user.refresh_from_db()

    def test_resets_only_default_passwords_and_saves_list(self):
        self.reset(output=str(self.path))
        with open(self.path, newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual([row["username"] for row in rows], ["T1"])
        self.assertTrue(self.default_user.check_password(rows[0]["password"]))
        self.assertFalse(self.default_user.check_password("HOD@123"))
        self.assertTrue(self.private_user.check_password("my own secret"))

    def test_dry_run_changes_nothing(self):
        self.reset(dry_run=True)
        self.assertTrue(self.default_user.check_password("HOD@123"))

    def test_refuses_project_folder_and_existing_file(self):
        with self.assertRaises(CommandError):
            self.reset(output=str(settings.BASE_DIR / "passwords.csv"))
        self.path.write_text("keep me")
        with self.assertRaises(CommandError):
            self.reset(output=str(self.path))
        self.assertEqual(self.path.read_text(), "keep me")
        self.assertTrue(self.default_user.check_password("HOD@123"))


class GeneratedPasswordTest(SimpleTestCase):

    def test_passwords_are_long_and_random(self):
        passwords = {generate_password() for _ in range(200)}
        self.assertEqual(len(passwords), 200)
        self.assertTrue(all(len(password) >= 14 for password in passwords))


class RoleLoginTest(TestCase):

    def setUp(self):
        self.student = Student.objects.create(
            student_id="C1-004",
            first_name="Grace",
            last_name="Hopper",
            email="grace2@campus.test",
            phone="9812345681",
            department="Computer",
            semester=2,
        )
        teacher_user = User.objects.create_user(username="T901", password="old")
        Teacher.objects.create(
            teacher_id="T901",
            user=teacher_user,
            first_name="Jane",
            last_name="Doe",
            email="jane2@campus.test",
            phone="9812345682",
            department="Computer",
            role="TEACHER",
        )
        hod_user = User.objects.create_user(username="T902", password="old")
        Teacher.objects.create(
            teacher_id="T902",
            user=hod_user,
            first_name="Anita",
            last_name="Thapa",
            email="hod@campus.test",
            phone="9812345683",
            department="Computer",
            role="HOD",
        )
        call_command("sync_login_credentials", stdout=StringIO())
        self.student.refresh_from_db()

    def login_as(self, username):
        self.client.force_login(User.objects.get(username=username))

    def test_demo_login_urls_are_gone(self):
        for role in ("student", "teacher", "hod", "supervisor", "superuser"):
            self.assertEqual(self.client.get(f"/login/as/{role}/").status_code, 404)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_page_never_prefills_credentials(self):
        response = self.client.get("/login/?username=Admin&password=secret")
        self.assertNotContains(response, 'value="Admin"')
        self.assertNotContains(response, 'value="secret"')
        self.assertNotContains(response, ".submit()")

    def test_login_page_hides_role_passwords(self):
        response = self.client.get("/login/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Student@123")
        self.assertNotContains(response, "Teacher@123")
        self.assertNotContains(response, "Supervisor@123")
        self.assertNotContains(response, "Admin@123")
        self.assertNotContains(response, "Don't have an account?")
        self.assertNotContains(response, "Register")
        self.assertNotContains(response, "btn-outline-primary")
        self.assertContains(response, "Login")
        self.assertEqual(self.client.get("/register/").status_code, 404)

    def test_teacher_home_goes_to_teacher_dashboard(self):
        self.login_as("T901")
        response = self.client.get("/")
        self.assertRedirects(response, "/teachers/dashboard/")
        dashboard = self.client.get("/teachers/dashboard/")
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "Jane")
        self.assertContains(dashboard, "Take Attendance")
        self.assertNotContains(dashboard, "Profile Association Required")

    def test_hod_home_goes_to_teacher_dashboard(self):
        self.login_as("T902")
        response = self.client.get("/")
        self.assertRedirects(response, "/teachers/dashboard/")
        dashboard = self.client.get("/teachers/dashboard/")
        self.assertContains(dashboard, "Head of Department")
        self.assertContains(dashboard, "My Assigned Subjects")
        self.assertContains(dashboard, "Faculty")

    def test_admin_home_shows_admin_dashboard(self):
        self.login_as("Admin")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Administrative Controls")
        self.assertContains(response, "Manage Results")
        self.assertContains(response, "Manage Fees")
        self.assertNotContains(response, "Profile Association Required")

    def test_student_home_shows_student_dashboard(self):
        self.login_as(self.student.roll_number)
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Current Semester")
        self.assertContains(response, "/fees/student/")
        self.assertContains(response, "/results/student/")
        self.assertContains(response, "/attendance/student/")
        self.assertNotContains(response, "Advanced Web Engineering")
        self.assertNotContains(response, "Profile Association Required")

    def test_supervisor_is_limited_to_result_phase(self):
        self.login_as("Supervisor")
        supervisor = User.objects.get(username="Supervisor")
        self.assertFalse(supervisor.is_staff)
        self.assertFalse(supervisor.is_superuser)

        home = self.client.get("/")
        self.assertRedirects(home, "/results/manage/")

        results = self.client.get("/results/manage/")
        self.assertEqual(results.status_code, 200)
        self.assertContains(results, "Supervisor")
        self.assertNotContains(results, ">Students<")
        self.assertNotContains(results, "Manage Fees")
        self.assertNotContains(results, "Django Admin")
        self.assertNotContains(results, "Force Entry")
        self.assertNotContains(results, "Administrative Controls")

        self.assertEqual(self.client.get("/students/").status_code, 403)
        self.assertEqual(self.client.get("/teachers/").status_code, 403)
        self.assertEqual(self.client.get("/fees/dashboard/").status_code, 403)

        from teachers.models import Subject
        subject = Subject.objects.create(
            subject_code="CSC-SUP",
            subject_name="Supervisor Guard",
            department="Computer",
            semester=2,
            credit_hours=3,
        )
        self.assertEqual(
            self.client.get(f"/results/subject/{subject.id}/").status_code,
            403,
        )


class SeedDemoDataTest(TestCase):

    def test_seed_creates_attendance_payments_and_results(self):
        Teacher.objects.create(
            teacher_id="T-C-010",
            first_name="Demo",
            last_name="Lecturer",
            email="demo.teacher@campus.test",
            phone="9812345699",
            department="Computer",
            role="TEACHER",
        )
        student = Student.objects.create(
            student_id="C1-090",
            first_name="Demo",
            last_name="Student",
            email="demo.student@campus.test",
            phone="9812345698",
            department="Computer",
            semester=4,
        )

        call_command("seed_demo_data")

        self.assertTrue(Subject.objects.filter(department="Computer", semester=4).exists())
        self.assertTrue(Attendance.objects.filter(student=student).exists())
        self.assertTrue(Payment.objects.filter(student=student, status="APPROVED").exists())
        self.assertTrue(Result.objects.filter(student=student, workflow_status="PUBLISHED").exists())
        self.assertGreaterEqual(
            Attendance.objects.filter(student=student).count(),
            8,
        )


class RailwayDatabaseConfigTest(SimpleTestCase):

    def test_database_url_overrides_split_vars(self):
        env = {
            "DATABASE_URL": "postgres://campus:secret@postgres.railway.internal:5432/railway",
            "DB_NAME": "ignored",
        }.get
        config = database_config(env)
        self.assertEqual(config["NAME"], "railway")
        self.assertEqual(config["USER"], "campus")
        self.assertEqual(config["PASSWORD"], "secret")
        self.assertEqual(config["HOST"], "postgres.railway.internal")
        self.assertEqual(config["PORT"], "5432")
        self.assertEqual(config["OPTIONS"]["sslmode"], "require")

    def test_public_proxy_url_requires_ssl(self):
        env = {
            "DATABASE_URL": "postgres://campus:secret@acela.proxy.rlwy.net:25263/railway",
        }.get
        config = database_config(env)
        self.assertEqual(config["HOST"], "acela.proxy.rlwy.net")
        self.assertEqual(config["PORT"], "25263")
        self.assertEqual(config["OPTIONS"]["sslmode"], "require")

    def test_split_vars_used_without_database_url(self):
        env = {
            "DB_NAME": "smartcampus",
            "DB_USER": "gaz",
            "DB_PASSWORD": "local",
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
        }.get
        config = database_config(env)
        self.assertEqual(config["NAME"], "smartcampus")
        self.assertEqual(config["HOST"], "localhost")
        self.assertNotIn("OPTIONS", config)


class SecretKeyTest(SimpleTestCase):

    def test_private_key_is_used(self):
        key = "k" * 50
        self.assertEqual(resolve_secret_key({"SECRET_KEY": key}.get), key)

    def test_missing_or_public_keys_are_refused(self):
        for env in (
            {},
            {"SECRET_KEY": ""},
            {"SECRET_KEY": "change-me"},
            {"SECRET_KEY": "django-insecure-" + "k" * 50},
            {"RAILWAY_PROJECT_ID": "proj-123"},
        ):
            with self.subTest(env=env), self.assertRaises(ImproperlyConfigured):
                resolve_secret_key(env.get)


class SettingsFromEnvTest(SimpleTestCase):
    """Load the real settings in a new process, ignoring the local .env file."""

    SCRIPT = (
        "import dotenv, json; dotenv.load_dotenv = lambda *a, **k: False\n"
        "from config import settings as s\n"
        "print(json.dumps([s.DEBUG, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE]))"
    )

    def load(self, **values):
        env = {
            key: value for key, value in os.environ.items()
            if key not in ("DEBUG", "SECRET_KEY") and not key.startswith("RAILWAY_")
        }
        return subprocess.run(
            [sys.executable, "-c", self.SCRIPT],
            cwd=settings.BASE_DIR, env={**env, **values},
            capture_output=True, text=True, timeout=60,
        )

    def test_debug_is_off_and_cookies_secure_by_default(self):
        result = self.load(SECRET_KEY="k" * 50)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [False, True, True])

    def test_debug_can_be_turned_on_for_local_http(self):
        result = self.load(SECRET_KEY="k" * 50, DEBUG="True")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [True, False, False])

    def test_site_does_not_start_without_secret_key(self):
        result = self.load()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SECRET_KEY is not set", result.stderr)


class StaticAssetsTest(SimpleTestCase):

    def test_static_url_is_root_relative(self):
        from django.conf import settings
        self.assertEqual(settings.STATIC_URL, "/static/")

    def test_login_page_links_custom_stylesheet(self):
        response = self.client.get("/login/")
        self.assertContains(response, 'href="/static/css/style.css"')
        self.assertContains(response, "/static/img/smartcampus_logo.png")


class DjangoAdminUiTest(TestCase):

    def test_admin_login_uses_campus_branding(self):
        response = self.client.get("/admin/login/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Smart Campus")
        self.assertContains(response, "/static/css/admin.css")
        self.assertContains(response, "SuperUser records only")

    def test_teacher_changelist_omits_salary_column(self):
        from results.admin import ResultAdmin
        from teachers.admin import TeacherAdmin

        self.assertNotIn("salary", TeacherAdmin.list_display)
        self.assertFalse(getattr(ResultAdmin, "list_editable", ()))

        User.objects.create_superuser(username="admin_user", password="password")
        Teacher.objects.create(
            teacher_id="T-ADM-01",
            first_name="Ada",
            last_name="Lovelace",
            email="ada-admin@campus.test",
            phone="9812345699",
            department="Computer",
            role="TEACHER",
        )
        self.client.login(username="admin_user", password="password")
        response = self.client.get("/admin/teachers/teacher/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "field-salary")
        self.assertContains(response, "field-status")
