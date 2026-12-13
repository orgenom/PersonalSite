"""Django settings for the personal_site project."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

#region Environment
# Load local values from .env; variables already set in the real environment take precedence.
load_dotenv(BASE_DIR / ".env")
#endregion

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-change-me",
)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

ALLOWED_HOSTS: list[str] = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0").split(",")

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "personal_site.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "core.context_processors.site_identity",
            ],
        },
    },
]

WSGI_APPLICATION = "personal_site.wsgi.application"
ASGI_APPLICATION = "personal_site.asgi.application"

DATABASES = {}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_L10N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

SITE_NAME = "Christian Monegro's Portfolio"
# One line under the name on the home page, also used as the default meta description.
SITE_TAGLINE = "Software developer. Projects, posts and notes on what I'm building."

#region Content
# Posts and projects are Markdown files in content/<type>/ (see core/content/).
CONTENT_DIR = Path(os.environ.get("DJANGO_CONTENT_DIR", BASE_DIR / "content"))
# Drafts (draft = true) are listed only when this is on; it follows DEBUG unless set explicitly.
CONTENT_INCLUDE_DRAFTS = os.environ.get("DJANGO_CONTENT_DRAFTS", "1" if DEBUG else "0") == "1"
# Production parses the files once per process; development re-reads them on every request.
CONTENT_CACHE = not DEBUG
#endregion

#region Code Atlas
# Published atlas sites live in static/atlases/<slug>/ (see core/atlas.py); projects name one with `atlas = "<slug>"`.
ATLAS_STATIC_DIR = "atlases"
#endregion

#region Recent Log
# Written from git history by scripts/changelog.py at deploy time (the container has no git).
RECENT_LOG_FILE = Path(os.environ.get("DJANGO_RECENT_LOG_FILE", BASE_DIR / "core" / "data" / "changelog.json"))
#endregion

#region Steam
# Credentials for the About page game widgets (see core/steam.py). Leave unset to hide them.
# API key: https://steamcommunity.com/dev/apikey - never commit it; provide it via the environment.
STEAM_API_KEY = os.environ.get("STEAM_API_KEY", "")
# 17-digit SteamID64 (e.g. 7656119xxxxxxxxxx), not a custom profile URL name.
STEAM_ID = os.environ.get("STEAM_ID", "")
STEAM_CACHE_SECONDS = int(os.environ.get("STEAM_CACHE_SECONDS", str(15 * 60)))
#endregion

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
