"""Settings for faster tests: python manage.py test --settings=config.test_settings"""
from config.settings import *  # noqa: F403

# Tests only. The real site keeps the strong default password hashing.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
