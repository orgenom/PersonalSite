"""Tests for project screenshots found in static/projects/<slug>/shots/."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

from core.gallery import PREVIEW_COUNT, caption_for, find_gallery, find_photos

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


class HomePhotoTests(TestCase):
    """The photo reel beside the name on the home page, fed by every image in HOME_PHOTOS_DIR."""

    def setUp(self) -> None:
        self.static = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.static, ignore_errors=True)
        override = override_settings(STATICFILES_DIRS=[self.static], HOME_PHOTOS_DIR="photos", HOME_PHOTOS_SECONDS=4)
        override.enable()
        self.addCleanup(override.disable)

    def add_photos(self, names: list[str]) -> None:
        folder = self.static / "photos"
        folder.mkdir(parents=True, exist_ok=True)
        for name in names:
            (folder / name).write_bytes(b"x")

    def test_photos_in_name_order_and_only_images(self) -> None:
        self.add_photos(["02-beach.webp", "01-me-and-dad.jpg", "03-clip.mp4", "notes.txt", ".hidden.png"])
        (self.static / "photos" / "_sized").mkdir()
        self.assertEqual([photo.caption for photo in find_photos()], ["Me and dad", "Beach"])

    def test_no_folder_gives_no_reel(self) -> None:
        response = self.client.get(reverse("core:home"))
        self.assertEqual(find_photos(), ())
        self.assertNotContains(response, "data-reel")
        self.assertNotContains(response, "core/js/reel.js")

    def test_one_photo_shows_without_controls_or_script(self) -> None:
        self.add_photos(["01-me.jpg"])
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "hero--photos")
        self.assertContains(response, "data-reel-slide", count=1)
        self.assertNotContains(response, "data-reel-next")
        self.assertNotContains(response, "core/js/reel.js")

    def test_several_photos_make_a_reel(self) -> None:
        self.add_photos(["01-me.jpg", "02-beach.png", "03-team.webp"])
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, 'data-reel-seconds="4"')
        self.assertContains(response, "data-reel-slide", count=3)
        self.assertContains(response, 'class="reel__slide is-current"', count=1)
        self.assertContains(response, 'data-caption="Beach" style="--reel-index: 1" aria-hidden="true"')
        self.assertContains(response, 'data-caption="Team" style="--reel-index: 2" aria-hidden="true"')
        self.assertContains(response, "1/3")
        self.assertContains(response, 'alt="Beach" class="reel__image" loading="lazy"')
        self.assertContains(response, 'alt="Me" class="reel__image">')
        self.assertContains(response, "core/js/reel.js")

    def test_style_setting_picks_the_look(self) -> None:
        self.add_photos(["01-me.jpg", "02-beach.png"])
        with override_settings(HOME_PHOTOS_STYLE="filmstrip"):
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, "reel reel--filmstrip")
        self.assertContains(response, "data-reel-goto=", count=2)
        with override_settings(HOME_PHOTOS_STYLE="orbit"):
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, 'class="reel__ring"')
        self.assertNotContains(response, "data-reel-goto=")
        with override_settings(HOME_PHOTOS_STYLE="peek"):
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, "hero--reel-peek")
        self.assertContains(response, 'class="reel__dots"')
        self.assertContains(response, 'data-reel-goto=', count=2)
        self.assertContains(response, "reel__arrow--next")
