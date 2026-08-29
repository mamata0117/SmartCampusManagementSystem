from datetime import timedelta
from decimal import Decimal
from hashlib import md5

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from attendance.models import Attendance
from fees.models import FeeStructure, Payment
from results.models import Result, ResultConfig
from students.models import Student
from teachers.models import Subject, Teacher, TeacherAssignment

ACADEMIC_YEAR = "2026"

SKIP_STUDENT_IDS = {"student"}
SKIP_TEACHER_IDS = {"teacher", "T999"}

CURRICULUM = {
    "Computer": {
        3: [
            ("CS301", "Operating Systems", 3),
            ("CS302", "Computer Networks", 3),
            ("CS303", "Discrete Mathematics", 3),
            ("CS304", "Software Engineering", 3),
            ("CS305", "Web Technology", 3),
        ],
        4: [
            ("CS401", "Database Management Systems", 3),
            ("CS402", "Theory of Computation", 3),
            ("CS403", "Computer Graphics", 3),
            ("CS404", "Numerical Methods", 3),
            ("CS405", "System Analysis and Design", 3),
        ],
        5: [
            ("CS501", "Artificial Intelligence", 3),
            ("CS502", "Compiler Design", 3),
            ("CS503", "Information Security", 3),
            ("CS504", "Design and Analysis of Algorithms", 3),
            ("CS505", "Embedded Systems", 3),
        ],
        6: [
            ("CS601", "Machine Learning", 3),
            ("CS602", "Mobile Application Development", 3),
            ("CS603", "Distributed Systems", 3),
            ("CS604", "Cloud Computing", 3),
            ("CS605", "Image Processing", 3),
        ],
        7: [
            ("CS701", "Data Mining", 3),
            ("CS702", "Internet of Things", 3),
            ("CS703", "Project I", 3),
            ("CS704", "Simulation and Modeling", 3),
            ("CS705", "Elective I", 3),
        ],
        8: [
            ("CS801", "Big Data Analytics", 3),
            ("CS802", "Cyber Security", 3),
            ("CS803", "Project II", 4),
            ("CS804", "Professional Practice", 2),
            ("CS805", "Elective II", 3),
        ],
    },
    "Architecture": {
        3: [
            ("AR301", "Architectural Design III", 4),
            ("AR302", "Building Services", 3),
            ("AR303", "History of Architecture II", 3),
            ("AR304", "Structure I", 3),
            ("AR305", "Climatology", 3),
        ],
        4: [
            ("AR401", "Architectural Design IV", 4),
            ("AR402", "Building Construction II", 3),
            ("AR403", "Structure II", 3),
            ("AR404", "Settlement Planning", 3),
            ("AR405", "Estimating and Costing", 3),
        ],
        5: [
            ("AR501", "Architectural Design V", 4),
            ("AR502", "Working Drawing", 3),
            ("AR503", "Interior Design", 3),
            ("AR504", "Urban Design", 3),
            ("AR505", "Building Economics", 3),
        ],
        6: [
            ("AR601", "Architectural Design VI", 4),
            ("AR602", "Landscape Design", 3),
            ("AR603", "Architectural Conservation", 3),
            ("AR604", "Professional Practice I", 3),
            ("AR605", "Elective I", 3),
        ],
        7: [
            ("AR701", "Architectural Design VII", 4),
            ("AR702", "Thesis Research", 3),
            ("AR703", "Housing", 3),
            ("AR704", "Construction Management", 3),
            ("AR705", "Elective II", 3),
        ],
        8: [
            ("AR801", "Thesis Project", 6),
            ("AR802", "Professional Practice II", 3),
            ("AR803", "Specification Writing", 3),
            ("AR804", "Elective III", 3),
            ("AR805", "Internship Seminar", 2),
        ],
    },
    "Electrical": {
        3: [
            ("EE301", "Electrical Machines II", 3),
            ("EE302", "Power System I", 3),
            ("EE303", "Analog Electronics", 3),
            ("EE304", "Electromagnetic Fields", 3),
            ("EE305", "Instrumentation", 3),
        ],
        4: [
            ("EE401", "Power System II", 3),
            ("EE402", "Control Systems", 3),
            ("EE403", "Power Electronics", 3),
            ("EE404", "Digital Signal Processing", 3),
            ("EE405", "Electrical Measurement", 3),
        ],
        5: [
            ("EE501", "Electrical Machine Design", 3),
            ("EE502", "High Voltage Engineering", 3),
            ("EE503", "Microcontroller", 3),
            ("EE504", "Power System Protection", 3),
            ("EE505", "Communication Systems", 3),
        ],
        6: [
            ("EE601", "Renewable Energy", 3),
            ("EE602", "Industrial Drives", 3),
            ("EE603", "Switchgear and Protection", 3),
            ("EE604", "Digital Control", 3),
            ("EE605", "Elective I", 3),
        ],
        7: [
            ("EE701", "Power System Operation", 3),
            ("EE702", "Project I", 3),
            ("EE703", "Utilization of Electrical Energy", 3),
            ("EE704", "Smart Grid", 3),
            ("EE705", "Elective II", 3),
        ],
        8: [
            ("EE801", "Project II", 4),
            ("EE802", "Professional Practice", 2),
            ("EE803", "Energy Management", 3),
            ("EE804", "Elective III", 3),
            ("EE805", "Internship", 2),
        ],
    },
}


