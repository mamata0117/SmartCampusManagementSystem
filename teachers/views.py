from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.db import transaction
from django.contrib.auth.models import User, Group

from accounts.context_processors import is_operational_staff
from accounts.passwords import generate_password
from students.models import Student
from results.models import Result
from .models import Teacher, TeacherAssignment, Subject
from .forms import TeacherForm


def _is_admin(user):
    return is_operational_staff(user)


def _hod_manager(user):
    if _is_admin(user):
        return None
    return Teacher.manager_for(user)


def _can_add_teachers(user):
    return _is_admin(user) or Teacher.manager_for(user) is not None


def _can_edit_teacher(user, target):
    if _is_admin(user):
        return True
    hod = Teacher.manager_for(user)
    return bool(hod and hod.can_manage(target))


@login_required
def teacher_dashboard(request):

    teacher = Teacher.for_user(request.user)
    if teacher is None:
        raise PermissionDenied("No teacher profile is linked to this login.")

    # Subjects assigned to this teacher
    assignments = TeacherAssignment.objects.filter(
        teacher=teacher
    ).select_related(
        "subject"
    ).order_by(
        "subject__semester",
        "subject__subject_code"
    )

    # -------------------------------------------------
    # HOD INFORMATION
    # -------------------------------------------------

    department_teachers = Teacher.objects.none()
    department_students = Student.objects.none()
    department_subjects = TeacherAssignment.objects.none()

    if teacher.role == "HOD":

        # Teachers belonging to HOD's department
        department_teachers = Teacher.objects.filter(
            department=teacher.department
        ).order_by(
            "teacher_id"
        )

        # Students belonging to HOD's department
        department_students = Student.objects.filter(
            department=teacher.department
        ).order_by(
            "student_id"
        )

        # Subjects assigned in this department
        department_subjects = TeacherAssignment.objects.filter(
            subject__department=teacher.department
        ).select_related(
            "teacher",
            "subject"
        ).order_by(
            "subject__semester",
            "subject__subject_code"
        )

    return render(
        request,
        "teachers/teacher_dashboard.html",
        {
            "teacher": teacher,
            "assignments": assignments,
            "can_manage_teachers": teacher.role == "HOD",

            "department_teachers": department_teachers,
            "department_students": department_students,
            "department_subjects": department_subjects,
        }
    )


@login_required
def teacher_list(request):
    if not (_is_admin(request.user) or Teacher.for_user(request.user)):
        raise PermissionDenied("You do not have permission to view the faculty directory.")

    search_query = request.GET.get("search", "").strip()
    dept_filter = request.GET.get("department", "").strip()
    sem_filter = request.GET.get("semester", "").strip()
    year_filter = request.GET.get("academic_year", "").strip()
    status_filter = request.GET.get("status", "").strip()

    hod = _hod_manager(request.user)
    teachers = Teacher.objects.all().order_by("department", "teacher_id")
    if hod:
        teachers = teachers.filter(department=hod.department)
        dept_filter = hod.department

    if search_query:
        teachers = teachers.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(teacher_id__icontains=search_query)
        )

    if dept_filter:
        teachers = teachers.filter(department=dept_filter)

    if sem_filter:
        teachers = teachers.filter(assignments__subject__semester=sem_filter)

    if year_filter:
        teachers = teachers.filter(assignments__academic_year=year_filter)

    if status_filter:
        teachers = teachers.filter(status=status_filter)

    teachers = teachers.distinct().prefetch_related("assignments__subject")

    # Stats cards
    stats_qs = Teacher.objects.filter(department=hod.department) if hod else Teacher.objects.all()
    total_teachers = stats_qs.count()
    active_teachers = stats_qs.filter(status="ACTIVE").count()
    hod_teachers = stats_qs.filter(role="HOD").count()
    departments_count = 1 if hod else len(Teacher.DEPARTMENT_CHOICES)

    # Process lists of semesters and courses count per teacher for layout
    for t in teachers:
        t_assignments = t.assignments.all()
        if year_filter:
            t_assignments = [a for a in t_assignments if a.academic_year == year_filter]
        
        sems = sorted(list(set(a.subject.semester for a in t_assignments)))
        if sems:
            t.semesters_display = "Sem " + ", ".join(str(s) for s in sems)
        else:
            t.semesters_display = "—"
            
        t.courses_count = len(set(a.subject_id for a in t_assignments))

    # Choices for filters
    departments = [choice[0] for choice in Teacher.DEPARTMENT_CHOICES]
    semesters = list(range(1, 9))
    academic_years = list(TeacherAssignment.objects.values_list("academic_year", flat=True).distinct().order_by("academic_year"))
    if not academic_years:
        academic_years = ["2026"]
    statuses = Teacher.STATUS_CHOICES

    return render(
        request,
        "teachers/teacher_list.html",
        {
            "teachers": teachers,
            "search_query": search_query,
            "dept_filter": dept_filter,
            "sem_filter": sem_filter,
            "year_filter": year_filter,
            "status_filter": status_filter,
            "departments": departments,
            "semesters": semesters,
            "academic_years": academic_years,
            "statuses": statuses,
            "can_manage_teachers": _can_add_teachers(request.user),
            "hod_department": hod.department if hod else "",
            
            # Stats
            "total_teachers": total_teachers,
            "active_teachers": active_teachers,
            "hod_teachers": hod_teachers,
            "departments_count": departments_count,
        }
    )


