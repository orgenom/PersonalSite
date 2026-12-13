"""Read the Recent Log written by ``scripts/changelog.py``."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from threading import Lock

from django.conf import settings

logger = logging.getLogger(__name__)


#region Data definitions
@dataclass(frozen=True, slots=True)
class LogEntry:
    """One commit shown in the Recent Log.

    Attributes:
        hash: Abbreviated commit hash.
        date: Committer date.
        type: Conventional-commit type, e.g. ``"feat"``.
        scope: Optional scope from ``type(scope):``, empty when absent.
        subject: Commit subject without its type prefix.
    """

    hash: str
    date: datetime
    type: str
    scope: str
    subject: str

    @property
    def url(self) -> str:
        """Link to the commit from ``RECENT_LOG_COMMIT_URL``, or ``""`` when that setting is empty."""
        template = getattr(settings, "RECENT_LOG_COMMIT_URL", "")
        return template.format(hash=self.hash) if template else ""
#endregion


#region Loading
_cache: dict[Path, tuple[float, list[LogEntry]]] = {}
_lock = Lock()


def _parse(path: Path) -> list[LogEntry]:
    """Parse the changelog file; a malformed entry is skipped and logged."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    entries: list[LogEntry] = []
    for raw in payload.get("entries", []):
        try:
            entries.append(LogEntry(
                hash=str(raw["hash"]),
                date=datetime.fromisoformat(raw["date"]),
                type=str(raw.get("type", "")),
                scope=str(raw.get("scope", "")),
                subject=str(raw["subject"]),
            ))
        except (KeyError, TypeError, ValueError):
            logger.warning("Skipping malformed changelog entry: %r", raw)
    return entries


def recent_log(limit: int | None = None) -> list[LogEntry]:
    """Entries from ``RECENT_LOG_FILE``, newest first; empty when the file is missing or unreadable.

    The file is re-read only when its modification time changes.

    Args:
        limit: Most entries to return; ``None`` for all.
    """
    path = Path(settings.RECENT_LOG_FILE)
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return []
    with _lock:
        cached = _cache.get(path)
        if cached is None or cached[0] != mtime:
            try:
                cached = (mtime, _parse(path))
            except (OSError, ValueError) as exc:
                logger.warning("Could not read the Recent Log at %s: %s", path, exc)
                return []
            _cache[path] = cached
    entries = cached[1]
    return entries if limit is None else entries[:limit]
#endregion
