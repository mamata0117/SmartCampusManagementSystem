from urllib.parse import parse_qs, unquote, urlparse


def database_config(getenv):
    url = getenv("DATABASE_URL")
    if url:
        return postgres_from_url(url)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": getenv("DB_NAME"),
        "USER": getenv("DB_USER"),
        "PASSWORD": getenv("DB_PASSWORD"),
        "HOST": getenv("DB_HOST"),
        "PORT": getenv("DB_PORT") or "5432",
    }


def postgres_from_url(url):
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    sslmode = (query.get("sslmode") or [None])[0]
    host = parsed.hostname or ""
    if not sslmode and ("railway" in host or host.endswith("rlwy.net")):
        sslmode = "require"
    config = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": host,
        "PORT": str(parsed.port or 5432),
        "CONN_MAX_AGE": 60,
    }
    if sslmode:
        config["OPTIONS"] = {"sslmode": sslmode}
    return config
