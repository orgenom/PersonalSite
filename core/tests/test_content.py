"""Tests for the Markdown content layer in core/content/."""

from __future__ import annotations

import datetime as dt

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from core.content import ContentError, ContentStore, Post, Project, clear_cache, get_store
from core.content.frontmatter import split_front_matter
from core.content.render import render_markdown, split_sections

from .content_helpers import TemporaryContent


class FrontMatterTests(SimpleTestCase):
    #region Front matter
    def test_parses_toml_between_plus_lines(self) -> None:
        meta, body = split_front_matter('+++\ntitle = "Hi"\ndate = 2026-01-02\n+++\n\nBody text\n')
        self.assertEqual(meta, {"title": "Hi", "date": dt.date(2026, 1, 2)})
        self.assertEqual(body.strip(), "Body text")

    def test_file_without_front_matter_is_all_body(self) -> None:
        self.assertEqual(split_front_matter("# Just markdown"), ({}, "# Just markdown"))

    def test_invalid_toml_names_the_file(self) -> None:
        with self.assertRaisesMessage(ContentError, "bad.md: invalid front matter"):
            split_front_matter("+++\ntitle = \n+++\n", source="bad.md")
    #endregion


class SectionTests(SimpleTestCase):
    #region Sections
    def test_splits_on_level_two_headings_outside_code(self) -> None:
        intro, sections = split_sections(
            "Intro line.\n\n## Problem\n\nHard thing.\n\n```\n## not a heading\n```\n\n## Result\n\nDone."
        )
        self.assertIn("Intro line.", intro)
        self.assertEqual([s.key for s in sections], ["problem", "result"])
        self.assertIn("not a heading", sections[0].html)
        self.assertIn("Done.", sections[1].html)
    #endregion


