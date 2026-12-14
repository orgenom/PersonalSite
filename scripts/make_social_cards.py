"""Make the link-preview images (Open Graph / Twitter cards) for the site, its projects and its posts.

Each card is a 1200 x 630 page drawn from ``core/templates/core/social/card.html`` with the site's own
stylesheet, fonts and starfield, then photographed with Chromium into ``static/cards/``:

    static/cards/default.jpg                  home and every page without its own card
    static/cards/projects/<slug>.jpg          one per project (its drawn title, summary, status and stack)
    static/cards/posts/<slug>.jpg             one per post (title, summary, date)

Pages find their card by name (``core.seo.social_card_path``), so a new project or post only needs this
script run again. Cards are kept in git and not made at deploy time: the server has no browser.

Usage (Playwright is only needed here, not by the site):
    pip install playwright && playwright install chromium
    python scripts/make_social_cards.py                    # every card
    python scripts/make_social_cards.py projects/praxis    # just these
    CARDS_CHROMIUM=/path/to/chromium python scripts/make_social_cards.py
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# Unhashed static URLs (the card page fetches the source files) without listing drafts.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "personal_site.settings")
os.environ.setdefault("DJANGO_DEBUG", "1")
os.environ.setdefault("DJANGO_CONTENT_DRAFTS", "0")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.staticfiles import finders  # noqa: E402
from django.template.loader import render_to_string  # noqa: E402

from core.content import Post, Project, get_store  # noqa: E402
from core.views import title_template  # noqa: E402

# region Configuration
TEMPLATE = "core/social/card.html"
ORIGIN = "http://card.local"  # Requests to it are answered from the static files; nothing is served.
OUT_DIR = ROOT / "static" / settings.SOCIAL_CARD_DIR
JPEG_QUALITY = 86
# endregion


# region Cards
@dataclass(frozen=True, slots=True)
class Card:
    """What one card shows.

    Attributes:
        key: Where it is saved and how pages find it: ``"default"`` or ``"<type>/<slug>"``.
        command: The prompt line at the top, e.g. ``"open projects/praxis"``.
        heading: Title text, used when there is no drawn ``banner``.
        banner: Template of a drawn (figlet) title to show instead of ``heading``.
        summary: One or two lines under the title.
        status: A project's status word, shown with its coloured dot.
        meta: Small print under the summary, e.g. the stack.
    """

    key: str
    command: str
    heading: str = ""
    banner: str = ""
    summary: str = ""
    status: str = ""
    meta: str = ""


def site_card() -> Iterator[Card]:
    """The default card: the drawn name, and the tagline when there is one."""
    yield Card(
        key="default",
        command="whoami",
        heading=settings.SITE_NAME,
        banner="core/components/name_banner.svg",
        summary=settings.SITE_TAGLINE,
    )


def project_cards() -> Iterator[Card]:
    """One card per published project."""
    projects: list[Project] = get_store().all("projects")  # type: ignore[assignment]
    for project in projects:
        yield Card(
            key=f"projects/{project.slug}",
            command=f"open projects/{project.slug}",
            heading=project.title,
            banner=title_template(project.slug),
            summary=project.summary,
            status=project.status,
            meta=" · ".join(project.stack[:5]),
        )


def post_cards() -> Iterator[Card]:
    """One card per published post."""
    posts: list[Post] = get_store().all("posts")  # type: ignore[assignment]
    for post in posts:
        details = [post.date.strftime("%b %-d, %Y"), f"{post.reading_minutes} min read"]
        details += [f"#{tag}" for tag in post.tags[:3]]
        yield Card(
            key=f"posts/{post.slug}",
            command=f"cat posts/{post.slug}.md",
            heading=post.title,
            summary=post.summary,
            meta=" · ".join(details),
        )


# Every kind of card; add a function here for a new kind of page.
CARD_SOURCES: list[Callable[[], Iterator[Card]]] = [site_card, project_cards, post_cards]
# endregion


# region Rendering
def render_card(card: Card) -> str:
    """The card's HTML page."""
    width, height = settings.SOCIAL_CARD_SIZE
    return render_to_string(
        TEMPLATE,
        {
            "width": width,
            "height": height,
            "site_host": urlparse(settings.SITE_URL).netloc,
            **{field: getattr(card, field) for field in Card.__slots__},
        },
    )


def photograph(cards: list[Card], out_dir: Path) -> None:
    """Render each card in Chromium and save it as ``<out_dir>/<key>.jpg``."""
    from playwright.sync_api import Route, sync_playwright

    pages: dict[str, str] = {}

    def answer(route: Route) -> None:
        """Serve the card pages and the static files they use; refuse anything else."""
        path = urlparse(route.request.url).path
        if path in pages:
            route.fulfill(body=pages[path], content_type="text/html; charset=utf-8")
            return
        found = path.startswith(settings.STATIC_URL) and finders.find(path.removeprefix(settings.STATIC_URL))
        if found:
            route.fulfill(path=found)
        else:
            route.abort()

    width, height = settings.SOCIAL_CARD_SIZE
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CARDS_CHROMIUM") or None)
        page = browser.new_page(viewport={"width": width, "height": height})
        page.route("**/*", answer)
        for card in cards:
            path = f"/{card.key}"
            pages[path] = render_card(card)
            page.goto(ORIGIN + path)
            page.evaluate("document.fonts.ready")
            target = out_dir / f"{card.key}.jpg"
            target.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(target), type="jpeg", quality=JPEG_QUALITY)
            shown = target.relative_to(ROOT) if target.is_relative_to(ROOT) else target
            print(f"wrote {shown} ({target.stat().st_size // 1024} KB)")
        browser.close()
# endregion


def main() -> None:
    """Make every card, or the ones named on the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("keys", nargs="*", help='cards to make, e.g. "default" or "projects/praxis" (default: all)')
    parser.add_argument("--out", type=Path, default=OUT_DIR, help="folder to write into (default: %(default)s)")
    args = parser.parse_args()
    cards = [card for source in CARD_SOURCES for card in source()]
    if args.keys:
        unknown = set(args.keys) - {card.key for card in cards}
        if unknown:
            parser.error(f"no such card: {', '.join(sorted(unknown))}")
        cards = [card for card in cards if card.key in args.keys]
    photograph(cards, args.out)


if __name__ == "__main__":
    main()
