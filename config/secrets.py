from django.core.exceptions import ImproperlyConfigured

MIN_LENGTH = 32


def resolve_secret_key(getenv):
    """Return the private SECRET_KEY, or refuse to start without one."""
    key = (getenv("SECRET_KEY") or "").strip()
    if not key:
        raise ImproperlyConfigured(
            "SECRET_KEY is not set. Add a private one to .env (see .env.example)."
        )
    if key.startswith("django-insecure-") or len(key) < MIN_LENGTH:
        raise ImproperlyConfigured(
            "SECRET_KEY is a placeholder or too short. "
            f"Use a private random value of at least {MIN_LENGTH} characters."
        )
    return key
