import secrets

from django.contrib.auth.hashers import check_password

# Shared passwords that older versions gave to every new account. They are
# public, so they are kept only to find accounts that still use them.
RETIRED_DEFAULT_PASSWORDS = (
    "Student@123",
    "Teacher@123",
    "HOD@123",
    "Supervisor@123",
    "Admin@123",
)

# No look-alike characters (0/O, 1/l/I), because people copy these by hand.
ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_password(length=14):
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def needs_new_password(user):
    """True if the account has a blank or unusable password, or a retired default."""
    return not user.password or not user.has_usable_password() or any(
        check_password(password, user.password) for password in RETIRED_DEFAULT_PASSWORDS
    )
