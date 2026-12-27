from django.test import TestCase
from django.contrib.auth.models import User, Group
from django.core.exceptions import PermissionDenied
from django.test import Client

from teachers.models import Teacher, Subject, TeacherAssignment
from results.models import Result, ResultConfig
from students.models import Student
from decimal import Decimal

class TeacherManagementTestCase(TestCase):

    def setUp(self):
        # Create administrative user
        self.admin_user = User.objects.create_superuser(
            username="admin_user",
            password="password"
        )
        self.client = Client()

        # Seed subjects
        self.subject1 = Subject.objects.create(
            subject_code="MTH101",
            subject_name="Engineering Mathematics I",
            credit_hours=3,
            semester=1,
            department="Civil",
            program="Bachelor of Civil Engineering"
        )
        self.subject2 = Subject.objects.create(
            subject_code="DRW101",
            subject_name="Engineering Drawing I",
            credit_hours=3,
            semester=1,
            department="Civil",
            program="Bachelor of Civil Engineering"
        )

    def test_admin_create_teacher_workflow(self):
        self.client.login(username="admin_user", password="password")

        # POST request to create teacher
        response = self.client.post("/teachers/add/", {
            "teacher_id": "T801",
            "first_name": "Ramesh",
            "last_name": "Sharma",
            "email": "ramesh@smartcampus.com",
            "phone": "9812345671",
            "qualification": "M.E. Structural",
            "department": "Civil",
            "role": "TEACHER",
            "status": "ACTIVE",
            "academic_year": "2082/83",
            "semesters": ["1"],
            "courses": [self.subject1.id, self.subject2.id],
            "password": ""  # A random one is generated and shown once
        }, follow=True)

        self.assertRedirects(response, "/teachers/")

        # 1. Verify Teacher profile is created
        teacher = Teacher.objects.get(teacher_id="T801")
        self.assertEqual(teacher.first_name, "Ramesh")
        self.assertEqual(teacher.last_name, "Sharma")
        self.assertEqual(teacher.email, "ramesh@smartcampus.com")
        self.assertEqual(teacher.department, "Civil")
        self.assertEqual(teacher.role, "TEACHER")

        # 2. Verify User account is created and linked
        user = teacher.user
        self.assertIsNotNone(user)
        self.assertEqual(user.username, "T801")
        
        # Verify the random password is shown once and works
        shown = [str(m) for m in response.context["messages"] if "Login:" in str(m)]
        self.assertEqual(len(shown), 1)
        password = shown[0].split(" / ")[1].split(" ")[0]
        self.assertFalse(user.check_password("Teacher@123"))
        self.assertNotContains(self.client.get("/teachers/"), password)
        self.assertTrue(self.client.login(username="T801", password=password))

        # 3. Verify academic course assignments
        assignments = TeacherAssignment.objects.filter(teacher=teacher)
        self.assertEqual(assignments.count(), 2)
        assigned_subjects = [a.subject for a in assignments]
        self.assertIn(self.subject1, assigned_subjects)
        self.assertIn(self.subject2, assigned_subjects)

    def test_teacher_profile_shows_formatted_date_of_birth(self):
        from datetime import date

        self.client.login(username="admin_user", password="password")
        self.client.post("/teachers/add/", {
            "teacher_id": "T803",
            "first_name": "Bina",
            "last_name": "Karki",
            "email": "bina@smartcampus.com",
            "phone": "9812345675",
            "date_of_birth": "1990-05-20",
            "qualification": "M.Sc.",
            "department": "Civil",
            "role": "TEACHER",
            "status": "ACTIVE",
        })
        teacher = Teacher.objects.get(teacher_id="T803")
        self.assertEqual(teacher.date_of_birth, date(1990, 5, 20))
        profile = self.client.get("/teachers/T803/")
        self.assertEqual(profile.status_code, 200)
        self.assertContains(profile, "May 20, 1990")
        self.assertContains(profile, "years old")
        self.assertContains(profile, "Date of Birth")

    def test_teacher_unassigned_course_results_access_block(self):
        # Create a teacher
        user = User.objects.create_user(username="T802", password="password")
        teacher = Teacher.objects.create(
            teacher_id="T802",
            user=user,
            first_name="Anita",
            last_name="Thapa",
            email="anita@smartcampus.com",
            phone="9812345672",
            department="Civil",
            role="TEACHER"
        )

        # Assign subject1 to T802, but subject2 remains unassigned
        TeacherAssignment.objects.create(
            teacher=teacher,
            subject=self.subject1,
            academic_year="2082/83"
        )

        self.client.login(username="T802", password="password")

        # Can access subject 1 entry page
        resp_assigned = self.client.get(f"/results/subject/{self.subject1.id}/")
        self.assertEqual(resp_assigned.status_code, 200)

        # Accessing unassigned subject 2 entry page -> Should return 403 Forbidden
        resp_unassigned = self.client.get(f"/results/subject/{self.subject2.id}/")
        self.assertEqual(resp_unassigned.status_code, 403)

    def test_hod_teaches_and_manages_department_faculty(self):
        hod_user = User.objects.create_user(username="T-H-001", password="HOD@123")
        hod = Teacher.objects.create(
            teacher_id="T-H-001",
            user=hod_user,
            first_name="Suresh",
            last_name="Karki",
            email="hod.civil@smartcampus.com",
            phone="9812345673",
            department="Civil",
            role="HOD",
        )
        TeacherAssignment.objects.create(
            teacher=hod,
            subject=self.subject1,
            academic_year="2026",
        )
        other_dept_user = User.objects.create_user(username="T-A-001", password="Teacher@123")
        other = Teacher.objects.create(
            teacher_id="T-A-001",
            user=other_dept_user,
            first_name="Mina",
            last_name="Rai",
            email="mina@smartcampus.com",
            phone="9812345674",
            department="Architecture",
            role="TEACHER",
        )

        self.client.login(username="T-H-001", password="HOD@123")
        dashboard = self.client.get("/teachers/dashboard/")
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "My Assigned Subjects")
        self.assertContains(dashboard, "MTH101")
        self.assertContains(dashboard, "Department Faculty Directory")
        self.assertContains(dashboard, "Add Teacher")
        self.assertContains(dashboard, "Faculty")

        response = self.client.get("/teachers/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Add Teacher")
        self.assertContains(response, "Suresh")
        self.assertNotContains(response, "Mina")

        created = self.client.post("/teachers/add/", {
            "teacher_id": "T-CIV-009",
            "first_name": "Bikash",
            "last_name": "Gurung",
            "email": "bikash@smartcampus.com",
            "phone": "9812345675",
            "qualification": "M.E.",
            "department": "Architecture",
            "role": "TEACHER",
            "status": "ACTIVE",
            "academic_year": "2026",
            "semesters": ["1"],
            "courses": [self.subject1.id],
            "password": "",
        })
        self.assertEqual(created.status_code, 302)
        new_teacher = Teacher.objects.get(teacher_id="T-CIV-009")
        self.assertEqual(new_teacher.department, "Civil")
        self.assertEqual(new_teacher.role, "TEACHER")

        blocked = self.client.get(f"/teachers/{other.teacher_id}/edit/")
        self.assertEqual(blocked.status_code, 403)

        allowed = self.client.get(f"/teachers/{hod.teacher_id}/edit/")
        self.assertEqual(allowed.status_code, 200)

        lecturer_user = User.objects.create_user(username="T-CIV-010", password="Teacher@123")
        Teacher.objects.create(
            teacher_id="T-CIV-010",
            user=lecturer_user,
            first_name="Rina",
            last_name="Maharjan",
            email="rina@smartcampus.com",
            phone="9812345676",
            department="Civil",
            role="TEACHER",
        )
        self.client.login(username="T-CIV-010", password="Teacher@123")
        denied = self.client.get("/teachers/add/")
        self.assertEqual(denied.status_code, 403)

    def test_only_staff_and_teachers_can_open_teacher_profiles(self):
        users = {}
        for number in (1, 2):
            users[number] = User.objects.create_user(username=f"T85{number}")
            Teacher.objects.create(
                teacher_id=f"T85{number}",
                user=users[number],
                first_name="Hari",
                last_name="Rai",
                email=f"t85{number}@smartcampus.com",
                phone="9812345672",
                department="Civil",
            )
        student = Student.objects.create(
            student_id="C1-070",
            first_name="Ada",
            last_name="Lovelace",
            email="ada70@campus.test",
            phone="9812345678",
            department="Computer",
        )

        self.assertEqual(self.client.get("/teachers/T851/").status_code, 302)
        self.client.force_login(student.user)
        self.assertEqual(self.client.get("/teachers/T851/").status_code, 403)
        # The answer must not reveal which teacher IDs exist.
        self.assertEqual(self.client.get("/teachers/NOBODY/").status_code, 403)

        for user in (users[1], users[2], self.admin_user):
            self.client.force_login(user)
            self.assertEqual(self.client.get("/teachers/T851/").status_code, 200)
