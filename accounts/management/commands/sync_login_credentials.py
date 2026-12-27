from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from accounts.passwords import generate_password, needs_new_password
from students.models import Student
from teachers.models import Teacher


def _is_linked(user):
    return (
        Teacher.objects.filter(user=user).exists()
        or Student.objects.filter(user=user).exists()
    )


def claim_username(user, desired):
    if not user or not desired or user.username == desired:
        return user
    clash = User.objects.filter(username=desired).exclude(pk=user.pk).first()
    if clash:
        if _is_linked(clash):
            return user
        clash.delete()
    user.username = desired
    user.save(update_fields=["username"])
    return user


class Command(BaseCommand):
    help = (
        "DB login identities: students use roll number, teachers use teacher ID, "
        "Supervisor and SuperUser use role usernames. Accounts that are new or "
        "still use an old default password get a random one, printed once. "
        "Other passwords are left alone."
    )

    def _issue_password(self, user, label, password=None):
        """Give the account a random password if it needs one, and print it once."""
        if password is None:
            if not needs_new_password(user):
                self.stdout.write(f"{label} -> {user.username} (password unchanged)")
                return
            password = generate_password()
            user.set_password(password)
            user.save(update_fields=["password"])
        self.stdout.write(f"{label} -> {user.username} / {password}")

    def handle(self, *args, **options):
        student_count = 0
        for student in Student.objects.exclude(student_id__iexact="student"):
            student.save()
            user = student.user
            if not user:
                continue
            claim_username(user, student.login_username())
            self._issue_password(
                user, f"Student {student.student_id}", student.initial_password
            )
            student_count += 1

        teacher_count = 0
        for teacher in Teacher.objects.exclude(teacher_id__iexact="teacher").select_related("user"):
            user = teacher.user
            if user is None:
                continue
            claim_username(user, teacher.teacher_id)
            if teacher.role == "SUPERVISOR":
                user.is_staff = False
                user.save(update_fields=["is_staff"])
                sup_group, _ = Group.objects.get_or_create(name="Supervisors")
                user.groups.add(sup_group)
            self._issue_password(user, f"{teacher.role} {teacher.teacher_id}")
            teacher_count += 1

        supervisor, _ = User.objects.get_or_create(
            username="Supervisor",
            defaults={"email": "supervisor@smartcampus.local"},
        )
        supervisor.is_staff = False
        supervisor.is_superuser = False
        supervisor.save(update_fields=["is_staff", "is_superuser"])
        sup_group, _ = Group.objects.get_or_create(name="Supervisors")
        supervisor.groups.add(sup_group)
        self._issue_password(supervisor, "Supervisor")

        # Create Admin only if nobody could administer the site otherwise.
        admin = User.objects.filter(username="Admin").first()
        if admin is None and not User.objects.filter(is_superuser=True, is_active=True).exists():
            admin = User.objects.create(
                username="Admin",
                email="admin@smartcampus.local",
                is_staff=True,
                is_superuser=True,
            )
        if admin is not None:
            self._issue_password(admin, "SuperUser")

        self.stdout.write(self.style.SUCCESS(
            f"Synced {student_count} students, {teacher_count} staff."
        ))