class ContentStoreTests(SimpleTestCase):
    #region Loading
    def test_loads_posts_newest_first_with_slug_from_filename(self) -> None:
        with TemporaryContent() as content:
            content.write("posts", "2026-01-01-old.md", 'title = "Old"\ndate = 2026-01-01')
            content.write("posts", "2026-03-01-new.md", 'title = "New"\ndate = 2026-03-01\ntags = ["Django"]')
            posts = get_store().all("posts")
        self.assertEqual([p.slug for p in posts], ["new", "old"])
        self.assertIsInstance(posts[0], Post)
        self.assertEqual(posts[0].tags, ("django",))

    def test_projects_sort_by_order_then_title(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "b.md", 'title = "Beta"')
            content.write("projects", "a.md", 'title = "Alpha"\norder = 200')
            content.write("projects", "c.md", 'title = "Gamma"\norder = 1\nstack = "Python, Django"')
            projects = get_store().all("projects")
        self.assertEqual([p.title for p in projects], ["Gamma", "Beta", "Alpha"])
        self.assertIsInstance(projects[0], Project)
        self.assertEqual(projects[0].stack, ("Python", "Django"))
        self.assertEqual(projects[0].stack_csv, "Python,Django")

    def test_drafts_hidden_unless_enabled(self) -> None:
        for include, expected in ((False, []), (True, ["wip"])):
            with TemporaryContent(include_drafts=include) as content:
                content.write("posts", "wip.md", 'title = "WIP"\ndate = 2026-01-01\ndraft = true')
                self.assertEqual([p.slug for p in get_store().all("posts")], expected)

    def test_renders_markdown_and_highlights_code(self) -> None:
        with TemporaryContent() as content:
            content.write("posts", "x.md", 'title = "X"\ndate = 2026-01-01', "Some *text*.\n\n```python\nx = 1\n```")
            post = get_store().get("posts", "x")
        assert post is not None
        self.assertIn("<em>text</em>", post.html)
        self.assertIn('class="highlight"', post.html)
        self.assertEqual(post.reading_minutes, 1)

    def test_neighbours_and_tags(self) -> None:
        with TemporaryContent() as content:
            for day, tag in ((1, "a"), (2, "b"), (3, "a")):
                content.write("posts", f"p{day}.md", f'title = "P{day}"\ndate = 2026-01-0{day}\ntags = ["{tag}"]')
            store = get_store()
            self.assertEqual(store.tags("posts"), ["a", "b"])
            newer, older = store.neighbours("posts", "p2")
        self.assertEqual((newer.slug, older.slug), ("p3", "p1"))
    #endregion

    #region Validation
    def test_missing_required_field(self) -> None:
        with TemporaryContent() as content:
            content.write("posts", "x.md", 'title = "No date"')
            with self.assertRaisesMessage(ContentError, "missing date"):
                get_store()

    def test_unknown_field_is_reported(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "x.md", 'title = "X"\nrepo = "typo"')
            with self.assertRaisesMessage(ContentError, "unknown field(s) repo"):
                get_store()

    def test_wrong_type_is_reported(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "x.md", 'title = "X"\nyear = "2024"')
            with self.assertRaisesMessage(ContentError, "'year' must be a whole number"):
                get_store()

    def test_aside_moves_sections_to_the_side(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "x.md", 'title = "X"\naside = ["figure"]', "## Build\n\nB.\n\n## Figure\n\nF.")
            project = get_store().all("projects")[0]
        self.assertEqual([s.key for s in project.main_sections], ["build"])
        self.assertEqual([s.key for s in project.aside_sections], ["figure"])

    def test_aside_naming_a_missing_section_is_reported(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "x.md", 'title = "X"\naside = ["figur"]', "## Figure\n\nF.")
            with self.assertRaisesMessage(ContentError, "'aside' names no such section: figur"):
                get_store()

    def test_wide_sections_leave_the_write_up(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "x.md", 'title = "X"\nwide = ["figure"]', "## Build\n\nB.\n\n## Figure\n\nF.")
            project = get_store().all("projects")[0]
        self.assertEqual([s.key for s in project.main_sections], ["build"])
        self.assertEqual([s.key for s in project.wide_sections], ["figure"])

    def test_section_in_both_aside_and_wide_is_reported(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "x.md", 'title = "X"\naside = ["f"]\nwide = ["f"]', "## F\n\nF.")
            with self.assertRaisesMessage(ContentError, "in both 'aside' and 'wide': f"):
                get_store()

    def test_static_links_in_markdown_become_static_urls(self) -> None:
        html = render_markdown('<img src="static:projects/x/fig.svg" alt="">\n\n[a](static:a.pdf)')
        self.assertIn(f'src="{settings.STATIC_URL}projects/x/fig.svg"', html)
        self.assertIn(f'href="{settings.STATIC_URL}a.pdf"', html)

    def test_duplicate_slug_is_reported(self) -> None:
        with TemporaryContent() as content:
            content.write("posts", "2026-01-01-same.md", 'title = "A"\ndate = 2026-01-01')
            content.write("posts", "2026-02-01-same.md", 'title = "B"\ndate = 2026-02-01')
            with self.assertRaisesMessage(ContentError, "slug 'same' is also used by"):
                get_store()
    #endregion

    #region Caching
    def test_store_is_cached_when_enabled(self) -> None:
        with TemporaryContent() as content, override_settings(CONTENT_CACHE=True):
            clear_cache()
            self.assertIs(get_store(), get_store())
            content.write("posts", "late.md", 'title = "Late"\ndate = 2026-01-01')
            self.assertEqual(get_store().all("posts"), [])
    #endregion


class RepositoryContentTests(SimpleTestCase):
    #region Repo content
    def test_repository_content_loads(self) -> None:
        """Every file under content/ parses, drafts included, so a bad commit fails the tests."""
        store = ContentStore(settings.BASE_DIR / "content", include_drafts=True)
        self.assertIsNotNone(store.get("projects", "jasper-link"))

    def test_home_lists_projects_from_files(self) -> None:
        with TemporaryContent() as content:
            content.write(
                "projects", "demo.md",
                'title = "Demo Project"\nsummary = "Shows up"\nrepo_url = "https://github.com/x/demo"',
            )
            content.write("projects", "hidden.md", 'title = "Hidden"\nfeatured = false')
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, "demo<span")
        self.assertContains(response, 'href="/projects/demo/"')
        self.assertNotContains(response, "Hidden")

    def test_profile_links_are_buttons_like_project_links(self) -> None:
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, 'class="links project-links"')
        self.assertContains(response, 'class="button cut" href="https://github.com/orgenom"')
        self.assertContains(response, 'class="button cut button--outline"', count=2)
    #endregion
