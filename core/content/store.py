"""Load content files into typed entries and look them up by type and slug."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from django.conf import settings

from .errors import ContentError
from .frontmatter import split_front_matter
from .types import Entry, Post, Project

#region Registry
@dataclass(frozen=True, slots=True)
class ContentType:
    """A kind of content and the folder it lives in.

    Attributes:
        name: Key used in lookups and URLs, e.g. ``"posts"``.
        folder: Folder under ``CONTENT_DIR`` holding the ``*.md`` files.
        model: Entry dataclass the files load into.
    """

    name: str
    folder: str
    model: type[Entry]


CONTENT_TYPES: dict[str, ContentType] = {}


def register(content_type: ContentType) -> ContentType:
    """Add a content type, e.g. ``register(ContentType("talks", "talks", Talk))``.

    Args:
        content_type: The type to add; its name must be new.

    Returns:
        The same content type, so the call can be used inline.
    """
    if content_type.name in CONTENT_TYPES:
        raise ValueError(f"content type '{content_type.name}' is already registered")
    CONTENT_TYPES[content_type.name] = content_type
    return content_type


register(ContentType("posts", "posts", Post))
register(ContentType("projects", "projects", Project))
#endregion


#region Store
class ContentStore:
    """Every entry of every registered type, loaded from one content folder.

    Args:
        root: Folder holding one sub-folder per content type.
        include_drafts: Whether entries marked ``draft = true`` are listed.
    """

    def __init__(self, root: Path, include_drafts: bool = False) -> None:
        self.root = Path(root)
        self.include_drafts = include_drafts
        self._entries: dict[str, list[Entry]] = {
            name: self._load(content_type) for name, content_type in CONTENT_TYPES.items()
        }

    def _load(self, content_type: ContentType) -> list[Entry]:
        """Read, validate and sort every ``*.md`` file of one type.

        Raises:
            ContentError: If a file is malformed or two files share a slug.
        """
        folder = self.root / content_type.folder
        entries: list[Entry] = []
        seen: dict[str, Path] = {}
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            meta, body = split_front_matter(path.read_text(encoding="utf-8"), source=str(path))
            entry = content_type.model.from_source(meta, body, path)
            if entry.slug in seen:
                raise ContentError(f"{path}: slug '{entry.slug}' is also used by {seen[entry.slug]}")
            seen[entry.slug] = path
            if entry.draft and not self.include_drafts:
                continue
            entries.append(entry)
        model = content_type.model
        return sorted(entries, key=model.sort_key, reverse=model.sort_reverse)

    def all(self, type_name: str) -> list[Entry]:
        """Every visible entry of a type, in the type's list order.

        Raises:
            KeyError: If no such type is registered.
        """
        return list(self._entries[type_name])

    def get(self, type_name: str, slug: str) -> Entry | None:
        """The visible entry with this slug, or ``None``."""
        return next((entry for entry in self._entries[type_name] if entry.slug == slug), None)

    def tags(self, type_name: str) -> list[str]:
        """Distinct tags used by a type, most used first, then alphabetical."""
        counts: dict[str, int] = {}
        for entry in self._entries[type_name]:
            for tag in entry.tags:
                counts[tag] = counts.get(tag, 0) + 1
        return sorted(counts, key=lambda tag: (-counts[tag], tag))

    def neighbours(self, type_name: str, slug: str) -> tuple[Entry | None, Entry | None]:
        """The entries listed just before and just after ``slug`` (``None`` at either end)."""
        entries = self._entries[type_name]
        for index, entry in enumerate(entries):
            if entry.slug == slug:
                previous = entries[index - 1] if index > 0 else None
                following = entries[index + 1] if index + 1 < len(entries) else None
                return previous, following
        return None, None


_cache: dict[tuple[Path, bool], ContentStore] = {}
_cache_lock = Lock()


def get_store() -> ContentStore:
    """Return the store for the configured content folder.

    The store is built once per process and reused when ``CONTENT_CACHE`` is on (production). With it off
    (local development) files are re-read on every call, so edits show up on refresh.
    """
    key = (Path(settings.CONTENT_DIR), bool(settings.CONTENT_INCLUDE_DRAFTS))
    if not getattr(settings, "CONTENT_CACHE", True):
        return ContentStore(*key)
    with _cache_lock:
        if key not in _cache:
            _cache[key] = ContentStore(*key)
        return _cache[key]


def clear_cache() -> None:
    """Forget loaded stores, e.g. in tests that write content files."""
    with _cache_lock:
        _cache.clear()

#endregion
