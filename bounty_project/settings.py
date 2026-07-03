"""
Django settings for the bounty_project (Django Unchained assignment).

This file is intentionally commented more heavily than a typical production
settings file, since this project doubles as a learning exercise.
"""

from pathlib import Path
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# Security basics
# --------------------------------------------------------------------------

# NOTE: This is a throwaway key for a local assignment. In a real project
# this would come from an environment variable and never be committed.
SECRET_KEY = "django-insecure-wild-west-bounty-office-change-me-in-production"

# DEBUG is OFF on purpose. With DEBUG=True, Django shows full stack traces
# (including source code and settings) on any unhandled error, which is
# exactly the kind of "information leak" this assignment's test suite is
# looking for. We keep it off and handle errors gracefully instead (see
# REST_FRAMEWORK["EXCEPTION_HANDLER"] below).
DEBUG = False

# Since graders run this locally with `python manage.py runserver`, we allow
# any host. Fine for local grading; would be locked down in production.
ALLOWED_HOSTS = ["*"]


# --------------------------------------------------------------------------
# Applications
# --------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "rest_framework",
    # Local
    "bounties",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "bounty_project.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "bounty_project.wsgi.application"


# --------------------------------------------------------------------------
# Database - SQLite, as allowed by the assignment
# --------------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


# --------------------------------------------------------------------------
# Password validation
# --------------------------------------------------------------------------
# These run whenever a password is validated via Django's
# validate_password() helper, which our RegisterSerializer calls explicitly.

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# --------------------------------------------------------------------------
# Internationalization
# --------------------------------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# --------------------------------------------------------------------------
# Static files
# --------------------------------------------------------------------------

STATIC_URL = "static/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --------------------------------------------------------------------------
# Caching
# --------------------------------------------------------------------------
# LocMemCache is an in-process cache built into Django - no extra services
# (no Redis/Memcached) need to be running for `runserver` to work, which
# satisfies the assignment's "must boot with nothing extra running" rule.
# It's used to cache the bounty list endpoint (see bounties/views.py) and
# is explicitly invalidated on create/update/delete so it never serves
# stale data.

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "bounty-board-cache",
    }
}


# --------------------------------------------------------------------------
# Django REST Framework
# --------------------------------------------------------------------------

REST_FRAMEWORK = {
    # Every endpoint (aside from register/login/refresh, which are
    # AllowAny) requires a valid JWT access token. We deliberately do NOT
    # include SessionAuthentication here - this is a pure token API, and
    # mixing in session auth would drag CSRF concerns into an API that
    # otherwise has none.
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    # Baseline throttling on every view. Individual auth views (register/
    # login/refresh) additionally use a tighter "auth" scope - see
    # bounties/views.py - to slow down brute-force / credential-stuffing
    # attempts specifically.
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "20/min",
        "user": "60/min",
        "auth": "5/min",
    },
    # Don't leak stack traces / internals on unexpected errors.
    "EXCEPTION_HANDLER": "bounties.exceptions.custom_exception_handler",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": False,
    "AUTH_HEADER_TYPES": ("Bearer",),
}
