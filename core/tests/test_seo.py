"""Tests for search and sharing metadata: page tags, link-preview cards, sitemap, robots, feed and icons."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.content.render import describe
from core.seo import absolute_url, social_card_path

from .content_helpers import TemporaryContent

PROJECT = 'title = "Demo"\nsummary = "A demo project."\nupdated = 2026-12-01'
POST = 'title = "Hello <world>"\nsummary = "First post."\ndate = 2026-12-02\ntags = ["meta"]'


#region Helpers
class DescribeTests(SimpleTestCase):
    def test_adds_whole_sentences_while_they_fit(self) -> None:
        text = describe("Short summary.", "First sentence here. " + "Second sentence is long. " * 10, limit=50)
        self.assertEqual(text, "Short summary. First sentence here.")

    def test_cuts_a_first_sentence_that_is_too_long_at_a_word(self) -> None:
        text = describe("word " * 50, limit=30)
        self.assertLessEqual(len(text), 30)
        self.assertTrue(text.endswith("word…"))

    def test_collapses_whitespace_and_skips_empty_parts(self) -> None:
        self.assertEqual(describe("", "  One.\n\n Two.  "), "One. Two.")


class UrlTests(SimpleTestCase):
    @override_settings(SITE_URL="https://example.com")
    def test_absolute_url_uses_the_public_site(self) -> None:
        self.assertEqual(absolute_url("/projects/"), "https://example.com/projects/")
        self.assertEqual(absolute_url("https://cdn.example/x.jpg"), "https://cdn.example/x.jpg")

    def test_card_falls_back_to_the_default(self) -> None:
        self.assertEqual(social_card_path("projects/no-such-project"), "cards/default.jpg")
        self.assertEqual(social_card_path(), "cards/default.jpg")
#endregion


#region Page tags
@override_settings(SITE_URL="https://example.com")
class PageMetaTests(TestCase):
    def setUp(self) -> None:
        self.static = Path(tempfile.mkdtemp())
        (self.static / "cards" / "projects").mkdir(parents=True)
        (self.static / "cards" / "projects" / "demo.jpg").write_bytes(b"jpg")
        self.override = override_settings(STATICFILES_DIRS=[*settings.STATICFILES_DIRS, self.static])
        self.override.enable()

    def tearDown(self) -> None:
        self.override.disable()
        shutil.rmtree(self.static, ignore_errors=True)

    def test_project_page_has_title_description_canonical_and_its_card(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", PROJECT, "## problem\n\nIt was *hard*. More text follows.")
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, f"<title>Demo · {settings.SITE_NAME}</title>", html=True)
        self.assertContains(response, '<meta name="description" content="A demo project. It was hard. More text follows.">')
        self.assertContains(response, '<link rel="canonical" href="https://example.com/projects/demo/">')
        self.assertContains(response, '<meta property="og:title" content="Demo">')
        self.assertContains(response, 'content="https://example.com/static/cards/projects/demo.jpg"')
        self.assertContains(response, '<meta name="twitter:card" content="summary_large_image">')

    def test_explicit_description_wins(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", PROJECT + '\ndescription = "Written for search."', "Lead.")
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, '<meta name="description" content="Written for search.">')

    def test_home_page_uses_the_home_title_default_card_and_website_data(self) -> None:
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, f"<title>{settings.SITE_HOME_TITLE}</title>", html=True)
        self.assertContains(response, 'content="https://example.com/static/cards/default.jpg"')
        self.assertContains(response, '"@type": "WebSite"')
        self.assertContains(response, 'rel="icon"', count=2)
        self.assertContains(response, 'rel="manifest"')
        self.assertContains(response, f'<meta name="description" content="{settings.SITE_DESCRIPTION}">')

    @override_settings(SITE_TAGLINE="")
    def test_home_page_without_a_tagline_shows_none(self) -> None:
        self.assertNotContains(self.client.get(reverse("core:home")), "hero__tagline")

    @override_settings(SITE_TAGLINE="A line.")
    def test_home_page_shows_a_tagline_when_set(self) -> None:
        self.assertContains(self.client.get(reverse("core:home")), '<p class="hero__tagline">A line.</p>', html=True)

    def test_post_page_is_an_article_with_escaped_structured_data(self) -> None:
        with TemporaryContent() as content:
            content.write("posts", "2026-12-02-hello.md", POST, "Body.")
            response = self.client.get(reverse("core:post-detail", args=["hello"]))
        self.assertContains(response, '<meta property="og:type" content="article">')
        self.assertContains(response, '<meta property="article:published_time" content="2026-12-02">')
        self.assertContains(response, '"headline": "Hello \\u003cworld\\u003e"')
        self.assertNotContains(response, '"Hello <world>"')

    def test_missing_page_is_a_noindexed_404(self) -> None:
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, '<meta name="robots" content="noindex">', status_code=404)
        self.assertNotContains(response, 'rel="canonical"', status_code=404)
#endregion


#region Crawler files, icons and feed
@override_settings(SITE_URL="https://example.com")
class CrawlerFileTests(TestCase):
    def test_robots_points_at_the_sitemap_and_keeps_the_admin_path_private(self) -> None:
        response = self.client.get("/robots.txt")
        self.assertEqual(response["Content-Type"], "text/plain; charset=utf-8")
        self.assertContains(response, "Sitemap: https://example.com/sitemap.xml")
        self.assertNotContains(response, settings.ADMIN_PATH)

    def test_sitemap_lists_published_pages_only(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", PROJECT)
            content.write("projects", "wip.md", 'title = "WIP"\ndraft = true')
            content.write("posts", "2026-12-02-hello.md", POST)
            response = self.client.get("/sitemap.xml")
        self.assertContains(response, "<loc>https://example.com/projects/demo/</loc>")
        self.assertContains(response, "<lastmod>2026-12-01</lastmod>")
        self.assertContains(response, "<loc>https://example.com/posts/hello/</loc>")
        self.assertNotContains(response, "wip")

    def test_manifest_names_the_icons(self) -> None:
        response = self.client.get("/site.webmanifest")
        self.assertEqual(response["Content-Type"], "application/manifest+json")
        manifest = json.loads(response.content)
        self.assertEqual(manifest["name"], settings.SITE_NAME)
        self.assertEqual({icon["sizes"] for icon in manifest["icons"]}, {"192x192", "512x512"})

    def test_root_icons_redirect_to_the_static_files(self) -> None:
        self.assertRedirects(self.client.get("/favicon.ico"), "/static/core/icons/favicon.ico", fetch_redirect_response=False)
        self.assertRedirects(
            self.client.get("/apple-touch-icon.png"), "/static/core/icons/apple-touch-icon.png", fetch_redirect_response=False
        )

    def test_feed_has_published_posts_with_public_links(self) -> None:
        with TemporaryContent() as content:
            content.write("posts", "2026-12-02-hello.md", POST, "Body **text**.")
            response = self.client.get(reverse("core:post-feed"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="https://example.com/posts/hello/"')
        self.assertContains(response, "&lt;strong&gt;text&lt;/strong&gt;")
#endregion