@login_required
def teacher_detail(request, teacher_id):
    if not (_is_admin(request.user) or Teacher.for_user(request.user)):
        raise PermissionDenied("You do not have permission to view teacher profiles.")

    teacher = get_object_or_404(
        Teacher,
        teacher_id=teacher_id
    )

    # Fetch detailed academic assignments
    assignments = TeacherAssignment.objects.filter(
        teacher=teacher
    ).select_related(
        "subject"
    ).order_by(
        "-academic_year",
        "subject__semester",
        "subject__subject_code"
    )

    # Count of entered results
    from results.models import Result
    results_count = Result.objects.filter(teacher=teacher).count()

    # Count of attendance sessions recorded
    from attendance.models import Attendance
    attendance_count = Attendance.objects.filter(assignment__teacher=teacher).count()

    return render(
        request,
        "teachers/teacher_detail.html",
        {
            "teacher": teacher,
            "assignments": assignments,
            "results_count": results_count,
            "attendance_count": attendance_count,
            "can_edit_this_teacher": _can_edit_teacher(request.user, teacher),
        }
    )


@login_required
def add_teacher(request):
    if not _can_add_teachers(request.user):
        raise PermissionDenied("Only administrators and HODs can add teachers.")

    hod = _hod_manager(request.user)

    if request.method == "POST":
        form = TeacherForm(request.POST, hod=hod)
        if form.is_valid():
            with transaction.atomic():
                t_id = form.cleaned_data["teacher_id"]
                email = form.cleaned_data["email"]
                role = form.cleaned_data["role"]
                password = form.cleaned_data["password"]
                first_name = form.cleaned_data["first_name"]
                last_name = form.cleaned_data["last_name"]

                generated = not password
                if generated:
                    password = generate_password()

                user = User.objects.create_user(
                    username=t_id,
                    email=email,
                    password=password
                )
                user.first_name = first_name
                user.last_name = last_name
                
                if role == "SUPERVISOR":
                    user.is_staff = False
                    sup_group, _ = Group.objects.get_or_create(name="Supervisors")
                    user.groups.add(sup_group)
                
                user.save()

                teacher = form.save(commit=False)
                teacher.user = user
                teacher.save()

                courses = form.cleaned_data.get("courses", [])
                academic_year = form.cleaned_data.get("academic_year") or "2082/83"
                for course in courses:
                    TeacherAssignment.objects.create(
                        teacher=teacher,
                        subject=course,
                        academic_year=academic_year
                    )

                messages.success(request, f"Teacher {first_name} {last_name} was added.")
                if generated:
                    messages.warning(
                        request,
                        f"Login: {t_id} / {password} "
                        "- write this password down now, it will not be shown again."
                    )
                return redirect("teachers:list")
    else:
        form = TeacherForm(hod=hod)

    subjects = Subject.objects.filter(status="Active")
    if hod:
        subjects = subjects.filter(department=hod.department)
    all_subjects = subjects.order_by("semester", "subject_code")
    return render(
        request,
        "teachers/add_teacher.html",
        {
            "form": form,
            "all_subjects": all_subjects,
            "action": "Add"
        }
    )


@login_required
def edit_teacher(request, teacher_id):
    teacher = get_object_or_404(Teacher, teacher_id=teacher_id)
    if not _can_edit_teacher(request.user, teacher):
        raise PermissionDenied("Only administrators and the department HOD can edit this teacher.")

    hod = _hod_manager(request.user)
    user = teacher.user

    if request.method == "POST":
        form = TeacherForm(request.POST, instance=teacher, hod=hod)
        if form.is_valid():
            with transaction.atomic():
                teacher = form.save()

                if user:
                    user.email = teacher.email
                    user.first_name = teacher.first_name
                    user.last_name = teacher.last_name
                    
                    new_password = form.cleaned_data.get("password")
                    if new_password:
                        user.set_password(new_password)

                    user.username = teacher.teacher_id
                    
                    sup_group, _ = Group.objects.get_or_create(name="Supervisors")
                    if teacher.role == "SUPERVISOR":
                        user.is_staff = False
                        user.groups.add(sup_group)
                    else:
                        user.groups.remove(sup_group)
                        
                    user.save()

                courses = form.cleaned_data.get("courses", [])
                academic_year = form.cleaned_data.get("academic_year") or "2082/83"
                
                existing_assignments = TeacherAssignment.objects.filter(
                    teacher=teacher,
                    academic_year=academic_year
                )
                existing_subject_ids = set(existing_assignments.values_list("subject_id", flat=True))
                selected_subject_ids = set(c.id for c in courses)

                for assignment in existing_assignments:
                    if assignment.subject_id not in selected_subject_ids:
                        has_results = Result.objects.filter(
                            teacher=teacher,
                            subject=assignment.subject
                        ).exists()
                        if not has_results:
                            assignment.delete()

                for course in courses:
                    if course.id not in existing_subject_ids:
                        TeacherAssignment.objects.create(
                            teacher=teacher,
                            subject=course,
                            academic_year=academic_year
                        )

                return redirect("teachers:detail", teacher_id=teacher.teacher_id)
    else:
        academic_year = "2082/83"
        existing_courses = Subject.objects.filter(
            assignments__teacher=teacher,
            assignments__academic_year=academic_year
        )
        existing_sems = list(set(str(c.semester) for c in existing_courses))
        
        form = TeacherForm(instance=teacher, hod=hod, initial={
            "academic_year": academic_year,
            "semesters": existing_sems,
            "courses": list(existing_courses)
        })

    subjects = Subject.objects.filter(status="Active")
    if hod:
        subjects = subjects.filter(department=hod.department)
    all_subjects = subjects.order_by("semester", "subject_code")
    return render(
        request,
        "teachers/edit_teacher.html",
        {
            "form": form,
            "teacher": teacher,
            "all_subjects": all_subjects,
            "action": "Edit"
        }
    )
