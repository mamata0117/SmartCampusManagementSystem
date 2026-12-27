from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User, Group, Permission
from django.contrib.contenttypes.models import ContentType
from decimal import Decimal

from students.models import Student
from teachers.models import Teacher, Subject, TeacherAssignment
from results.models import Result, ResultConfig
from results.views import get_student_gpa_data


class ResultWorkflowTestCase(TestCase):

    def setUp(self):
        # Create users
        self.admin_user = User.objects.create_superuser(
            username="admin1",
            password="password"
        )
        self.teacher_user1 = User.objects.create_user(
            username="teacher1",
            password="password"
        )
        self.teacher_user2 = User.objects.create_user(
            username="teacher2",
            password="password"
        )
        self.supervisor_user = User.objects.create_user(
            username="supervisor1",
            password="password"
        )
        self.student_user1 = User.objects.create_user(
            username="S001",
            password="password"
        )
        self.student_user2 = User.objects.create_user(
            username="S002",
            password="password"
        )

        # Create supervisors group and assign permission
        supervisors_group = Group.objects.create(name="Supervisors")
        self.supervisor_user.groups.add(supervisors_group)

        # Create teacher profiles
        self.teacher1 = Teacher.objects.create(
            teacher_id="T001",
            user=self.teacher_user1,
            first_name="Prof",
            last_name="A",
            email="prof.a@campus.com",
            phone="9812345678",
            department="Computer",
            role="TEACHER"
        )
        self.teacher2 = Teacher.objects.create(
            teacher_id="T002",
            user=self.teacher_user2,
            first_name="Prof",
            last_name="B",
            email="prof.b@campus.com",
            phone="9812345679",
            department="Computer",
            role="TEACHER"
        )

        # Create student profiles
        self.student1 = Student.objects.create(
            student_id="S001",
            first_name="Student",
            last_name="One",
            email="student1@campus.com",
            phone="9876543210",
            department="Computer",
            semester=1
        )
        self.student2 = Student.objects.create(
            student_id="S002",
            first_name="Student",
            last_name="Two",
            email="student2@campus.com",
            phone="9876543211",
            department="Computer",
            semester=1
        )

        # Create subjects
        self.subject1 = Subject.objects.create(
            department="Computer",
            semester=1,
            subject_code="CSC101",
            subject_name="Programming",
            credit_hours=3
        )
        self.subject2 = Subject.objects.create(
            department="Computer",
            semester=1,
            subject_code="CSC102",
            subject_name="Physics",
            credit_hours=4
        )

        # Assign subject 1 to teacher 1
        TeacherAssignment.objects.create(
            teacher=self.teacher1,
            subject=self.subject1,
            academic_year="2026"
        )

    def test_recalculate_tampering_protection(self):
        # Create a result with tampered final obtained_marks and GP
        res = Result(
            student=self.student1,
            subject=self.subject1,
            internal_marks=Decimal("40.00"),  # 80%
            external_marks=Decimal("40.00"),  # 80%
            max_internal=Decimal("50.00"),
            max_external=Decimal("50.00"),
            obtained_marks=Decimal("100.00"),  # Tampered score
            grade_point=Decimal("4.00"),       # Tampered GP
            grade="A"                          # Tampered Grade
        )
        res.save()

        # The system must recalculate and overwrite the tampered values
        # Final Score: 40 + 40 = 80.00
        # Grade: A
        # Grade Point: 3.75
        self.assertEqual(res.obtained_marks, Decimal("80.00"))
        self.assertEqual(res.grade, "A")
        self.assertEqual(res.grade_point, Decimal("3.75"))

    def test_workflow_state_transitions(self):
        # 1. Start as Draft
        res = Result.objects.create(
            student=self.student1,
            subject=self.subject1,
            internal_marks=Decimal("40.00"),
            external_marks=Decimal("40.00"),
            workflow_status="DRAFT"
        )
        self.assertEqual(res.workflow_status, "DRAFT")

        # 2. Submit to Supervisor
        res.workflow_status = "SUBMITTED"
        res.save()
        self.assertEqual(res.workflow_status, "SUBMITTED")

        # 3. Request correction (rejection path)
        res.workflow_status = "CORRECTION_REQUIRED"
        res.rejection_reason = "Correction requested"
        res.save()
        self.assertEqual(res.workflow_status, "CORRECTION_REQUIRED")

        # 4. Approve sheet
        res.workflow_status = "APPROVED"
        res.rejection_reason = None
        res.save()
        self.assertEqual(res.workflow_status, "APPROVED")

        # 5. Publish
        res.workflow_status = "PUBLISHED"
        res.save()
        self.assertEqual(res.workflow_status, "PUBLISHED")

    def test_publish_rights_restriction(self):
        self.client.login(username="teacher1", password="password")
        
        # Teacher trying to publish -> Should raise PermissionDenied (403)
        response = self.client.post(f"/results/subject/{self.subject1.id}/publish/")
        self.assertEqual(response.status_code, 403)

    def test_idor_pdf_download_protection(self):
        # Create a published result so PDF can be generated
        res = Result.objects.create(
            student=self.student1,
            subject=self.subject1,
            internal_marks=Decimal("40.00"),
            external_marks=Decimal("40.00"),
            workflow_status="PUBLISHED"
        )

        # 1. Login as Student 2
        self.client.login(username="S002", password="password")

        # Student 2 tries to download Student 1's PDF -> Should return 403 Forbidden
        response = self.client.get(f"/results/student/{self.student1.student_id}/pdf/")
        self.assertEqual(response.status_code, 403)

        # 2. Login as Student 1 (Self)
        self.client.login(username="S001", password="password")

        # Student 1 downloads own PDF -> Should return 200 OK with PDF attachment
        response_self = self.client.get(f"/results/student/{self.student1.student_id}/pdf/")
        self.assertEqual(response_self.status_code, 200)
        self.assertEqual(response_self['Content-Type'], 'application/pdf')

    def test_pdf_download_disabled_for_unpublished(self):
        # Create an unpublished (Draft) result
        res = Result.objects.create(
            student=self.student1,
            subject=self.subject1,
            internal_marks=Decimal("40.00"),
            external_marks=Decimal("40.00"),
            workflow_status="DRAFT"
        )

        self.client.login(username="S001", password="password")
        
        # Attempting download -> Should return 403 Forbidden since result is unpublished
        response = self.client.get(f"/results/student/{self.student1.student_id}/pdf/")
        self.assertEqual(response.status_code, 403)

    def test_teacher_course_mismatch_entry_permission(self):
        self.client.login(username="teacher2", password="password")
        
        # Teacher 2 (unassigned) trying to enter marks for subject 1 -> 403 Forbidden
        response = self.client.get(f"/results/subject/{self.subject1.id}/")
        self.assertEqual(response.status_code, 403)

    def test_assigned_teacher_can_edit_published_sheet(self):
        Result.objects.create(
            student=self.student1,
            subject=self.subject1,
            internal_marks=Decimal("40.00"),
            external_marks=Decimal("40.00"),
            workflow_status="PUBLISHED",
        )
        self.client.login(username="teacher1", password="password")
        response = self.client.get("/results/manage/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Record Marks")
        self.assertNotContains(response, "Locked")
        response = self.client.get(f"/results/subject/{self.subject1.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Save Draft")
        self.assertNotContains(response, "Grade Sheet Locked")

    def test_marks_must_be_half_steps(self):
        res = Result(
            student=self.student1,
            subject=self.subject1,
            internal_marks=Decimal("40.12"),
            external_marks=Decimal("40.00"),
        )
        with self.assertRaises(ValidationError):
            res.save()
        res.internal_marks = Decimal("40.50")
        res.external_marks = Decimal("39.50")
        res.save()
        self.assertEqual(res.internal_marks, Decimal("40.50"))
        self.assertEqual(res.external_marks, Decimal("39.50"))

    def test_approving_results_is_post_only(self):
        result = Result.objects.create(
            student=self.student1,
            subject=self.subject1,
            internal_marks=Decimal("40.00"),
            external_marks=Decimal("40.00"),
            workflow_status="SUBMITTED",
        )
        self.client.force_login(User.objects.create_superuser(username="boss"))
        url = f"/results/subject/{self.subject1.id}/approve/"

        self.assertEqual(self.client.get(url).status_code, 405)
        result.refresh_from_db()
        self.assertEqual(result.workflow_status, "SUBMITTED")

        self.assertEqual(self.client.post(url).status_code, 302)
        result.refresh_from_db()
        self.assertEqual(result.workflow_status, "APPROVED")
