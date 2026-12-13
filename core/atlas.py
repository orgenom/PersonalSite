"""Find Code Atlas sites published into ``static/atlases/``.

An atlas is published by hand on a development machine::

    codeatlas publish <name>.atlas.json --out static/atlases/<slug>

and a project names it with ``atlas = "<slug>"`` in its front matter. An optional still image
``static/atlases/<slug>.jpg`` (or ``.png`` / ``.webp``) is shown until a visitor opens the atlas.
Nothing in the deploy rebuilds atlases.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

logger = logging.getLogger(__name__)

POSTER_EXTENSIONS = (".webp", ".jpg", ".png")


#region Data definitions
@dataclass(frozen=True, slots=True)
class PublishedAtlas:
    """A published atlas site the project page can embed.

    Attributes:
        slug: Folder name under ``static/atlases/``.
        url: URL of the viewer's ``index.html``.
        poster_url: URL of the still image, or ``""`` when there is none.
        title: Site title from ``site.json`` (falls back to the slug).
        published_at: When ``codeatlas publish`` wrote the site, if recorded.
    """

    slug: str
    url: str
    poster_url: str = ""
    title: str = ""
    published_at: datetime | None = None
#endregion


#region Lookup
def _read_site(index_path: Path) -> dict[str, object]:
    """Read the ``site.json`` that ``codeatlas publish`` writes beside ``index.html``; empty if unreadable."""
    try:
        return json.loads((index_path.parent / "site.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def find_atlas(slug: str) -> PublishedAtlas | None:
    """Return the published atlas for ``slug``, or ``None`` if its folder has no ``index.html``.

    Args:
        slug: Folder name under ``ATLAS_STATIC_DIR`` (``atlases`` by default).
    """
    if not slug or "/" in slug or slug.startswith("."):
        return None
    prefix = getattr(settings, "ATLAS_STATIC_DIR", "atlases")
    index = finders.find(f"{prefix}/{slug}/index.html")
    if not index:
        return None
    site = _read_site(Path(index))
    poster = next(
        (f"{prefix}/{slug}{ext}" for ext in POSTER_EXTENSIONS if finders.find(f"{prefix}/{slug}{ext}")), ""
    )
    published_at = None
    if isinstance(site.get("published_at"), str):
        try:
            published_at = datetime.fromisoformat(str(site["published_at"]).replace("Z", "+00:00"))
        except ValueError:
            logger.warning("Atlas %s has an unreadable published_at: %r", slug, site["published_at"])
    return PublishedAtlas(
        slug=slug,
        url=static(f"{prefix}/{slug}/index.html"),
        poster_url=static(poster) if poster else "",
        title=str(site.get("title") or slug),
        published_at=published_at,
    )
#endregion
