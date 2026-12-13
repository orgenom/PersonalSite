"""Tests for finding published Code Atlas sites and the project page's atlas panel."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.atlas import find_atlas

from .content_helpers import TemporaryContent


class AtlasTests(TestCase):
    #region Setup
    def setUp(self) -> None:
        self.static = Path(tempfile.mkdtemp())
        folder = self.static / "atlases" / "demo"
        folder.mkdir(parents=True)
        (folder / "index.html").write_text("<!doctype html><title>viewer</title>", encoding="utf-8")
        (folder / "site.json").write_text(
            json.dumps({"title": "Demo Atlas", "published_at": "2026-12-13T03:49:13Z"}), encoding="utf-8"
        )
        self.override = override_settings(STATICFILES_DIRS=[self.static])
        self.override.enable()

    def tearDown(self) -> None:
        self.override.disable()
        shutil.rmtree(self.static, ignore_errors=True)
    #endregion

    #region Lookup
    def test_finds_published_site(self) -> None:
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(atlas.url, "/static/atlases/demo/index.html")
        self.assertEqual(atlas.title, "Demo Atlas")
        self.assertEqual(atlas.published_at.year, 2026)
        self.assertEqual(atlas.poster_url, "")

    def test_poster_is_picked_up(self) -> None:
        (self.static / "atlases" / "demo.jpg").write_bytes(b"\xff\xd8\xff")
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(atlas.poster_url, "/static/atlases/demo.jpg")

    def test_missing_or_unsafe_slugs(self) -> None:
        for slug in ("", "nope", "../demo", "demo/../demo"):
            self.assertIsNone(find_atlas(slug), slug)
    #endregion

    #region Project page
    def test_project_page_shows_click_to_load_panel(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, "atlas open demo")
        self.assertContains(response, 'href="/static/atlases/demo/index.html"', count=2)
        self.assertContains(response, 'data-hotkey="a"')
        self.assertContains(response, "core/js/atlas.js")
        self.assertNotContains(response, "<iframe")
        self.assertContains(response, "split--project")

    def test_project_without_published_atlas_has_no_panel(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "other.md", 'title = "Other"\natlas = "not-published"')
            response = self.client.get(reverse("core:project-detail", args=["other"]))
        self.assertNotContains(response, "data-atlas")
        self.assertNotContains(response, "core/js/atlas.js")
    #endregion


class RepositoryAtlasTests(SimpleTestCase):
    def test_code_atlas_site_is_committed(self) -> None:
        """The Code Atlas project names an atlas that exists under static/atlases/."""
        self.assertIsNotNone(find_atlas("code-atlas"))