def _digest(key):
    return int(md5(key.encode()).hexdigest(), 16)


def recent_weekdays(count=8):
    day = timezone.localdate()
    dates = []
    while len(dates) < count:
        if day.weekday() < 5:
            dates.append(day)
        day -= timedelta(days=1)
    return dates


def marks_for(student_id, subject_code):
    n = _digest(f"{student_id}:{subject_code}")
    bucket = n % 100
    if bucket < 8:
        return Decimal("16.00"), Decimal("32.00")
    if bucket < 12:
        return Decimal("18.00"), Decimal("40.00")
    return Decimal(30 + (n % 18)), Decimal(28 + ((n // 7) % 20))


class Command(BaseCommand):
    help = (
        "Seed demo subjects (semesters 3-8), teacher assignments, "
        "attendance, payments, and published results."
    )

    def handle(self, *args, **options):
        subject_count = self._seed_subjects()
        assignment_count = self._seed_assignments()
        config_count = self._seed_result_config()
        attendance_count = self._seed_attendance()
        payment_count = self._seed_payments()
        result_count = self._seed_results()

        self.stdout.write(self.style.SUCCESS(
            "Demo data ready: "
            f"{subject_count} subjects, {assignment_count} assignments, "
            f"{attendance_count} attendance, {payment_count} payments, "
            f"{result_count} results, {config_count} result configs."
        ))

    def _seed_subjects(self):
        created = 0
        for department, semesters in CURRICULUM.items():
            program = f"Bachelor of {department}"
            for semester, courses in semesters.items():
                for code, name, credits in courses:
                    if Subject.objects.filter(department=department, subject_code=code).exists():
                        continue
                    Subject.objects.create(
                        department=department,
                        semester=semester,
                        subject_code=code,
                        subject_name=name,
                        credit_hours=credits,
                        program=program,
                        course_type="Project" if "Project" in name or "Thesis" in name else "Theory",
                        status="Active",
                    )
                    created += 1
        return created

    def _teachers_by_department(self):
        teachers = {}
        for teacher in Teacher.objects.exclude(teacher_id__in=SKIP_TEACHER_IDS).order_by("teacher_id"):
            teachers.setdefault(teacher.department, []).append(teacher)
        return teachers

    def _seed_assignments(self):
        created = 0
        teachers = self._teachers_by_department()
        for department, roster in teachers.items():
            subjects = Subject.objects.filter(department=department).order_by("semester", "subject_code")
            for index, subject in enumerate(subjects):
                if TeacherAssignment.objects.filter(subject=subject, academic_year=ACADEMIC_YEAR).exists():
                    continue
                TeacherAssignment.objects.create(
                    teacher=roster[index % len(roster)],
                    subject=subject,
                    academic_year=ACADEMIC_YEAR,
                )
                created += 1
        return created

    def _seed_result_config(self):
        created = 0
        for program in CURRICULUM:
            _, made = ResultConfig.objects.get_or_create(
                program=program,
                defaults={
                    "internal_weight": Decimal("0.50"),
                    "external_weight": Decimal("0.50"),
                    "internal_pass_percent": Decimal("40.00"),
                    "external_pass_percent": Decimal("40.00"),
                    "final_pass_percent": Decimal("40.00"),
                },
            )
            if made:
                created += 1
        return created

    def _active_students(self):
        return (
            Student.objects.exclude(student_id__iexact="student")
            .filter(department__in=CURRICULUM, status="ACTIVE")
            .order_by("student_id")
        )

    def _seed_attendance(self):
        dates = recent_weekdays(8)
        records = []
        for student in self._active_students():
            assignments = TeacherAssignment.objects.filter(
                subject__department=student.department,
                subject__semester=student.semester,
                academic_year=ACADEMIC_YEAR,
            )
            for assignment in assignments:
                for day in dates:
                    status = "ABSENT" if _digest(
                        f"{student.student_id}:{assignment.subject_id}:{day}"
                    ) % 8 == 0 else "PRESENT"
                    records.append(Attendance(
                        student=student,
                        assignment=assignment,
                        date=day,
                        status=status,
                    ))
        Attendance.objects.bulk_create(records, ignore_conflicts=True, batch_size=500)
        return len(records)

    def _seed_payments(self):
        created = 0
        fee_map = {
            (row.department, row.semester): row.semester_fee
            for row in FeeStructure.objects.filter(academic_year=ACADEMIC_YEAR, is_active=True)
        }
        methods = ["BANK", "ESEWA", "KHALTI"]
        for index, student in enumerate(self._active_students()):
            fee = fee_map.get((student.department, student.semester), Decimal("100000"))
            has_approved = Payment.objects.filter(student=student, status="APPROVED").exists()
            if not has_approved:
                share = Decimal("0.40") + Decimal(index % 4) * Decimal("0.10")
                amount = (fee * share).quantize(Decimal("0.01"))
                Payment.objects.create(
                    student=student,
                    semester=student.semester,
                    amount=amount,
                    payment_method=methods[index % 3],
                    transaction_id=f"TXN-{student.student_id}-A",
                    remarks="Demo approved payment",
                    status="APPROVED",
                )
                created += 1
            if index % 5 == 0 and not Payment.objects.filter(student=student, status="PENDING").exists():
                Payment.objects.create(
                    student=student,
                    semester=student.semester,
                    amount=Decimal("5000.00"),
                    payment_method="ESEWA",
                    transaction_id=f"TXN-{student.student_id}-P",
                    remarks="Demo pending payment",
                    status="PENDING",
                )
                created += 1
            if index % 11 == 0 and not Payment.objects.filter(student=student, status="REJECTED").exists():
                Payment.objects.create(
                    student=student,
                    semester=student.semester,
                    amount=Decimal("10000.00"),
                    payment_method="KHALTI",
                    transaction_id=f"TXN-{student.student_id}-R",
                    remarks="Demo rejected payment",
                    status="REJECTED",
                    rejection_reason="Unclear transaction reference",
                )
                created += 1
        return created

    def _seed_results(self):
        created = 0
        publisher = User.objects.filter(is_superuser=True).first()
        now = timezone.now()
        existing = set(
            Result.objects.values_list("student_id", "subject_id", "attempt_number")
        )
        assignment_teacher = {
            row.subject_id: row.teacher
            for row in TeacherAssignment.objects.filter(academic_year=ACADEMIC_YEAR).select_related("teacher")
        }
        for student in self._active_students():
            subjects = Subject.objects.filter(
                department=student.department,
                semester__lte=student.semester,
            )
            for subject in subjects:
                if (student.id, subject.id, 1) in existing:
                    continue
                internal, external = marks_for(student.student_id, subject.subject_code)
                result = Result(
                    student=student,
                    subject=subject,
                    teacher=assignment_teacher.get(subject.id),
                    internal_marks=internal,
                    external_marks=external,
                    academic_year=ACADEMIC_YEAR,
                    attempt_number=1,
                    workflow_status="PUBLISHED",
                    published_by=publisher,
                    published_at=now,
                )
                result.save()
                created += 1
        return created
