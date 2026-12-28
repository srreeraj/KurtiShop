from .base import *


# ============================================================
# DEVELOPMENT
# ============================================================

DEBUG = True

# Development and tests serve source static files directly; production uses
# WhiteNoise's manifest storage after collectstatic.
STORAGES = {
    **STORAGES,
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


# ============================================================
# SECURITY
# ============================================================

SECRET_KEY = env("SECRET_KEY")


# ============================================================
# HOSTS
# ============================================================

ALLOWED_HOSTS = env.list(
    "ALLOWED_HOSTS",
    default=[
        "localhost",
        "127.0.0.1",
        ".trycloudflare.com",
    ],
)


# ============================================================
# CSRF
# ============================================================

CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=[
        "https://*.trycloudflare.com",
    ],
)


# ============================================================
# DEVELOPMENT-ONLY SECURITY
# ============================================================

SECURE_SSL_REDIRECT = False

SESSION_COOKIE_SECURE = False

CSRF_COOKIE_SECURE = False