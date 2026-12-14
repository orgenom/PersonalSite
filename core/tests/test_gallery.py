"""Tests for project screenshots found in static/projects/<slug>/shots/."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

from core.gallery import PREVIEW_COUNT, caption_for, find_gallery

from .content_helpers import TemporaryContent


class GalleryTests(TestCase):
    def setUp(self) -> None:
        self.static = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.static, ignore_errors=True)
        override = override_settings(STATICFILES_DIRS=[self.static])
        override.enable()
        self.addCleanup(override.disable)

    def add_shots(self, slug: str, names: list[str]) -> None:
        folder = self.static / "projects" / slug / "shots"
        folder.mkdir(parents=True)
        for name in names:
            (folder / name).write_bytes(b"x")

    #region Finding shots
    def test_caption_from_file_name(self) -> None:
        self.assertEqual(caption_for(Path("02-match_stats.png")), "Match stats")
        self.assertEqual(caption_for(Path("library.webp")), "Library")

    def test_shots_in_name_order_and_only_media(self) -> None:
        self.add_shots("demo", ["02-b.png", "01-a.jpg", "notes.txt", ".hidden.png", "03-clip.mp4"])
        gallery = find_gallery("demo")
        self.assertEqual([shot.caption for shot in gallery.shots], ["A", "B", "Clip"])
        self.assertTrue(gallery.shots[2].is_video)
        self.assertEqual(gallery.more, 0)

    def test_no_folder_and_bad_slugs_give_nothing(self) -> None:
        for slug in ("missing", "", "../x", ".hidden"):
            self.assertEqual(find_gallery(slug).shots, (), slug)
    #endregion

    #region Pages
    def test_page_previews_and_links_to_the_rest(self) -> None:
        self.add_shots("demo", [f"{i:02d}-shot.png" for i in range(PREVIEW_COUNT + 3)])
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"')
            detail = self.client.get(reverse("core:project-detail", args=["demo"]))
            shots = self.client.get(reverse("core:project-shots", args=["demo"]))
        self.assertContains(detail, "data-shot=", count=PREVIEW_COUNT)
        self.assertContains(detail, "+3")
        self.assertContains(detail, reverse("core:project-shots", args=["demo"]))
        self.assertContains(detail, 'id="gallery-data"')
        self.assertContains(detail, "core/js/gallery.js")
        self.assertContains(shots, "data-shot=", count=PREVIEW_COUNT + 3)

    def test_shots_page_is_404_without_shots(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"')
            response = self.client.get(reverse("core:project-shots", args=["demo"]))
        self.assertEqual(response.status_code, 404)
    #endregion
