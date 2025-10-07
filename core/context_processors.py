from __future__ import annotations

from django.conf import settings


def site_identity(_request):
    """Provide basic site information to every template."""

    return {
        "site_name": getattr(settings, "SITE_NAME", "Personal Site"),
        "site_tagline": getattr(
            settings,
            "SITE_TAGLINE",
            "A friendly Django boilerplate.",
        ),
    }

