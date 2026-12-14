"""Tests for the hashed static file storage."""

from __future__ import annotations

import json
import re
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from core.storage import HashedStaticFilesStorage


class HashedStorageTests(SimpleTestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def storage(self) -> HashedStaticFilesStorage:
        return HashedStaticFilesStorage(location=self.root, base_url="/static/")

    def test_url_uses_the_hashed_name_from_the_manifest(self) -> None:
        manifest = {"paths": {"core/css/base.css": "core/css/base.abc123.css"}, "version": "1.1"}
        (self.root / "staticfiles.json").write_text(json.dumps(manifest))
        self.assertEqual(self.storage().url("core/css/base.css"), "/static/core/css/base.abc123.css")

    def test_missing_manifest_entry_falls_back_to_the_plain_name(self) -> None:
        self.assertEqual(self.storage().url("core/css/base.css"), "/static/core/css/base.css")

    def test_stylesheet_pointing_at_a_missing_file_still_collects(self) -> None:
        (self.root / "site.css").write_text("body { background: url('missing.png'); }")
        processed = list(self.storage().post_process({"site.css": (self.storage(), "site.css")}))
        self.assertFalse(any(isinstance(result, Exception) for _, _, result in processed))


class ImmutableFileTests(SimpleTestCase):
    """Which static URLs WhiteNoise serves as cacheable for a year (settings.WHITENOISE_IMMUTABLE_FILE_TEST)."""

    def immutable(self, url: str) -> bool:
        return bool(re.search(settings.WHITENOISE_IMMUTABLE_FILE_TEST, url))

    def test_names_that_change_with_their_content(self) -> None:
        for url in (
            "/static/core/css/base.c833de654ada.css",
            "/static/core/fonts/inter-latin.773c6eebe6f6.woff2",
            "/static/atlases/_viewer/assets/main-CCtdjQr5.js",
            "/static/atlases/_viewer/assets/view--7-bbxzn.css",
            "/static/atlases/praxis/atlas/praxis-c504f99064.atlas.json",
            "/static/atlases/praxis/atlas/praxis-c504f99064.overlay.json",
            "/static/atlases/praxis/vocab-c504f99064.json",
        ):
            self.assertTrue(self.immutable(url), url)

    def test_names_that_stay_the_same_across_versions(self) -> None:
        for url in (
            "/static/core/css/base.css",
            "/static/atlases/_viewer/index.html",
            "/static/atlases/praxis/site.json",
            "/static/atlases/praxis.jpg",
            "/static/core/js/atlas.js",
        ):
            self.assertFalse(self.immutable(url), url)
