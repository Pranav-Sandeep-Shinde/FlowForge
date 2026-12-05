"""Isolated test settings; no developer or production environment is loaded."""

from .base import *  # noqa: F403


DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
SECRET_KEY = "flowforge-test-only-secret-do-not-use-outside-tests"

# Keep test runs independent of DATABASE_URL and any developer or production
# database. Django creates its test schema only inside this in-memory database.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
