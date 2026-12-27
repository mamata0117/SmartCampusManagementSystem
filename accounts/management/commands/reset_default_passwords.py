import csv
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.passwords import generate_password, needs_new_password


class Command(BaseCommand):
    help = (
        "Replace old default passwords with random ones. Only accounts that "
        "still use a default are changed. The new passwords are written once, "
        "to a CSV file outside the project folder."
    )

    def add_arguments(self, parser):
        parser.add_argument("--output", help="New CSV file for the passwords.")
        parser.add_argument(
            "--dry-run", action="store_true", help="Only count the accounts."
        )

    def handle(self, *args, **options):
        path = None
        if not options["dry_run"]:
            if not options["output"]:
                raise CommandError("Give --output FILE, or use --dry-run.")
            path = Path(options["output"]).resolve()
            if path.is_relative_to(Path(settings.BASE_DIR).resolve()):
                raise CommandError("Save the list outside the project folder.")
            if path.exists():
                raise CommandError(f"{path} already exists.")

        users = list(
            User.objects.select_related("student_profile", "teacher_profile")
            .order_by("username")
        )
        # Password hashing is slow on purpose, so spread it over the CPU cores.
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool:
            flags = []
            for flag in pool.map(needs_new_password, users):
                flags.append(flag)
                if len(flags) % 200 == 0:
                    self.stdout.write(f"Checked {len(flags)} of {len(users)}")
            targets = [user for user, flag in zip(users, flags) if flag]
            self.stdout.write(
                f"{len(targets)} of {len(users)} accounts still use a default password."
            )
            if options["dry_run"] or not targets:
                return targets_summary(targets)
            passwords = [generate_password() for _ in targets]
            hashes = list(pool.map(make_password, passwords))

        # Save the list first: if the update fails, no one is locked out.
        with open(path, "x", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["type", "username", "name", "active", "password"])
            for user, password in zip(targets, passwords):
                writer.writerow([
                    account_type(user), user.username, user.get_full_name(),
                    "yes" if user.is_active else "no", password,
                ])
        with transaction.atomic():
            for user, hashed in zip(targets, hashes):
                user.password = hashed
            User.objects.bulk_update(targets, ["password"], batch_size=200)
        self.stdout.write(self.style.SUCCESS(
            f"Reset {len(targets)} passwords. The list is in {path}"
        ))


def account_type(user):
    if user.is_superuser:
        return "admin"
    if hasattr(user, "teacher_profile"):
        return "teacher"
    if hasattr(user, "student_profile"):
        return "student"
    return "other"


def targets_summary(targets):
    counts = {}
    for user in targets:
        kind = account_type(user)
        counts[kind] = counts.get(kind, 0) + 1
    return ", ".join(f"{kind}: {count}" for kind, count in sorted(counts.items()))
