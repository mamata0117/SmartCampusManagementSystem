from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from students.models import Student
from teachers.models import Teacher, TeacherAssignment

from .models import Attendance


@login_required
def take_attendance(request):

    teacher = get_object_or_404(
        Teacher,
        user=request.user
    )

    assignments = TeacherAssignment.objects.filter(
        teacher=teacher
    ).select_related(
        "subject"
    ).order_by(
        "subject__semester",
        "subject__subject_code"
    )

    selected_assignment = None
    students = []
    selected_date = request.GET.get(
        "date",
        str(timezone.localdate())
    )

    assignment_id = request.GET.get("assignment")

    if assignment_id:

        selected_assignment = get_object_or_404(
            TeacherAssignment,
            id=assignment_id,
            teacher=teacher
        )

        students = Student.objects.filter(
            department=selected_assignment.subject.department,
            semester=selected_assignment.subject.semester,
            status="ACTIVE"
        ).order_by(
            "student_id"
        )

    if request.method == "POST":

        assignment_id = request.POST.get(
            "assignment"
        )

        attendance_date = request.POST.get(
            "date"
        )

        assignment = get_object_or_404(
            TeacherAssignment,
            id=assignment_id,
            teacher=teacher
        )

        students = Student.objects.filter(
            department=assignment.subject.department,
            semester=assignment.subject.semester,
            status="ACTIVE"
        )

        for student in students:

            status = request.POST.get(
                f"student_{student.id}",
                "ABSENT"
            )

            Attendance.objects.update_or_create(
                student=student,
                assignment=assignment,
                date=attendance_date,
                defaults={
                    "status": status
                }
            )

        return redirect(
            f"/attendance/?assignment={assignment.id}&date={attendance_date}"
        )

    existing_attendance = {}

    if selected_assignment:

        records = Attendance.objects.filter(
            assignment=selected_assignment,
            date=selected_date
        )

        existing_attendance = {
            record.student_id: record.status
            for record in records
        }

    return render(
        request,
        "attendance/take_attendance.html",
        {
            "teacher": teacher,
            "assignments": assignments,
            "selected_assignment": selected_assignment,
            "students": students,
            "selected_date": selected_date,
            "existing_attendance": existing_attendance,
        }
    )
@login_required
@login_required
def student_attendance(request):

    student = get_object_or_404(
        Student,
        student_id__iexact=request.user.username
    )

    records = Attendance.objects.filter(
        student=student
    ).select_related(
        "assignment__subject"
    ).order_by(
        "-date"
    )

    subject_data = {}

    for record in records:

        subject = record.assignment.subject

        if subject.id not in subject_data:

            subject_data[subject.id] = {
                "subject": subject,
                "total": 0,
                "present": 0,
                "absent": 0,
            }

        data = subject_data[subject.id]

        data["total"] += 1

        if record.status == "PRESENT":
            data["present"] += 1
        else:
            data["absent"] += 1


    attendance_summary = []

    for data in subject_data.values():

        if data["total"] > 0:

            percentage = (
                data["present"]
                / data["total"]
            ) * 100

        else:

            percentage = 0

        data["percentage"] = round(
            percentage,
            2
        )

        attendance_summary.append(data)


    total_classes = sum(
        item["total"]
        for item in attendance_summary
    )

    total_present = sum(
        item["present"]
        for item in attendance_summary
    )

    total_absent = sum(
        item["absent"]
        for item in attendance_summary
    )


    if total_classes > 0:

        overall_percentage = round(
            (total_present / total_classes) * 100,
            2
        )

    else:

        overall_percentage = 0


    return render(
        request,
        "attendance/student_attendance.html",
        {
            "student": student,
            "attendance_summary": attendance_summary,
            "total_classes": total_classes,
            "total_present": total_present,
            "total_absent": total_absent,
            "overall_percentage": overall_percentage,
        }
    )