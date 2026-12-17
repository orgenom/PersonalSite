"""Django settings for the personal_site project."""

from __future__ import annotations

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

#region Environment
# Load local values from .env; variables already set in the real environment take precedence.
load_dotenv(BASE_DIR / ".env")
#endregion

#region Secret key
# The development fallback is public in this repository (and in the Dockerfile), so it is only
# accepted with DEBUG on. Production refuses to start without a real DJANGO_SECRET_KEY.
INSECURE_SECRET_KEY = "django-insecure-change-me"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", INSECURE_SECRET_KEY)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

if not DEBUG and SECRET_KEY in ("", INSECURE_SECRET_KEY):
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY to a long random value in .env when DJANGO_DEBUG=0.")
#endregion

ALLOWED_HOSTS: list[str] = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "comments",
    "visits",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Counts page views; needs request.user, so it stays after AuthenticationMiddleware.
    "visits.middleware.VisitCounterMiddleware",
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
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site_identity",
            ],
        },
    },
]

WSGI_APPLICATION = "personal_site.wsgi.application"
ASGI_APPLICATION = "personal_site.asgi.application"

#region Database
# SQLite holds comments and admin users only; content stays in Markdown files.
# Production keeps it on a Docker volume (DJANGO_DATA_DIR=/app/data, see compose.yaml).
DATA_DIR = Path(os.environ.get("DJANGO_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
    },
}
#endregion

# Origins allowed to POST forms (comments, admin) over HTTPS behind the proxy.
CSRF_TRUSTED_ORIGINS: list[str] = [
    origin for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if origin
]
# Admin lives at a configurable path so it is not at the default /admin/.
ADMIN_PATH = os.environ.get("DJANGO_ADMIN_PATH", "admin/")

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
        # Hashed file names, so each deploy gets new static URLs (see core/storage.py).
        "BACKEND": "core.storage.HashedStaticFilesStorage",
    },
}
# Files whose names change with their content are cached by browsers (and Cloudflare) for a year instead of
# being checked again every minute. WhiteNoise's own test only knows Django's hashed names (`base.<12 hex>.css`);
# the atlas viewer's files carry Vite's hashes (`main-CCtdjQr5.js`) and the atlas data carries the hash
# scripts/atlas.py gives it (`praxis-c504f99064.atlas.json`), so a returning phone opens an atlas from cache.
WHITENOISE_IMMUTABLE_FILE_TEST = (
    r"\.[0-9a-f]{12}\.[A-Za-z0-9]+$"
    r"|/atlases/_viewer/assets/[^/]+-[A-Za-z0-9_-]{8}\.(?:js|css)$"
    r"|/atlases/[^/]+/(?:atlas/)?[^/]+-[0-9a-f]{10}\.(?:atlas\.json|overlay\.json|json)$"
)

#region Site identity and sharing
# Used in page titles ("Opinonion · Christian Monegro"), link previews, the web app manifest and feeds.
SITE_NAME = "Christian Monegro"
# The name under the icon when the site is added to a phone's home screen (about 12 characters fit).
SITE_SHORT_NAME = "C. Monegro"
# The home page's browser title, and the title a link to the home page shows when shared.
SITE_HOME_TITLE = "Christian Monegro · Software developer"
# One line under the name on the home page and the default link-preview card; empty shows none.
SITE_TAGLINE = ""
# What search results and link previews say about a page that has no description of its own.
SITE_DESCRIPTION = "Projects, posts and notes by Christian Monegro, a software developer."
# The public address, without a trailing slash: canonical links, link previews and the sitemap use it, so they
# name the real site whatever host a request came in on.
SITE_URL = os.environ.get("DJANGO_SITE_URL", "https://christianmonegro.com").rstrip("/")
# Who the site is about, for search engines' structured data (schema.org Person on the home page).
SITE_AUTHOR = {
    "name": "Christian Monegro",
    "job_title": "Software developer",
    "same_as": ["https://github.com/orgenom", "https://www.linkedin.com/in/christianmonegro/"],
}
# Link-preview images live in static/<SOCIAL_CARD_DIR>/: default.jpg, plus <type>/<slug>.jpg per post or
# project, made by scripts/make_social_cards.py. A page without its own card shows the default one.
SOCIAL_CARD_DIR = "cards"
SOCIAL_CARD_SIZE = (1200, 630)
#endregion

#region Content
# Posts and projects are Markdown files in content/<type>/ (see core/content/).
CONTENT_DIR = Path(os.environ.get("DJANGO_CONTENT_DIR", BASE_DIR / "content"))
# Drafts (draft = true) are listed only when this is on; it follows DEBUG unless set explicitly.
CONTENT_INCLUDE_DRAFTS = os.environ.get("DJANGO_CONTENT_DRAFTS", "1" if DEBUG else "0") == "1"
# Production parses the files once per process; development re-reads them on every request.
CONTENT_CACHE = not DEBUG
#endregion

