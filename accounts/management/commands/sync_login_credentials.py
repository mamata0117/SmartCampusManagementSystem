from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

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
        "Supervisor and SuperUser use role usernames."
    )

    def handle(self, *args, **options):
        student_count = 0
        for student in Student.objects.exclude(student_id__iexact="student"):
            student.save()
            user = student.user
            if not user:
                continue
            claim_username(user, student.login_username())
            user.set_password(Student.DEFAULT_PASSWORD)
            user.save(update_fields=["password"])
            student_count += 1
            self.stdout.write(
                f"Student {student.student_id} -> {user.username} / {Student.DEFAULT_PASSWORD}"
            )

        teacher_count = 0
        for teacher in Teacher.objects.exclude(teacher_id__iexact="teacher").select_related("user"):
            user = teacher.user
            if user is None:
                continue
            username, password = Teacher.login_for_role(teacher.role, teacher.teacher_id)
            claim_username(user, username)
            user.set_password(password)
            if teacher.role == "SUPERVISOR":
                user.is_staff = False
                sup_group, _ = Group.objects.get_or_create(name="Supervisors")
                user.groups.add(sup_group)
            user.save()
            teacher_count += 1
            self.stdout.write(f"{teacher.role} {teacher.teacher_id} -> {username} / {password}")

        supervisor, created = User.objects.get_or_create(
            username="Supervisor",
            defaults={"email": "supervisor@smartcampus.local", "is_staff": False},
        )
        supervisor.is_staff = False
        supervisor.is_superuser = False
        supervisor.set_password("Supervisor@123")
        supervisor.save()
        sup_group, _ = Group.objects.get_or_create(name="Supervisors")
        supervisor.groups.add(sup_group)
        self.stdout.write(
            f"Supervisor -> Supervisor / Supervisor@123 ({'created' if created else 'updated'})"
        )

        admin, created = User.objects.get_or_create(
            username="Admin",
            defaults={
                "is_staff": True,
                "is_superuser": True,
                "email": "admin@smartcampus.local",
            },
        )
        admin.is_staff = True
        admin.is_superuser = True
        admin.set_password("Admin@123")
        admin.save()
        self.stdout.write(
            f"SuperUser -> Admin / Admin@123 ({'created' if created else 'updated'})"
        )
        self.stdout.write(self.style.SUCCESS(
            f"Synced {student_count} students, {teacher_count} staff."
        ))
