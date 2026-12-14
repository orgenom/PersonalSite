"""Tests for the project and post pages built from content files."""

from __future__ import annotations

from django.test import TestCase
from django.urls import reverse

from .content_helpers import TemporaryContent


class ProjectPageTests(TestCase):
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
        self.assertContains(response, "projects</a>/demo")
        self.assertContains(response, "<span>Python · Django</span>")
        self.assertContains(response, "<span>2025</span>")
        self.assertContains(response, '<dt class="readme__label">problem</dt>', html=True)
        self.assertContains(response, "<strong>works</strong>")
        self.assertContains(response, "Intro paragraph.")
        self.assertContains(response, 'href="https://github.com/x/demo"')
        self.assertContains(response, 'data-hotkey="Escape"')
        self.assertContains(response, "~/projects/demo")

    def test_aside_sections_render_in_the_side_column(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\naside = ["figure"]', "## Build\n\nB.\n\n## Figure\n\nSide text.")
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        html = response.content.decode()
        self.assertContains(response, 'class="side-section side-section--figure"')
        self.assertNotContains(response, "readme__row--figure")
        self.assertGreater(html.index("Side text."), html.index('class="project__side"'))

    def test_wide_sections_render_after_the_body(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\nwide = ["figure"]', "## Build\n\nB.\n\n## Figure\n\nWide text.")
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        html = response.content.decode()
        self.assertContains(response, 'class="block wide-section wide-section--figure"')
        self.assertNotContains(response, "readme__row--figure")
        self.assertGreater(html.index("Wide text."), html.index('class="project__body"'))

    def test_links_become_buttons_then_chips(self) -> None:
        links = ", ".join(f'{{ label = "l{i}", url = "https://x/{i}" }}' for i in range(5))
        with TemporaryContent() as content:
            content.write("projects", "demo.md", f'title = "Demo"\nlinks = [{links}]\nlive_url = "https://ignored"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, 'class="button cut"', count=1 + 1)  # the resume button, then the first link
        self.assertContains(response, "button--outline", count=2)
        self.assertContains(response, 'class="chip"', count=2)
        self.assertNotContains(response, "https://ignored")

    def test_parts_tagline_private_and_video_banner(self) -> None:
        with TemporaryContent() as content:
            content.write(
                "projects", "demo.md",
                'title = "Demo"\ntagline = "Short line."\nprivate = true\nupdated = 2026-12-11\n'
                'banner = "projects/demo/banner.mp4"\nparts = [{ name = "api", about = "FastAPI" }]',
            )
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, "Short line.")
        self.assertContains(response, "ls demo/")
        self.assertContains(response, "<dt>api</dt>", html=True)
        self.assertContains(response, "source private")
        self.assertContains(response, 'datetime="2026-12-11"')
        self.assertContains(response, "<video")

    def test_list_pins_one_and_puts_lab_last(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "big.md", 'title = "Big"\npinned = true\ntagline = "The big one."')
            content.write("projects", "row.md", 'title = "Row"')
            content.write("projects", "tiny.md", 'title = "Tiny"\ntier = "lab"')
            response = self.client.get(reverse("core:project-list"))
        html = response.content.decode()
        self.assertContains(response, 'class="spotlight spotlight--', count=1)
        self.assertContains(response, "The big one.")
        self.assertContains(response, "ls projects/lab/")
        self.assertLess(html.index("spotlight__name"), html.index("/projects/row/"))
        self.assertLess(html.index("/projects/row/"), html.index("/projects/tiny/"))

    def test_bad_showcase_fields_are_reported(self) -> None:
        from core.content import ContentError
        cases = ('tier = "big"', 'links = ["x"]', 'links = [{ label = "x" }]', 'banner = "atlas"', 'updated = "soon"')
        for front in cases:
            with self.subTest(front=front), TemporaryContent() as content:
                content.write("projects", "demo.md", f'title = "Demo"\n{front}')
                with self.assertRaises(ContentError):
                    self.client.get(reverse("core:project-list"))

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


class PostPageTests(TestCase):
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
