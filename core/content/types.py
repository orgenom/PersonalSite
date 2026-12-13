"""Content types: the dataclasses that posts and projects load into."""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, ClassVar, Self

from .errors import ContentError
from .render import Section, reading_minutes, render_markdown, split_sections

#region Helpers
DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}-")


def _str_tuple(value: Any, name: str, source: str) -> tuple[str, ...]:
    """Coerce a TOML list of strings, or one comma-separated string, into a tuple of strings."""
    if isinstance(value, str):
        value = [part for part in value.split(",")]
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ContentError(f"{source}: '{name}' must be a list of strings")
    return tuple(item.strip() for item in value if item.strip())
#endregion


#region Base entry
@dataclass(frozen=True, slots=True, kw_only=True)
class Entry:
    """Fields every content type shares.

    Subclasses add their own fields and set ``type_name``. A front matter key that matches no field is an
    error, so typos surface at load time instead of silently disappearing.

    Attributes:
        slug: URL segment; defaults to the file name without its ``YYYY-MM-DD-`` prefix.
        title: Display title.
        summary: One line shown in lists.
        tags: Free-form tags, lower case.
        draft: Drafts are only listed when ``CONTENT_INCLUDE_DRAFTS`` is on (local development by default).
        body: Markdown source below the front matter.
        html: ``body`` rendered to HTML.
        intro_html: Rendered text before the first ``##`` heading.
        sections: One entry per ``##`` heading, in order.
        source_path: File the entry was loaded from.
    """

    type_name: ClassVar[str] = "entry"
    required_meta: ClassVar[tuple[str, ...]] = ("title",)

    slug: str
    title: str
    summary: str = ""
    tags: tuple[str, ...] = ()
    draft: bool = False
    body: str = ""
    html: str = ""
    intro_html: str = ""
    sections: tuple[Section, ...] = ()
    source_path: Path | None = None

    #region Loading
    @classmethod
    def from_source(cls, meta: Mapping[str, Any], body: str, path: Path) -> Self:
        """Build an entry from parsed front matter and its Markdown body.

        Args:
            meta: Front matter keys and values.
            body: Markdown body.
            path: Source file, used for the default slug and in error messages.

        Returns:
            The entry, with its Markdown already rendered.

        Raises:
            ContentError: On a missing required key, an unknown key, or a value of the wrong type.
        """
        source = str(path)
        missing = [key for key in cls.required_meta if key not in meta]
        if missing:
            raise ContentError(f"{source}: missing {', '.join(missing)}")
        meta_fields = cls.meta_fields()
        unknown = sorted(set(meta) - meta_fields)
        if unknown:
            raise ContentError(f"{source}: unknown field(s) {', '.join(unknown)}")

        values = cls.clean_meta(dict(meta), source)
        values.setdefault("slug", DATE_PREFIX.sub("", path.stem))
        intro_html, sections = split_sections(body)
        return cls(
            **values,
            body=body,
            html=render_markdown(body),
            intro_html=intro_html,
            sections=tuple(sections),
            source_path=path,
        )

    @classmethod
    def meta_fields(cls) -> set[str]:
        """Names of the fields that may be set from front matter (everything except derived fields)."""
        derived = {"body", "html", "intro_html", "sections", "source_path"}
        return {f.name for f in fields(cls)} - derived

    @classmethod
    def clean_meta(cls, meta: dict[str, Any], source: str) -> dict[str, Any]:
        """Validate and normalise front matter values; subclasses extend this for their own fields.

        Args:
            meta: Front matter, already checked for unknown keys.
            source: File name for error messages.

        Returns:
            Keyword arguments for the dataclass constructor.
        """
        for key in ("slug", "title", "summary"):
            if key in meta and not isinstance(meta[key], str):
                raise ContentError(f"{source}: '{key}' must be a string")
        if "tags" in meta:
            meta["tags"] = tuple(tag.lower() for tag in _str_tuple(meta["tags"], "tags", source))
        if "draft" in meta and not isinstance(meta["draft"], bool):
            raise ContentError(f"{source}: 'draft' must be true or false")
        return meta
    #endregion

    @classmethod
    def sort_key(cls, entry: Self) -> Any:
        """Key used to order entries of this type in lists (see ``sort_reverse``)."""
        return entry.title.lower()

    sort_reverse: ClassVar[bool] = False

    @property
    def section_map(self) -> dict[str, Section]:
        """Sections keyed by ``Section.key``, for templates that place specific sections."""
        return {section.key: section for section in self.sections}
