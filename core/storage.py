"""Static file storage that puts a content hash in every file name.

Static URLs used to stay the same across deploys (``/static/core/css/base.css``), so a browser or
Cloudflare that cached the old stylesheet kept serving it against new HTML. With hashed names
(``base.3f2a9c.css``) each deploy links to new URLs, and WhiteNoise can cache them for a year.
"""

from __future__ import annotations

import logging
from typing import Any

from whitenoise.storage import CompressedManifestStaticFilesStorage

logger = logging.getLogger(__name__)


class HashedStaticFilesStorage(CompressedManifestStaticFilesStorage):
    """WhiteNoise's compressed manifest storage that falls back to the plain name instead of failing.

    The fallback covers two cases:
        - A file missing from the manifest (tests, or ``DEBUG`` off before ``collectstatic`` has run).
        - A stylesheet that points at a file that does not exist (e.g. inside a published atlas),
          which would otherwise stop ``collectstatic`` and the Docker build.
    """

    def stored_name(self, name: str) -> str:
        """The hashed name from the manifest, or ``name`` when the manifest has no entry for it."""
        try:
            return super().stored_name(name)
        except ValueError:
            return name

    def hashed_name(self, name: str, content: Any = None, filename: str | None = None) -> str:
        """The hashed name, or ``name`` unchanged when the file cannot be found to hash."""
        try:
            return super().hashed_name(name, content, filename)
        except ValueError:
            if content is not None:
                raise
            logger.debug("Static file %s not found to hash; using its plain name", name)
            return name
