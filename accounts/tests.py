from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from attendance.models import Attendance
from config.db import database_config
from fees.models import Payment
from results.models import Result
from students.models import Student
from teachers.models import Subject, Teacher


class LoginCredentialsCommandTest(TestCase):

    def test_sync_sets_role_and_student_passwords(self):
        student = Student.objects.create(
            student_id="C1-002",
            first_name="Grace",
            last_name="Hopper",
            email="grace@campus.test",
            phone="9812345679",
            department="Computer",
            semester=1,
        )
        teacher_user = User.objects.create_user(username="T900", password="old")
        Teacher.objects.create(
            teacher_id="T900",
            user=teacher_user,
            first_name="Jane",
            last_name="Doe",
            email="jane@campus.test",
            phone="9812345680",
            department="Computer",
            role="TEACHER",
        )

        call_command("sync_login_credentials")

        student.refresh_from_db()
        self.assertTrue(
            self.client.login(
                username=student.roll_number,
                password=Student.DEFAULT_PASSWORD,
            )
        )
        self.client.logout()
        self.assertTrue(self.client.login(username="T900", password="Teacher@123"))
        self.client.logout()
        self.assertTrue(self.client.login(username="Supervisor", password="Supervisor@123"))
        self.client.logout()
        self.assertTrue(self.client.login(username="Admin", password="Admin@123"))


class DemoRoleLoginTest(TestCase):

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
        call_command("sync_login_credentials")
        self.student.refresh_from_db()

    def test_demo_urls_prefill_role_credentials(self):
        student_page = self.client.get("/login/as/student/")
        self.assertEqual(student_page.status_code, 200)
        self.assertContains(student_page, f'value="{self.student.roll_number}"')
        self.assertContains(student_page, "Signing in as Student")

        teacher_page = self.client.get("/login/as/teacher/")
        self.assertContains(teacher_page, 'value="T901"')

        hod_page = self.client.get("/login/as/hod/")
        self.assertContains(hod_page, 'value="T902"')

        super_page = self.client.get("/login/as/superuser/")
        self.assertContains(super_page, 'value="Admin"')

        supervisor_page = self.client.get("/login/as/supervisor/")
        self.assertContains(supervisor_page, 'value="Supervisor"')

    def test_prefilled_credentials_log_in_superuser(self):
        response = self.client.post(
            "/login/",
            {"username": "Admin", "password": "Admin@123"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            User.objects.get(username="Admin").pk,
        )

    def test_unknown_demo_role_is_404(self):
        response = self.client.get("/login/as/dean/")
        self.assertEqual(response.status_code, 404)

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
        self.client.login(username="T901", password="Teacher@123")
        response = self.client.get("/")
        self.assertRedirects(response, "/teachers/dashboard/")
        dashboard = self.client.get("/teachers/dashboard/")
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "Jane")
        self.assertContains(dashboard, "Take Attendance")
        self.assertNotContains(dashboard, "Profile Association Required")

    def test_hod_home_goes_to_teacher_dashboard(self):
        self.client.login(username="T902", password="HOD@123")
        response = self.client.get("/")
        self.assertRedirects(response, "/teachers/dashboard/")
        dashboard = self.client.get("/teachers/dashboard/")
        self.assertContains(dashboard, "Head of Department")
        self.assertContains(dashboard, "My Assigned Subjects")
        self.assertContains(dashboard, "Faculty")

    def test_admin_home_shows_admin_dashboard(self):
        self.client.login(username="Admin", password="Admin@123")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Administrative Controls")
        self.assertContains(response, "Manage Results")
        self.assertContains(response, "Manage Fees")
        self.assertNotContains(response, "Profile Association Required")

    def test_student_home_shows_student_dashboard(self):
        self.client.login(
            username=self.student.roll_number,
            password=Student.DEFAULT_PASSWORD,
        )
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Current Semester")
        self.assertContains(response, "/fees/student/")
        self.assertContains(response, "/results/student/")
        self.assertContains(response, "/attendance/student/")
        self.assertNotContains(response, "Advanced Web Engineering")
        self.assertNotContains(response, "Profile Association Required")

    def test_supervisor_is_limited_to_result_phase(self):
        self.client.login(username="Supervisor", password="Supervisor@123")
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


class RailwaySecretKeyTest(SimpleTestCase):

    def test_explicit_secret_key_wins(self):
        from config.secrets import resolve_secret_key
        env = {"SECRET_KEY": "from-dashboard"}.get
        self.assertEqual(resolve_secret_key(env), "from-dashboard")

    def test_railway_project_id_derives_stable_key(self):
        from config.secrets import resolve_secret_key
        env = {"RAILWAY_PROJECT_ID": "proj-123"}.get
        first = resolve_secret_key(env)
        second = resolve_secret_key(env)
        self.assertTrue(first.startswith("railway-"))
        self.assertEqual(first, second)
        self.assertNotEqual(first, resolve_secret_key({"RAILWAY_PROJECT_ID": "other"}.get))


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


class LoginPdfSiteUrlTest(SimpleTestCase):

    def test_default_one_click_url_is_live_railway(self):
        from export_login_details import LIVE_SITE_URL, resolve_site_url
        self.assertEqual(
            resolve_site_url(lambda name, default=None: None),
            LIVE_SITE_URL,
        )
        self.assertTrue(LIVE_SITE_URL.startswith("https://"))
        self.assertIn("up.railway.app", LIVE_SITE_URL)

    def test_site_url_env_overrides_live_default(self):
        from export_login_details import resolve_site_url
        env = {"SITE_URL": "http://127.0.0.1:8000/"}.get
        self.assertEqual(resolve_site_url(env), "http://127.0.0.1:8000")
