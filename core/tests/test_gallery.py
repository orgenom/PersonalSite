"""Tests for project screenshots found in static/projects/<slug>/shots/."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

from core.gallery import (
    PREVIEW_COUNT,
    REEL_DEFAULTS,
    caption_for,
    find_gallery,
    find_photos,
    load_reel_settings,
    parse_reel_settings,
)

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
        self.reel_file = self.static / "photo_reel.json"
        override = override_settings(
            STATICFILES_DIRS=[self.static], HOME_PHOTOS_DIR="photos", HOME_PHOTOS_SETTINGS=self.reel_file
        )
        override.enable()
        self.addCleanup(override.disable)

    def add_photos(self, names: list[str]) -> None:
        folder = self.static / "photos"
        folder.mkdir(parents=True, exist_ok=True)
        for name in names:
            (folder / name).write_bytes(b"x")

    #region Finding photos
    def test_photos_in_name_order_and_only_images(self) -> None:
        self.add_photos(["02-beach.webp", "01-me-and-dad.jpg", "03-clip.mp4", "notes.txt", ".hidden.png"])
        (self.static / "photos" / "_sized").mkdir()
        self.assertEqual([photo.caption for photo in find_photos()], ["Me and dad", "Beach"])
    #endregion

    #region Settings
    def test_settings_default_without_a_file(self) -> None:
        reel = load_reel_settings()
        self.assertEqual(reel.look, "peek")
        self.assertEqual(reel.values, REEL_DEFAULTS["peek"])
        self.assertIn("--reel-dim: 0.55", reel.css)
        self.assertIn("--reel-photo: 64%", reel.css)

    def test_tuner_export_is_read_and_checked(self) -> None:
        export = {
            "look": "coverflow",
            "peek": {"photo": 80},
            "coverflow": {"tilt": 300, "dim": 20, "arrows": "edges", "ease": "wobbly", "nope": 1, "seconds": "9"},
        }
        self.reel_file.write_text(json.dumps(export))
        reel = load_reel_settings()
        self.assertEqual(reel.look, "coverflow")
        self.assertEqual(reel.values["tilt"], 75)  # Held to its range.
        self.assertEqual(reel.values["dim"], 20)
        self.assertEqual(reel.values["arrows"], "edges")
        self.assertEqual(reel.values["ease"], "smooth")  # Not on the list: default kept.
        self.assertEqual(reel.values["seconds"], 6)  # Not a number: default kept.
        self.assertEqual(reel.values["photo"], REEL_DEFAULTS["coverflow"]["photo"])  # The other look's values.
        self.assertNotIn("nope", reel.values)

    def test_broken_file_falls_back_to_defaults(self) -> None:
        self.reel_file.write_text("{not json")
        with self.assertLogs("core.gallery", "WARNING"):
            self.assertEqual(load_reel_settings().values, REEL_DEFAULTS["peek"])
        self.assertEqual(parse_reel_settings({"look": "orbit"}).look, "peek")

    def test_border_settings(self) -> None:
        line = parse_reel_settings({"look": "peek", "peek": {}})
        self.assertIn("--reel-bc: rgba(244, 236, 232, 0.45)", line.css)
        self.assertIn("--reel-room: 0px", line.css)  # A plain line stays inside the photo.
        echo = parse_reel_settings({"look": "peek", "peek": {"border": "echo", "bcolor": "accent", "bw": 2, "bo": 7}})
        self.assertIn("--reel-bc: var(--accent)", echo.css)
        self.assertIn("--reel-room: 9px", echo.css)  # Offset plus line width, so the echo isn't cut off.
        self.assertEqual(parse_reel_settings({"look": "peek", "peek": {"border": "neon"}}).values["border"], "line")
    #endregion

    #region Page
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
        self.reel_file.write_text(json.dumps({"look": "peek", "peek": {"seconds": 4, "indicator": "dots"}}))
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, 'data-reel-seconds="4.0"')
        self.assertContains(response, 'data-indicator="dots"')
        self.assertContains(response, "--reel-scale: 0.84")
        self.assertContains(response, "--reel-space: 56px")
        self.assertContains(response, "data-reel-slide", count=3)
        self.assertContains(response, 'class="reel__slide is-current"', count=1)
        self.assertContains(response, 'data-caption="Beach" data-file="02-beach.png" style="--reel-index: 1" aria-hidden="true"')
        self.assertContains(response, 'data-sides="hairline" data-border="line" data-tab="off"')
        self.assertContains(response, 'data-reel-goto=', count=3)
        self.assertContains(response, "1/3")
        self.assertContains(response, 'alt="Beach" class="reel__image" loading="lazy"')
        self.assertContains(response, 'alt="Me" class="reel__image">')
        self.assertContains(response, "core/js/reel.js")
    #endregion
