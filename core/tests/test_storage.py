"""Tests for the hashed static file storage."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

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
