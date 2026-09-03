from students.models import Student
from teachers.models import Teacher


def is_supervisor_user(user):
    """Exam supervisor only. SuperUser is a different role."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser:
        return False
    return user.groups.filter(name="Supervisors").exists()


def is_campus_admin(user):
    """Campus-wide admin sidebar. Supervisor is not campus admin."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_supervisor_user(user):
        return False
    return user.is_superuser


def is_operational_staff(user):
    """Students, fees, teachers, attendance. Not the exam supervisor."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_supervisor_user(user):
        return False
    return user.is_superuser or user.is_staff


def can_supervise_results(user):
    """Publish / in-phase result edits: supervisor or SuperUser."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return user.is_superuser or is_supervisor_user(user)


def user_profiles(request):
    if not request.user.is_authenticated:
        return {}

    teacher = Teacher.for_user(request.user)
    return {
        "student": Student.for_user(request.user),
        "teacher": teacher,
        "is_hod": bool(teacher and teacher.role == "HOD"),
        "is_supervisor": is_supervisor_user(request.user),
        "is_campus_admin": is_campus_admin(request.user),
    }
