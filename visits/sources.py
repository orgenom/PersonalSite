"""Work out where a page view came from, as a short source name such as ``x``, ``github`` or ``direct``."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpRequest

#region Names
DIRECT = "direct"
INTERNAL = "internal"
# A ?ref= value is only kept when it looks like a source name, so a link can't fill the table with junk.
_REF_VALUE = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,31}$")
#endregion


#region Helpers
def _bare_host(host: str) -> str:
    """Lower-case host without a port or a leading ``www.``."""
    host = host.lower().split(":", 1)[0]
    return host[4:] if host.startswith("www.") else host


def _named_host(host: str, names: dict[str, str]) -> str | None:
    """The configured name for ``host`` or for any domain it sits under (``mobile.x.com`` matches ``x.com``)."""
    parts = host.split(".")
    for start in range(len(parts) - 1):
        name = names.get(".".join(parts[start:]))
        if name:
            return name
    return None
#endregion


#region Classifier
def classify(request: HttpRequest) -> str:
    """Source of a page view: a ``?ref=`` style tag first, then the referring site, else ``direct``.

    Referrers on the site's own host count as ``internal``. Referrers listed in ``VISITS["SOURCES"]`` get
    their configured name (``t.co`` and ``x.com`` are both ``x``); any other referrer is kept as its host.
    """
    config = settings.VISITS
    for param in config["REF_PARAMS"]:
        value = request.GET.get(param, "").strip().lower()
        if _REF_VALUE.match(value):
            return value

    referrer = request.META.get("HTTP_REFERER", "")
    host = _bare_host(urlsplit(referrer).netloc) if referrer else ""
    if not host:
        return DIRECT
    if host == _bare_host(request.get_host()):
        return INTERNAL
    return _named_host(host, config["SOURCES"]) or host[:64]
#endregion
