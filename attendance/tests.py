from django.test import TestCase
from django.contrib.auth.models import User
from students.models import Student
from teachers.models import Teacher, Subject, TeacherAssignment
from attendance.views import take_attendance

class AttendanceViewsTestCase(TestCase):

    def setUp(self):
        # Create users
        self.admin = User.objects.create_superuser(username="admin", password="password")
        self.teacher_user = User.objects.create_user(username="teacher1", password="password")
        
        # Create teacher
        self.teacher = Teacher.objects.create(
            teacher_id="T001",
            user=self.teacher_user,
            first_name="Jane",
            last_name="Doe",
            email="jane@doe.com",
            phone="9812345679",
            department="Computer",
            role="TEACHER"
        )
        
        # Create subjects
        self.subject_cs = Subject.objects.create(
            department="Computer",
            semester=3,
            subject_code="CS301",
            subject_name="Data Structures",
            credit_hours=3
        )
        
        # Assign subject to teacher
        self.assignment = TeacherAssignment.objects.create(
            teacher=self.teacher,
            subject=self.subject_cs,
            academic_year="2026"
        )

    def test_dropdown_filtering_for_teacher(self):
        self.client.login(username="teacher1", password="password")
        response = self.client.get("/attendance/")
        self.assertEqual(response.status_code, 200)
        
        # Teacher is only assigned to Computer, Semester 3.
        # So departments should only show Computer and semesters should only show Semester 3.
        self.assertEqual(list(response.context["departments"]), [("Computer", "Computer")])
        self.assertEqual(list(response.context["semesters"]), [3])

    def test_dropdown_filtering_for_admin(self):
        self.client.login(username="admin", password="password")
        response = self.client.get("/attendance/")
        self.assertEqual(response.status_code, 200)
        
        # Admin sees all semesters/departments where subjects exist.
        # Since CS301 is the only subject, departments should show Computer and semesters should show 3.
        self.assertEqual(list(response.context["departments"]), [("Computer", "Computer")])
        self.assertEqual(list(response.context["semesters"]), [3])
