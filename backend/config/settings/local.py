"""Local development settings."""

import environ

from .base import *  # noqa: F403
from .base import ENV_FILE, env

environ.Env.read_env(ENV_FILE)

SECRET_KEY = env("SECRET_KEY")
DATABASES = {
    "default": {
        **env.db("DATABASE_URL"),
        "CONN_MAX_AGE": 600,
        "CONN_HEALTH_CHECKS": True,
    }
}

# Match the existing local development behavior while allowing a developer to
# supply a narrower host list through the environment.
DEBUG = True
ALLOWED_HOSTS = [
    host
    for host in env.list(
        "ALLOWED_HOSTS",
        default=["localhost", "127.0.0.1", "::1"],
    )
    if host
]

CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
)
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
)
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
