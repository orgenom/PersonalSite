"""Shared helpers for tests that need their own content folder."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from django.test import override_settings

from core.content import clear_cache


class TemporaryContent:
    """A throwaway ``CONTENT_DIR`` with ``posts/`` and ``projects/``, active as a context manager.

    Example:
        with TemporaryContent() as content:
            content.write("posts", "hello.md", 'title = "Hi"\\ndate = 2026-01-01', "Body")
    """

    def __init__(self, include_drafts: bool = False) -> None:
        self.root = Path(tempfile.mkdtemp())
        (self.root / "posts").mkdir()
        (self.root / "projects").mkdir()
        self._override = override_settings(
            CONTENT_DIR=self.root, CONTENT_INCLUDE_DRAFTS=include_drafts, CONTENT_CACHE=False
        )

    def write(self, type_name: str, filename: str, front_matter: str, body: str = "") -> Path:
        """Write one content file with the given TOML front matter and Markdown body."""
        path = self.root / type_name / filename
        path.write_text(f"+++\n{front_matter}\n+++\n\n{body}\n", encoding="utf-8")
        return path

    def __enter__(self) -> TemporaryContent:
        self._override.enable()
        clear_cache()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self._override.disable()
        clear_cache()
        shutil.rmtree(self.root, ignore_errors=True)
