"""Template tags that write a page's search and sharing metadata (see ``core.seo``)."""

from __future__ import annotations

import datetime as dt
from typing import Any

from django import template
from django.conf import settings
from django.utils.safestring import SafeString

from .. import seo

register = template.Library()


@register.inclusion_tag("core/components/page_meta.html", takes_context=True)
def page_meta(
    context: template.Context,
    title: str = "",
    description: str = "",
    card: str = "",
    og_type: str = "website",
    published: dt.date | None = None,
    noindex: bool = False,
) -> dict[str, Any]:
    """Write ``<title>``, the meta description, canonical link, Open Graph and Twitter card tags.

    Usage::

        {% page_meta title=entry.title description=entry.summary card="projects/"|add:entry.slug %}

    Args:
        context: The page's context; its ``request`` gives the page's path.
        title: The page's own title; leave empty on the home page.
        description: Falls back to ``SITE_DESCRIPTION``.
        card: Link-preview image key, ``"<type>/<slug>"`` (see ``core.seo.social_card_path``).
        og_type: ``"website"`` or ``"article"``.
        published: A post's date.
        noindex: Keep the page out of search results.
    """
    request = context.get("request")
    path = request.path if request is not None else "/"
    meta = seo.build_page_meta(
        path=path,
        title=str(title),
        description=str(description),
        card=card,
        og_type=og_type,
        published=published,
        noindex=noindex,
    )
    return {"meta": meta, "site_name": settings.SITE_NAME, "card_size": settings.SOCIAL_CARD_SIZE}


@register.simple_tag
def person_json_ld() -> SafeString:
    """JSON-LD describing the site's author (about page)."""
    return seo.json_ld(seo.person_data())


@register.simple_tag
def website_json_ld() -> SafeString:
    """JSON-LD describing the site and its author (home page)."""
    return seo.json_ld(seo.website_data())


@register.simple_tag
def post_json_ld(post: Any) -> SafeString:
    """JSON-LD describing one post as a ``BlogPosting``."""
    return seo.json_ld(seo.post_data(post))