#region Home photos
# The photo reel beside the name on the home page shows every image in this static folder, in file-name order;
# the name after a number prefix is its caption ("01-graduation-with-dad.jpg" → "Graduation with dad"). An
# empty folder shows no reel. Run scripts/images.py after adding one, so phones get a small copy.
HOME_PHOTOS_DIR = "core/images/photos"
# How the reel looks and moves: the photo gallery tuner's "Copy settings" output, pasted as it is (core/gallery.py
# checks it; a missing file means the defaults).
HOME_PHOTOS_SETTINGS = CONTENT_DIR / "photo_reel.json"
# The frame's shape, as a CSS aspect-ratio, where the reel sits under the name (tablets and phones); beside the
# name it is as tall as the name block. Each photo fills its place, cropped around its upper middle (faces).
HOME_PHOTOS_ASPECT = "16 / 10"
#endregion

#region Code Atlas
# Atlases are published by scripts/atlas.py into static/atlases/<slug>/, opened by one shared viewer in
# static/atlases/_viewer/ (see core/atlas.py); projects name one with `atlas = "<slug>"`.
ATLAS_STATIC_DIR = "atlases"
ATLAS_VIEWER_DIR = "_viewer"
# The site's look for the viewer's panels, cards and buttons (passed as `?ui=`); "" leaves the viewer's own look.
ATLAS_UI_CSS = "core/css/atlas-ui.css"
#endregion

#region Recent Log
# Written from git history by scripts/changelog.py at deploy time (the container has no git).
RECENT_LOG_FILE = Path(os.environ.get("DJANGO_RECENT_LOG_FILE", BASE_DIR / "core" / "data" / "changelog.json"))
# Each entry links here, with {hash} replaced by its commit hash. Set it empty to show plain hashes.
RECENT_LOG_COMMIT_URL = os.environ.get(
    "DJANGO_RECENT_LOG_COMMIT_URL", "https://github.com/orgenom/PersonalSite/commit/{hash}"
)
#endregion

#region Comments
# Every comment is checked by these backends in order, cheap local checks first; the most severe verdict
# wins (reject > hold > allow) and a reject skips the rest. Each entry is {"BACKEND": dotted path,
# "OPTIONS": kwargs}. A backend that is not configured is skipped, unless its options say "required",
# in which case every comment is held until it is configured. A backend that fails holds the comment.
COMMENT_MODERATION = {
    "BACKENDS": [
        {"BACKEND": "comments.moderation.backends.duplicates.DuplicateBackend", "OPTIONS": {"window_hours": 24}},
        {
            "BACKEND": "comments.moderation.backends.heuristics.HeuristicBackend",
            "OPTIONS": {"max_links": 2, "reject_links": 5, "banned_words": []},
        },
        {
            "BACKEND": "comments.moderation.backends.gemini.GeminiDecisionsBackend",
            # Per-rule thresholds override the defaults in comments/moderation/backends/gemini.py, e.g.
            # {"is_spam": {"reject_at": 0.9, "hold_at": 0.5}}; None turns an action off.
            "OPTIONS": {"required": True, "thresholds": {}},
        },
    ],
    "STOP_ON_REJECT": True,
    # When True, comments every backend allows are published at once; held ones wait for admin approval.
    "AUTO_APPROVE": os.environ.get("COMMENTS_AUTO_APPROVE", "1") == "1",
}
# At most this many comments per visitor per window (seconds).
COMMENT_RATE_LIMIT = (5, 60 * 60)
#endregion

#region Visits
# Cookie-free page view counts: one row per day, page and source, with no IP, user agent or cookie kept
# (see visits/). Read them with `python manage.py visits` or `python scripts/remote.py visits`.
VISITS = {
    "ENABLED": os.environ.get("VISITS_ENABLED", "1") == "1",
    # Paths that are never counted. Non-HTML responses (feeds, images, robots.txt) are skipped anyway.
    "EXCLUDE_PREFIXES": ["/admin/", "/comments/", "/static/"],
    # Query parameters that name a source outright, e.g. christianmonegro.com/?ref=x
    "REF_PARAMS": ["ref", "utm_source"],
    # Referring domains (and their subdomains) grouped under one name; other referrers keep their host.
    "SOURCES": {
        "t.co": "x",
        "x.com": "x",
        "twitter.com": "x",
        "github.com": "github",
        "linkedin.com": "linkedin",
        "lnkd.in": "linkedin",
        "google.com": "google",
        "bing.com": "bing",
        "duckduckgo.com": "duckduckgo",
        "news.ycombinator.com": "hackernews",
        "reddit.com": "reddit",
    },
}
#endregion

#region Logging
# Moderation decisions (one line per comment, with each backend's verdict and reasons) go to the console,
# which is the container log in production (python scripts/remote.py logs).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "loggers": {
        "comments": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "visits": {"handlers": ["console"], "level": "WARNING", "propagate": False},
    },
}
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
