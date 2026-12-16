"""Counting a page view, and the filters that decide whether a response is one."""

from __future__ import annotations

import logging
import re

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpRequest, HttpResponse
from django.utils import timezone

from .models import DailyVisit
from .sources import classify

logger = logging.getLogger("visits")

# Crawlers, link-preview fetchers and scripts. Matched against the user agent, which is never stored.
_BOT = re.compile(r"bot|crawl|spider|slurp|preview|fetch|scan|monitor|curl|wget|python-|httpx|go-http|headless"
                  r"|blackbox|uptime|prometheus",
                  re.IGNORECASE)


#region Filters
def is_page_view(request: HttpRequest, response: HttpResponse) -> bool:
    """True for a person loading an HTML page: a successful GET that isn't a bot, a prefetch or the site's owner."""
    config = settings.VISITS
    if not config["ENABLED"] or request.method != "GET" or response.status_code != 200:
        return False
    if not response.get("Content-Type", "").startswith("text/html"):
        return False
    if request.path.startswith(tuple(config["EXCLUDE_PREFIXES"])):
        return False
    if request.headers.get("Sec-Purpose", "").startswith("prefetch") or request.headers.get("Purpose") == "prefetch":
        return False
    if _BOT.search(request.headers.get("User-Agent", "")) or not request.headers.get("User-Agent"):
        return False
    user = getattr(request, "user", None)
    return not (user is not None and user.is_staff)
#endregion


#region Counting
def record(path: str, source: str) -> None:
    """Add one view of ``path`` from ``source`` to today's count (UTC days, the site's TIME_ZONE)."""
    day = timezone.localdate()
    path = path[:255]
    rows = DailyVisit.objects.filter(day=day, path=path, source=source)
    if rows.update(count=F("count") + 1):
        return
    try:
        with transaction.atomic():
            DailyVisit.objects.create(day=day, path=path, source=source, count=1)
    except IntegrityError:
        # Another request created the row between the update and the insert.
        rows.update(count=F("count") + 1)


def count_view(request: HttpRequest, response: HttpResponse) -> None:
    """Record ``request`` if it is a page view. Never raises: a counting error must not break the page."""
    try:
        if is_page_view(request, response):
            record(request.path, classify(request))
    except Exception:  # noqa: BLE001 - counting is best effort
        logger.exception("Could not count a visit to %s", request.path)
#endregion
