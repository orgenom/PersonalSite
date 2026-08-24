"""WSGI config for personal_site project."""

from __future__ import annotations

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "personal_site.settings")

application = get_wsgi_application()

