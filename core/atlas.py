"""Find Code Atlas maps published into ``static/atlases/``.

``scripts/atlas.py`` publishes them (see ``atlases.toml``)::

    static/atlases/_viewer/index.html    one copy of the viewer, shared by every atlas
    static/atlases/<slug>/site.json      one atlas's data, which the viewer opens with ``?site=``
    static/atlases/<slug>.jpg            optional still (or ``.png`` / ``.webp``) shown until it is opened

A project names one with ``atlas = "<slug>"`` in its front matter. Nothing in the deploy rebuilds atlases.

When the atlas has stories, the panel lists them beside the frame and leads with the first one, and the
viewer is opened with ``stories=page`` so the page, not the viewer's own dock, shows them (atlas.js).

The panel also gets the files the viewer loads before it can draw anything (its scripts and stylesheets, read
from the viewer's ``index.html``) with their sizes, so atlas.js can fetch them itself and show how far along
they are: the viewer's own loading bar only starts moving once those have arrived.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

logger = logging.getLogger(__name__)

POSTER_EXTENSIONS = (".webp", ".jpg", ".png")


#region Data definitions
@dataclass(frozen=True, slots=True)
class AtlasStory:
    """A user story the atlas tells: what a person does, followed through the code.

    Attributes:
        id: The story's id in the atlas, which the viewer opens it by.
        name: Its title.
        summary: One or two sentences on it, or ``""``.
    """

    id: str
    name: str
    summary: str = ""


@dataclass(frozen=True, slots=True)
class PublishedAtlas:
    """A published atlas the project page can embed.

    Attributes:
        slug: Folder name under ``static/atlases/``.
        url: The shared viewer opened on this atlas, full screen, dressed in the site's look (``ui=``, the
            ``ATLAS_UI_CSS`` stylesheet) when the setting names one.
        embed_url: The same in embed mode (``?embed=1``): the map alone, for the panel's frame, without the
            viewer's own full-screen link (``full=0``), since the panel has one, and with ``stories=page``
            when there are stories, since the panel shows them.
        poster_url: URL of the still image, or ``""`` when there is none.
        poster_path: Its static path (``atlases/<slug>.jpg``), which the ``picture`` tag finds its smaller copies
            by (core/images.py), or ``""``.
        title: Site title from ``site.json`` (falls back to the slug).
        published_at: When the atlas was last published.
        mapped_at: When the exploration skill wrote the atlas, i.e. how old the map of the code is.
        revision: Short commit id of the code the atlas describes (first source), or ``""``.
        stories: The atlas's user stories, in the atlas's order.
        preload: The files the viewer loads before it can start, as ``(url, bytes)``: URLs exactly as the
            viewer asks for them (so a copy fetched first is read from the cache), sizes uncompressed.
        data_bytes: Uncompressed size of the atlas data the viewer then downloads itself (site.json and the
            files it names), so the panel can split its progress bar between the two.
    """

    slug: str
    url: str
    embed_url: str
    poster_url: str = ""
    poster_path: str = ""
    title: str = ""
    published_at: datetime | None = None
    mapped_at: datetime | None = None
    revision: str = ""
    stories: tuple[AtlasStory, ...] = field(default_factory=tuple)
    preload: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    data_bytes: int = 0

    @property
    def preload_json(self) -> str:
        """``preload`` as JSON, for the panel's ``data-atlas-preload`` attribute."""
        return json.dumps([[url, size] for url, size in self.preload], separators=(",", ":"))

    @property
    def poster_alt(self) -> str:
        """The still's text alternative."""
        return f"Still of the {self.title} atlas: the code's modules as a 3D map."

    @property
    def featured(self) -> AtlasStory | None:
        """The story the panel leads with: the atlas's first, or ``None`` when it has none."""
        return self.stories[0] if self.stories else None
#endregion


#region Lookup
def _read_site(path: str) -> dict[str, object]:
    """Read a published ``site.json``; empty if unreadable."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _when(site: dict[str, object], key: str, slug: str) -> datetime | None:
    """Parse an ISO time from ``site.json``, or ``None`` when it is missing or unreadable."""
    value = site.get(key)
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        logger.warning("Atlas %s has an unreadable %s: %r", slug, key, value)
        return None


def _revision(site: dict[str, object]) -> str:
    """The first source's mapped commit, shortened to seven characters."""
    sources = site.get("sources")
    if isinstance(sources, list) and sources and isinstance(sources[0], dict):
        return str(sources[0].get("atlas") or "")[:7]
    return ""


@lru_cache(maxsize=32)
def _stories_in(path: str, modified: int) -> tuple[AtlasStory, ...]:
    """The stories of one published atlas file, read once per version of the file.

    Args:
        path: The atlas file.
        modified: Its modification time, so a new publish is read again.
    """
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    raw = data.get("stories") if isinstance(data, dict) else None
    if not isinstance(raw, list):
        return ()
    found: list[AtlasStory] = []
    for story in raw:
        if not isinstance(story, dict):
            continue
        story_id, name, summary = story.get("id"), story.get("name"), story.get("summary")
        if isinstance(story_id, str) and story_id and isinstance(name, str) and name:
            found.append(AtlasStory(id=story_id, name=name, summary=summary if isinstance(summary, str) else ""))
    return tuple(found)


