"""Tests for the project and post pages built from content files."""

from __future__ import annotations

from django.test import SimpleTestCase
from django.urls import reverse

from .content_helpers import TemporaryContent


class ProjectPageTests(SimpleTestCase):
    #region Projects
    def write_projects(self, content: TemporaryContent) -> None:
        content.write(
            "projects", "demo.md",
            'title = "Demo"\nsummary = "One line"\nyear = 2025\nstack = ["Python", "Django"]\n'
            'repo_url = "https://github.com/x/demo"',
            "Intro paragraph.\n\n## Problem\n\nIt was hard.\n\n## Result\n\nIt **works**.",
        )
        content.write("projects", "side.md", 'title = "Side"\nfeatured = false')
        content.write("projects", "wip.md", 'title = "WIP"\ndraft = true')

    def test_detail_lays_out_sections_as_rows(self) -> None:
        with TemporaryContent() as content:
            self.write_projects(content)
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1", count=1)
        self.assertContains(response, "projects</a>/demo/README.md")
        self.assertContains(response, "Python · Django · 2025")
        self.assertContains(response, '<dt class="readme__label">problem</dt>', html=True)
        self.assertContains(response, "<strong>works</strong>")
        self.assertContains(response, "Intro paragraph.")
        self.assertContains(response, 'href="https://github.com/x/demo"')
        self.assertContains(response, 'data-hotkey="Escape"')
        self.assertContains(response, "~/projects/demo")

    def test_list_includes_unfeatured_but_not_drafts(self) -> None:
        with TemporaryContent() as content:
            self.write_projects(content)
            response = self.client.get(reverse("core:project-list"))
        self.assertContains(response, reverse("core:project-detail", args=["side"]))
        self.assertNotContains(response, "wip/")

    def test_unknown_and_draft_projects_are_404(self) -> None:
        with TemporaryContent() as content:
            self.write_projects(content)
            for slug in ("nope", "wip"):
                response = self.client.get(reverse("core:project-detail", args=[slug]))
                self.assertEqual(response.status_code, 404, slug)

    def test_home_rows_link_to_project_pages(self) -> None:
        with TemporaryContent() as content:
            self.write_projects(content)
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, f'href="{reverse("core:project-detail", args=["demo"])}"')
        self.assertContains(response, "all 2 →")
    #endregion


class PostPageTests(SimpleTestCase):
    #region Posts
    def write_posts(self, content: TemporaryContent) -> None:
        content.write("posts", "2026-01-01-first.md", 'title = "First"\ndate = 2026-01-01\ntags = ["django"]')
        content.write(
            "posts", "2026-02-01-second.md",
            'title = "Second"\nsummary = "The second one"\ndate = 2026-02-01\ntags = ["python"]',
            "Hello.\n\n```python\nprint('hi')\n```",
        )
        content.write("posts", "2026-03-01-third.md", 'title = "Third"\ndate = 2026-03-01\ntags = ["django"]')

    def test_list_is_newest_first_with_tag_tabs(self) -> None:
        with TemporaryContent() as content:
            self.write_posts(content)
            body = self.client.get(reverse("core:post-list")).content.decode()
        self.assertLess(body.index("Third"), body.index("Second"))
        self.assertLess(body.index("Second"), body.index("First"))
        self.assertIn("?tag=django", body)
        self.assertIn("The second one", body)

    def test_tag_filter(self) -> None:
        with TemporaryContent() as content:
            self.write_posts(content)
            response = self.client.get(reverse("core:post-list"), {"tag": "python"})
        self.assertContains(response, "Second")
        self.assertNotContains(response, ">Third<")
        self.assertContains(response, 'aria-current="page">#python</a>')

    def test_detail_renders_body_meta_and_pager(self) -> None:
        with TemporaryContent() as content:
            self.write_posts(content)
            response = self.client.get(reverse("core:post-detail", args=["second"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "posts</a>/second.md")
        self.assertContains(response, "1 min read")
        self.assertContains(response, 'class="highlight"')
        self.assertContains(response, f'href="{reverse("core:post-detail", args=["first"])}" data-hotkey="n"')
        self.assertContains(response, f'href="{reverse("core:post-detail", args=["third"])}" data-hotkey="p"')
        self.assertContains(response, 'aria-current="page">posts</a>')

    def test_unknown_post_is_404(self) -> None:
        with TemporaryContent():
            response = self.client.get(reverse("core:post-detail", args=["missing"]))
        self.assertEqual(response.status_code, 404)

    def test_home_posts_link_to_post_pages(self) -> None:
        with TemporaryContent() as content:
            self.write_posts(content)
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, f'href="{reverse("core:post-detail", args=["third"])}"')
    #endregion
