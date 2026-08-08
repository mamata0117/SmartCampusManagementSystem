from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from students.models import Student

from .models import Result


@login_required
def student_result(request, student_id):

    # -----------------------------------------
    # GET STUDENT
    # -----------------------------------------

    student = get_object_or_404(
        Student,
        student_id=student_id
    )

    # -----------------------------------------
    # GET PUBLISHED RESULTS
    # -----------------------------------------

    results = Result.objects.filter(
        student=student,
        published=True
    ).order_by(
        "semester",
        "subject_code"
    )

    # -----------------------------------------
    # GROUP RESULTS BY SEMESTER
    # -----------------------------------------

    semester_data = {}

    for result in results:

        semester_data.setdefault(
            result.semester,
            []
        ).append(result)

    semester_results = []

    # -----------------------------------------
    # PROCESS EACH SEMESTER
    # -----------------------------------------

    for semester, subjects in semester_data.items():

        total_points = 0
        total_credits = 0
        has_failed = False

        # Calculate this student's GPA

        for result in subjects:

            total_points += (
                float(result.grade_point)
                * result.credit_hours
            )

            total_credits += result.credit_hours

            if result.grade == "F":
                has_failed = True

        if total_credits > 0:

            gpa = round(
                total_points / total_credits,
                2
            )

        else:

            gpa = 0

        # -----------------------------------------
        # CALCULATE RANK FOR THIS SEMESTER
        # -----------------------------------------

        all_results = Result.objects.filter(
            semester=semester,
            published=True
        )

        student_gpas = {}

        for item in all_results:

            current_student_id = item.student.student_id

            if current_student_id not in student_gpas:

                student_gpas[current_student_id] = {
                    "points": 0,
                    "credits": 0,
                    "failed": False,
                }

            student_gpas[current_student_id]["points"] += (
                float(item.grade_point)
                * item.credit_hours
            )

            student_gpas[current_student_id]["credits"] += (
                item.credit_hours
            )

            if item.grade == "F":

                student_gpas[current_student_id]["failed"] = True

        # -----------------------------------------
        # CREATE RANKING LIST
        # -----------------------------------------

        ranking = []

        for current_student_id, data in student_gpas.items():

            if data["credits"] == 0:
                continue

            if data["failed"]:

                student_gpa = 0

            else:

                student_gpa = (
                    data["points"]
                    / data["credits"]
                )

            ranking.append({
                "student_id": current_student_id,
                "gpa": round(student_gpa, 2),
            })

        # Highest GPA first

        ranking.sort(
            key=lambda item: item["gpa"],
            reverse=True
        )

        # -----------------------------------------
        # FIND THIS STUDENT'S RANK
        # -----------------------------------------

        rank = None

        for position, item in enumerate(
            ranking,
            start=1
        ):

            if item["student_id"] == student.student_id:

                rank = position
                break

        # -----------------------------------------
        # STORE SEMESTER RESULT
        # -----------------------------------------

        semester_results.append({
            "semester": semester,
            "subjects": subjects,
            "gpa": gpa,
            "status": "FAIL" if has_failed else "PASS",
            "rank": rank,
        })

    # -----------------------------------------
    # RENDER RESULT PAGE
    # -----------------------------------------

    return render(
        request,
        "results/student_result.html",
        {
            "student": student,
            "semester_results": semester_results,
        }
    )