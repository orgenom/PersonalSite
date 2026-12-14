"""Search and sharing metadata: what a page tells search engines and link previews about itself.

Pages describe themselves with ``{% page_meta %}`` (``core/templatetags/seo.py``), which builds a
``PageMeta`` here. The sitemap is a list of providers (``SITEMAP_SECTIONS``), each yielding ``SitemapEntry``
rows, so a new kind of page adds one function instead of editing the sitemap view.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.urls import reverse
from django.utils.safestring import SafeString, mark_safe

from .content import Post, Project, get_store
from .gallery import find_gallery

#region URLs

def absolute_url(path: str) -> str:
    """``path`` (a site path such as ``/projects/`` or a static URL) on the public ``SITE_URL``.

    Already absolute URLs are returned unchanged, so a static URL served from a CDN stays as it is.
    """
    if path.startswith(("http://", "https://")):
        return path
    return f"{settings.SITE_URL}/{path.lstrip('/')}"


def social_card_path(card: str = "") -> str:
    """Static path of a page's link-preview image, falling back to the site's default card.

    Args:
        card: ``"<type>/<slug>"``, e.g. ``"projects/opinonion"``; empty for the default card.

    Returns:
        A path for ``static()``, e.g. ``"cards/projects/opinonion.jpg"``.
    """
    folder = settings.SOCIAL_CARD_DIR
    if card:
        candidate = f"{folder}/{card}.jpg"
        if finders.find(candidate):
            return candidate
    return f"{folder}/default.jpg"
#endregion


#region Page metadata
@dataclass(frozen=True, slots=True)
class PageMeta:
    """Everything a page's ``<head>`` says about it, ready for ``components/page_meta.html``.

    Attributes:
        title: The browser title, already joined with the site name.
        share_title: The title link previews show (no site name: the preview shows the site separately).
        description: One or two sentences for search results and previews.
        canonical: Absolute URL of the page, without query string.
        image: Absolute URL of the link-preview image.
        image_alt: What the preview image shows, for screen readers.
        og_type: ``"website"``, or ``"article"`` for a post.
        published: A post's publication date.
        noindex: Ask search engines to leave the page out (error pages, filtered lists).
    """

    title: str
    share_title: str
    description: str
    canonical: str
    image: str
    image_alt: str
    og_type: str = "website"
    published: dt.date | None = None
    noindex: bool = False


def build_page_meta(
    *,
    path: str,
    title: str = "",
    description: str = "",
    card: str = "",
    og_type: str = "website",
    published: dt.date | None = None,
    noindex: bool = False,
) -> PageMeta:
    """Fill in a page's metadata from what it knows, with the site's defaults for the rest.

    Args:
        path: The page's path, e.g. ``request.path``.
        title: The page's own title, e.g. ``"Opinonion"``; empty on the home page.
        description: Falls back to ``SITE_DESCRIPTION``.
        card: Link-preview image key (see ``social_card_path``).
        og_type: Open Graph type.
        published: Publication date, for articles.
        noindex: See ``PageMeta.noindex``.
    """
    site_name = settings.SITE_NAME
    full_title = f"{title} · {site_name}" if title else settings.SITE_HOME_TITLE
    share_title = title or settings.SITE_HOME_TITLE
    return PageMeta(
        title=full_title,
        share_title=share_title,
        description=" ".join((description or settings.SITE_DESCRIPTION).split()),
        canonical=absolute_url(path),
        image=absolute_url(static(social_card_path(card))),
        image_alt=share_title,
        og_type=og_type,
        published=published,
        noindex=noindex,
    )
#endregion


#region Structured data
def json_ld(data: dict[str, Any]) -> SafeString:
    """``data`` as a JSON-LD ``<script>`` block, with ``<``, ``>`` and ``&`` escaped so text can't close it."""
    text = json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False)
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return mark_safe(f'<script type="application/ld+json">{text}</script>')


def person_data() -> dict[str, Any]:
    """schema.org ``Person`` for ``SITE_AUTHOR``."""
    author = settings.SITE_AUTHOR
    return {
        "@type": "Person",
        "name": author["name"],
        "url": absolute_url("/"),
        "jobTitle": author.get("job_title", ""),
        "sameAs": list(author.get("same_as", [])),
    }


def website_data() -> dict[str, Any]:
    """schema.org ``WebSite`` with its author, for the home page."""
    return {"@type": "WebSite", "name": settings.SITE_NAME, "url": absolute_url("/"), "author": person_data()}


def post_data(post: Post) -> dict[str, Any]:
    """schema.org ``BlogPosting`` for one post."""
    url = absolute_url(reverse("core:post-detail", args=[post.slug]))
    return {
        "@type": "BlogPosting",
        "headline": post.title,
        "description": post.summary,
        "datePublished": post.date.isoformat(),
        "url": url,
        "mainEntityOfPage": url,
        "image": absolute_url(static(social_card_path(f"posts/{post.slug}"))),
        "keywords": ", ".join(post.tags),
        "author": person_data(),
    }
#endregion


#region Sitemap
@dataclass(frozen=True, slots=True)
class SitemapEntry:
    """One ``<url>`` in sitemap.xml.

    Attributes:
        path: Site path, e.g. ``/projects/opinonion/``.
        lastmod: When the page last changed, if known.
    """

    path: str
    lastmod: dt.date | None = None

    @property
    def loc(self) -> str:
        """Absolute URL of the page."""
        return absolute_url(self.path)


def _static_pages() -> Iterator[SitemapEntry]:
    """The fixed pages: home, the lists, about, the resume and the Recent Log."""
    for name in ("core:home", "core:project-list", "core:post-list", "core:about", "core:resume", "core:log"):
        yield SitemapEntry(reverse(name))


def _projects() -> Iterator[SitemapEntry]:
    """Every published project, and its screenshots page when it has more than the page previews."""
    projects: Iterable[Project] = get_store().all("projects")  # type: ignore[assignment]
    for project in projects:
        yield SitemapEntry(reverse("core:project-detail", args=[project.slug]), project.updated)
        if find_gallery(project.slug).shots:
            yield SitemapEntry(reverse("core:project-shots", args=[project.slug]), project.updated)


def _posts() -> Iterator[SitemapEntry]:
    """Every published post."""
    posts: Iterable[Post] = get_store().all("posts")  # type: ignore[assignment]
    for post in posts:
        yield SitemapEntry(reverse("core:post-detail", args=[post.slug]), post.date)


# Each section yields the pages it knows about; add a function here for a new kind of page.
SITEMAP_SECTIONS: list[Callable[[], Iterable[SitemapEntry]]] = [_static_pages, _projects, _posts]


def sitemap_entries() -> list[SitemapEntry]:
    """Every page the sitemap lists, in section order, without duplicates."""
    seen: set[str] = set()
    entries: list[SitemapEntry] = []
    for section in SITEMAP_SECTIONS:
        for entry in section():
            if entry.path not in seen:
                seen.add(entry.path)
                entries.append(entry)
    return entries
#endregion