#endregion


#region Posts
@dataclass(frozen=True, slots=True, kw_only=True)
class Post(Entry):
    """A dated article in ``content/posts/``.

    Attributes:
        date: Publication date (TOML date, e.g. ``date = 2026-12-20``).
    """

    type_name: ClassVar[str] = "posts"
    required_meta: ClassVar[tuple[str, ...]] = ("title", "date")
    sort_reverse: ClassVar[bool] = True

    date: dt.date

    @classmethod
    def clean_meta(cls, meta: dict[str, Any], source: str) -> dict[str, Any]:
        """Check the shared fields, then require ``date`` to be a TOML date."""
        meta = super(Post, cls).clean_meta(meta, source)
        value = meta["date"]
        if isinstance(value, dt.datetime):
            meta["date"] = value.date()
        elif not isinstance(value, dt.date):
            raise ContentError(f"{source}: 'date' must be a TOML date such as 2026-12-20")
        return meta

    @classmethod
    def sort_key(cls, entry: Self) -> Any:
        """Newest first (with ``sort_reverse``), title as a tie-breaker."""
        return (entry.date, entry.title.lower())

    @property
    def reading_minutes(self) -> int:
        """Estimated reading time in minutes."""
        return reading_minutes(self.body)
#endregion


#region Projects
@dataclass(frozen=True, slots=True, kw_only=True)
class Project(Entry):
    """A project in ``content/projects/``.

    The body uses ``## problem``, ``## role``, ``## build`` and ``## result`` headings, which the project page
    lays out as labelled rows; other headings are allowed and render the same way.

    Attributes:
        year: Year shown in lists.
        stack: Technologies, e.g. ``["Python", "Django"]``.
        repo_url: Source code link, if public.
        live_url: Running deployment, if any.
        featured: Featured projects are listed on the home page.
        order: Lower numbers list first; ties sort by title.
        atlas: Folder name of a published Code Atlas under ``static/atlases/``.
        thumbnail: Static path of an image for the project, e.g. ``core/svg/django.svg``.
        status: Where the project stands, shown as a label when set, e.g. ``"building"``. Free text;
            the intended words are live, building, prototype, paused and archived.
    """

    type_name: ClassVar[str] = "projects"

    year: int | None = None
    stack: tuple[str, ...] = ()
    repo_url: str = ""
    live_url: str = ""
    featured: bool = True
    order: int = 100
    atlas: str = ""
    thumbnail: str = ""
    status: str = ""

    @classmethod
    def clean_meta(cls, meta: dict[str, Any], source: str) -> dict[str, Any]:
        """Check the shared fields, then the project-specific ones."""
        meta = super(Project, cls).clean_meta(meta, source)
        if "stack" in meta:
            meta["stack"] = _str_tuple(meta["stack"], "stack", source)
        for key in ("year", "order"):
            if key in meta and (not isinstance(meta[key], int) or isinstance(meta[key], bool)):
                raise ContentError(f"{source}: '{key}' must be a whole number")
        for key in ("repo_url", "live_url", "atlas", "thumbnail", "status"):
            if key in meta and not isinstance(meta[key], str):
                raise ContentError(f"{source}: '{key}' must be a string")
        if "featured" in meta and not isinstance(meta["featured"], bool):
            raise ContentError(f"{source}: 'featured' must be true or false")
        return meta

    @classmethod
    def sort_key(cls, entry: Self) -> Any:
        """``order`` first, then title."""
        return (entry.order, entry.title.lower())

    @property
    def stack_csv(self) -> str:
        """The stack as one comma-separated string, the format the tech icon template tags take."""
        return ",".join(self.stack)
#endregion