def _stories(site_path: str, site: dict[str, object]) -> tuple[AtlasStory, ...]:
    """The stories of the atlas ``site.json`` names, which must sit inside the atlas's own folder."""
    name = site.get("atlas")
    if not isinstance(name, str) or not name:
        return ()
    folder = Path(site_path).resolve().parent
    atlas = (folder / name).resolve()
    if not atlas.is_relative_to(folder) or not atlas.is_file():
        return ()
    return _stories_in(str(atlas), atlas.stat().st_mtime_ns)


class _ViewerAssets(HTMLParser):
    """Collect what a viewer page loads up front: module scripts, module preloads and stylesheets."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Note the address of a ``<script src>`` or a ``<link>`` that is a stylesheet or module preload."""
        values = dict(attrs)
        if tag == "script":
            address = values.get("src")
        elif tag == "link" and (values.get("rel") or "").lower() in ("stylesheet", "modulepreload"):
            address = values.get("href")
        else:
            return
        if address and address not in self.found:
            self.found.append(address)


@lru_cache(maxsize=4)
def _viewer_preload(index_path: str, modified: int, viewer_url: str) -> tuple[tuple[str, int], ...]:
    """The files a viewer page loads up front, as ``(url, bytes)``, read once per version of the page.

    Args:
        index_path: The viewer's ``index.html`` on disk.
        modified: Its modification time, so a new viewer is read again.
        viewer_url: The URL the page is served at; the files' own addresses are resolved against it, as the
            browser will resolve them.
    """
    try:
        parser = _ViewerAssets()
        parser.feed(Path(index_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    folder = Path(index_path).parent.resolve()
    page = urlsplit(viewer_url).path
    found: list[tuple[str, int]] = []
    for address in parser.found:
        parts = urlsplit(address)
        if parts.scheme or parts.netloc or not parts.path:
            continue
        local = (folder / parts.path).resolve()
        if not local.is_relative_to(folder) or not local.is_file():
            continue
        found.append((urljoin(page, parts.path), local.stat().st_size))
    return tuple(found)


def _data_bytes(site_path: str, site: dict[str, object]) -> int:
    """Size of ``site.json`` and of the data files it names inside the atlas's folder, uncompressed."""
    folder = Path(site_path).resolve().parent
    total = Path(site_path).stat().st_size
    for key in ("atlas", "overlay", "vocab"):
        name = site.get(key)
        if not isinstance(name, str) or not name:
            continue
        data = (folder / name).resolve()
        if data.is_relative_to(folder) and data.is_file():
            total += data.stat().st_size
    return total


def find_atlas(slug: str) -> PublishedAtlas | None:
    """Return the published atlas for ``slug``, or ``None`` if it or the shared viewer is missing.

    Args:
        slug: Folder name under ``ATLAS_STATIC_DIR`` (``atlases`` by default).
    """
    if not slug or "/" in slug or "\\" in slug or slug.startswith((".", "_")):
        return None
    prefix = getattr(settings, "ATLAS_STATIC_DIR", "atlases")
    viewer_dir = getattr(settings, "ATLAS_VIEWER_DIR", "_viewer")
    site_path = finders.find(f"{prefix}/{slug}/site.json")
    index_path = finders.find(f"{prefix}/{viewer_dir}/index.html")
    if not site_path or not index_path:
        return None
    site = _read_site(str(site_path))
    poster = next(
        (f"{prefix}/{slug}{ext}" for ext in POSTER_EXTENSIONS if finders.find(f"{prefix}/{slug}{ext}")), ""
    )
    # Both go through static(), so in production they carry content hashes and a new publish is never
    # read from a cache. The atlas files site.json names carry their own hashes (scripts/atlas.py).
    viewer = static(f"{prefix}/{viewer_dir}/index.html")
    site_query = f"site={quote(static(f'{prefix}/{slug}/site.json'), safe='/')}"
    # The site's own look for the viewer's panels and buttons; the viewer keeps its own look without it.
    ui_css = getattr(settings, "ATLAS_UI_CSS", "")
    if ui_css:
        site_query += f"&ui={quote(static(ui_css), safe='/')}"
    stories = _stories(str(site_path), site)
    preload = _viewer_preload(str(index_path), Path(index_path).stat().st_mtime_ns, viewer)
    return PublishedAtlas(
        slug=slug,
        url=f"{viewer}?{site_query}",
        embed_url=f"{viewer}?embed=1&full=0{'&stories=page' if stories else ''}&{site_query}",
        poster_url=static(poster) if poster else "",
        poster_path=poster,
        title=str(site.get("title") or slug),
        published_at=_when(site, "published_at", slug),
        mapped_at=_when(site, "generated_at", slug),
        revision=_revision(site),
        stories=stories,
        preload=preload,
        data_bytes=_data_bytes(str(site_path), site),
    )
#endregion
