import hashlib

DEV_SECRET_KEY = "django-insecure-=7q0*xf20o52(ov41nzj(h_edq7@ee(uu1u&_47d&34k*kiwhp"


def resolve_secret_key(getenv):
    explicit = getenv("SECRET_KEY")
    if explicit:
        return explicit
    seed = getenv("RAILWAY_PROJECT_ID") or getenv("RAILWAY_ENVIRONMENT_ID")
    if seed:
        return "railway-" + hashlib.sha256(f"smartcampus:{seed}".encode()).hexdigest()
    return DEV_SECRET_KEY
