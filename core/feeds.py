"""The posts feed (Atom), for feed readers: ``/posts/feed.xml``."""

from __future__ import annotations

import datetime as dt

from django.conf import settings
from django.contrib.syndication.views import Feed
from django.urls import reverse
from django.utils.feedgenerator import Atom1Feed

from .content import Post, get_store
from .seo import absolute_url

#region Feed

class PostFeed(Feed):
    """The newest posts, each with its full text.

    Links are built on ``SITE_URL`` rather than the request's host, so the feed names the public site even
    behind a proxy that talks plain HTTP to the app.
    """

    feed_type = Atom1Feed
    limit = 20

    def title(self) -> str:
        """Feed title, e.g. "Posts · Christian Monegro"."""
        return f"Posts · {settings.SITE_NAME}"

    def subtitle(self) -> str:
        """The site's description."""
        return settings.SITE_DESCRIPTION

    def link(self) -> str:
        """The posts list."""
        return absolute_url(reverse("core:post-list"))

    def feed_url(self) -> str:
        """The feed itself."""
        return absolute_url(reverse("core:post-feed"))

    def author_name(self) -> str:
        """The site's author."""
        return settings.SITE_AUTHOR["name"]

    def items(self) -> list[Post]:
        """Published posts, newest first."""
        return get_store().all("posts")[: self.limit]  # type: ignore[return-value]

    def item_title(self, item: Post) -> str:
        """The post's title."""
        return item.title

    def item_description(self, item: Post) -> str:
        """The post's full text as HTML."""
        return item.html

    def item_link(self, item: Post) -> str:
        """The post's page."""
        return absolute_url(reverse("core:post-detail", args=[item.slug]))

    def item_pubdate(self, item: Post) -> dt.datetime:
        """Midnight UTC on the post's date (feeds need a time)."""
        return dt.datetime.combine(item.date, dt.time(), tzinfo=dt.UTC)

    def item_categories(self, item: Post) -> tuple[str, ...]:
        """The post's tags."""
        return item.tags
#endregion
