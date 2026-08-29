from students.models import Student
from teachers.models import Teacher


def is_supervisor_user(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return (
        user.is_superuser
        or user.groups.filter(name="Supervisors").exists()
        or user.has_perm("results.publish_results")
    )


def is_campus_admin(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return user.is_staff or is_supervisor_user(user)


def user_profiles(request):
    if not request.user.is_authenticated:
        return {}

    teacher = Teacher.for_user(request.user) if request.user.is_authenticated else None
    return {
        "student": Student.for_user(request.user),
        "teacher": teacher,
        "is_hod": bool(teacher and teacher.role == "HOD"),
        "is_supervisor": is_supervisor_user(request.user),
        "is_campus_admin": is_campus_admin(request.user),
    }
