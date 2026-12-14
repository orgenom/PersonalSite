"""Tests for the smaller copies of images (core/images.py) and the picture tag that lists them."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from django.template import Context, Template
from django.test import SimpleTestCase, override_settings

from core.images import SIZED_DIR, copy_name, copy_pattern, digest, find_picture, widths_for


class ImageCopyTests(SimpleTestCase):
    def setUp(self) -> None:
        self.static = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.static, ignore_errors=True)
        override = override_settings(STATICFILES_DIRS=[self.static], RESPONSIVE_IMAGE_FORMATS=("avif", "webp"))
        override.enable()
        self.addCleanup(override.disable)
        self.source = self.static / "pics" / "photo.jpg"
        self.source.parent.mkdir()
        self.source.write_bytes(b"version one")

    def add_copies(self, source_digest: str, widths: tuple[int, ...], formats: tuple[str, ...] = ("avif", "webp")) -> None:
        for width in widths:
            for fmt in formats:
                target = copy_name(self.source, source_digest, width, fmt)
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(b"x")

    #region Naming
    def test_widths_stop_at_the_image_width(self) -> None:
        self.assertEqual(widths_for(1100, (480, 800, 1200, 1600)), (480, 800, 1100))
        self.assertEqual(widths_for(3000, (480, 800)), (480, 800))
        self.assertEqual(widths_for(300, (480, 800)), (300,))

    def test_copy_names_carry_the_source_hash(self) -> None:
        name = copy_name(self.source, "1a2b3c4d", 480, "avif")
        self.assertEqual(name, self.source.parent / SIZED_DIR / "photo.1a2b3c4d-480.avif")
        self.assertTrue(copy_pattern(self.source).match(name.name))
        self.assertFalse(copy_pattern(self.source, "ffffffff").match(name.name))
    #endregion

    #region Lookup
    def test_no_copies_is_a_plain_image(self) -> None:
        picture = find_picture("pics/photo.jpg")
        self.assertEqual(picture.src, "/static/pics/photo.jpg")
        self.assertEqual(picture.sources, ())

    def test_copies_listed_by_format_then_width(self) -> None:
        self.add_copies(digest(b"version one"), (800, 480))
        picture = find_picture("pics/photo.jpg")
        self.assertEqual([source.type for source in picture.sources], ["image/avif", "image/webp"])
        prefix = f"/static/pics/{SIZED_DIR}/photo.{digest(b'version one')}"
        self.assertEqual(picture.sources[0].srcset, f"{prefix}-480.avif 480w, {prefix}-800.avif 800w")

    def test_copies_of_an_old_version_are_ignored(self) -> None:
        self.add_copies(digest(b"version zero"), (480,))
        self.assertEqual(find_picture("pics/photo.jpg").sources, ())

    def test_svg_and_missing_files_get_no_copies(self) -> None:
        self.assertEqual(find_picture("pics/missing.jpg").sources, ())
        self.assertEqual(find_picture("pics/logo.svg").src, "/static/pics/logo.svg")
    #endregion

    #region Tag
    def render(self, text: str) -> str:
        return Template("{% load pictures %}" + text).render(Context())

    def test_tag_without_copies_is_a_bare_img(self) -> None:
        html = self.render('{% picture "pics/photo.jpg" alt="A photo" class="shot" loading="lazy" fetchpriority="" %}')
        self.assertNotIn("<picture", html)
        self.assertIn('<img src="/static/pics/photo.jpg" alt="A photo" class="shot" loading="lazy">', html)

    def test_tag_with_copies_lists_sources_before_the_img(self) -> None:
        self.add_copies(digest(b"version one"), (480,))
        html = self.render('{% picture "pics/photo.jpg" sizes="50vw" %}')
        self.assertIn('<picture class="picture"><source type="image/avif" srcset="', html)
        self.assertIn('sizes="50vw"', html)
        self.assertLess(html.index('type="image/webp"'), html.index("<img"))
    #endregion
