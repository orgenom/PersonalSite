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


def _table_list(value: Any, name: str, source: str, keys: tuple[str, ...]) -> list[dict[str, str]]:
    """Check a TOML array of tables whose ``keys`` are all required strings, e.g. ``[{label = "", url = ""}]``.

    Raises:
        ContentError: If ``value`` is not a list of tables, a table misses one of ``keys``, has another key,
            or holds a value that is not a string.
    """
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ContentError(f"{source}: '{name}' must be a list of tables, e.g. [{{{keys[0]} = \"...\"}}]")
    for item in value:
        if set(item) != set(keys) or not all(isinstance(item[key], str) and item[key].strip() for key in keys):
            raise ContentError(f"{source}: each '{name}' entry needs exactly {', '.join(keys)}, as text")
    return [{key: item[key].strip() for key in keys} for item in value]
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
VIDEO_EXTENSIONS: tuple[str, ...] = (".mp4", ".webm")
PROJECT_TIERS: tuple[str, ...] = ("feature", "lab")
ATLAS_BANNER = "atlas"
BUTTON_LINKS = 3  # Links shown as buttons; the rest become small links under the title.


@dataclass(frozen=True, slots=True)
class Link:
    """A link on a project page.

    Attributes:
        label: Button text, e.g. ``"download for windows"``.
        url: Absolute URL, or a site path such as ``/log/``.
    """

    label: str
    url: str

    @property
    def external(self) -> bool:
        """Whether the link leaves the site (it then opens in a new tab and gets a ↗)."""
        return self.url.startswith(("http://", "https://"))


@dataclass(frozen=True, slots=True)
class Part:
    """One named piece of a project, listed beside its write-up (``ls praxis/``).

    Attributes:
        name: Short name, e.g. ``"api"``.
        about: What it is, in a few words.
    """

    name: str
    about: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Project(Entry):
    """A project in ``content/projects/``.

    The body uses ``## problem``, ``## contribution``, ``## build``, ``## features`` and ``## result`` headings,
    which the project page lays out as labelled rows; other headings are allowed and render the same way.
    Screenshots are not listed here: drop them in ``static/projects/<slug>/shots/`` (see ``core.gallery``).

    Attributes:
        year: Year shown in lists.
        stack: Technologies, e.g. ``["Python", "Django"]``.
        repo_url: Source code link, if public.
        live_url: Running deployment, if any.
        featured: Featured projects are listed on the home page.
        order: Lower numbers list first; ties sort by title.
        atlas: Folder name of a published Code Atlas under ``static/atlases/``. The project page always shows
            it first, full width, above the title.
        thumbnail: Static path of an image for the project, e.g. ``core/svg/django.svg``.
        status: Where the project stands, shown as a label when set, e.g. ``"building"``. Free text;
            the intended words are live, building, prototype, paused and archived.
        tagline: One short line under the title, e.g. ``"Every match is a keeper."``.
        pinned: Shown first on the projects page, large, with its banner.
        tier: ``"feature"`` (the main list) or ``"lab"`` (small things, listed below it).
        updated: When the project last changed, shown beside the status.
        links: Buttons under the title, first one filled. Past ``BUTTON_LINKS`` they become small links.
            Without ``links``, ``live_url`` and ``repo_url`` make the buttons.
        banner: Static path of a video (``.mp4``/``.webm``, plays muted on a loop) or image shown full width
            at the top of the page (below the atlas, if there is one), or ``"atlas"`` to use the project's Code
            Atlas as the banner on the projects list too.
        banner_poster: Static path of a still shown while a video banner loads.
        parts: The project's pieces, listed beside the write-up.
        private: The source is private; the page says so instead of linking it.
        aside: Keys of ``##`` sections shown in the side column, below the screenshots, instead of in the
            write-up, e.g. ``["what-the-model-is-asked"]``. Good for a figure that sits beside the text.
        wide: Keys of ``##`` sections shown full width below the write-up and side column, e.g. a figure
            too wide for the write-up's column.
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
    tagline: str = ""
    pinned: bool = False
    tier: str = "feature"
    updated: dt.date | None = None
    links: tuple[Link, ...] = ()
    banner: str = ""
    banner_poster: str = ""
    parts: tuple[Part, ...] = ()
    private: bool = False
    aside: tuple[str, ...] = ()
    wide: tuple[str, ...] = ()

    @classmethod
    def from_source(cls, meta: Mapping[str, Any], body: str, path: Path) -> Self:
        """Build the project as ``Entry.from_source`` does, then check the ``aside`` and ``wide`` keys.

        Raises:
            ContentError: As ``Entry.from_source``, when ``aside`` or ``wide`` names a heading the body does
                not have, or when a section is listed in both.
        """
        entry = super(Project, cls).from_source(meta, body, path)
        for name in ("aside", "wide"):
            missing = [key for key in getattr(entry, name) if key not in entry.section_map]
            if missing:
                raise ContentError(f"{path}: '{name}' names no such section: {', '.join(missing)}")
        both = sorted(set(entry.aside) & set(entry.wide))
        if both:
            raise ContentError(f"{path}: section(s) in both 'aside' and 'wide': {', '.join(both)}")
        return entry

    @classmethod
    def clean_meta(cls, meta: dict[str, Any], source: str) -> dict[str, Any]:
        """Check the shared fields, then the project-specific ones."""
        meta = super(Project, cls).clean_meta(meta, source)
        if "stack" in meta:
            meta["stack"] = _str_tuple(meta["stack"], "stack", source)
        for key in ("aside", "wide"):
            if key in meta:
                meta[key] = _str_tuple(meta[key], key, source)
        for key in ("year", "order"):
            if key in meta and (not isinstance(meta[key], int) or isinstance(meta[key], bool)):
                raise ContentError(f"{source}: '{key}' must be a whole number")
        for key in ("repo_url", "live_url", "atlas", "thumbnail", "status", "tagline", "tier", "banner", "banner_poster"):
            if key in meta and not isinstance(meta[key], str):
                raise ContentError(f"{source}: '{key}' must be a string")
        for key in ("featured", "pinned", "private"):
            if key in meta and not isinstance(meta[key], bool):
                raise ContentError(f"{source}: '{key}' must be true or false")
        if "tier" in meta and meta["tier"] not in PROJECT_TIERS:
            raise ContentError(f"{source}: 'tier' must be one of {', '.join(PROJECT_TIERS)}")
        if "updated" in meta:
            value = meta["updated"]
            if isinstance(value, dt.datetime):
                meta["updated"] = value.date()
            elif not isinstance(value, dt.date):
                raise ContentError(f"{source}: 'updated' must be a TOML date such as 2026-12-14")
        if "links" in meta:
            meta["links"] = tuple(Link(**item) for item in _table_list(meta["links"], "links", source, ("label", "url")))
        if "parts" in meta:
            meta["parts"] = tuple(Part(**item) for item in _table_list(meta["parts"], "parts", source, ("name", "about")))
        if meta.get("banner") == ATLAS_BANNER and not meta.get("atlas"):
            raise ContentError(f"{source}: 'banner = \"atlas\"' needs 'atlas' set too")
        return meta

    @classmethod
    def sort_key(cls, entry: Self) -> Any:
        """``order`` first, then title."""
        return (entry.order, entry.title.lower())

    @property
    def main_sections(self) -> tuple[Section, ...]:
        """Sections shown in the write-up: every section not listed in ``aside`` or ``wide``."""
        placed = set(self.aside) | set(self.wide)
        return tuple(section for section in self.sections if section.key not in placed)

    @property
    def aside_sections(self) -> tuple[Section, ...]:
        """Sections shown in the side column, in the order ``aside`` lists them."""
        found = self.section_map
        return tuple(found[key] for key in self.aside if key in found)

    @property
    def wide_sections(self) -> tuple[Section, ...]:
        """Sections shown full width below the write-up, in the order ``wide`` lists them."""
        found = self.section_map
        return tuple(found[key] for key in self.wide if key in found)

    @property
    def stack_csv(self) -> str:
        """The stack as one comma-separated string, the format the tech icon template tags take."""
        return ",".join(self.stack)

    #region Page helpers
    @property
    def all_links(self) -> tuple[Link, ...]:
        """``links``, or buttons made from ``live_url`` and ``repo_url`` when it is empty."""
        if self.links:
            return self.links
        made = []
        if self.live_url:
            made.append(Link("live", self.live_url))
        if self.repo_url:
            made.append(Link("source", self.repo_url))
        return tuple(made)

    @property
    def button_links(self) -> tuple[Link, ...]:
        """The links drawn as buttons: the first is the filled one."""
        return self.all_links[:BUTTON_LINKS]

    @property
    def more_links(self) -> tuple[Link, ...]:
        """The links past the buttons, drawn as small links under the title."""
        return self.all_links[BUTTON_LINKS:]

    @property
    def banner_is_atlas(self) -> bool:
        """Whether the Code Atlas is the banner (it then is not repeated lower on the page)."""
        return self.banner == ATLAS_BANNER

    @property
    def banner_is_video(self) -> bool:
        """Whether ``banner`` names a video file."""
        return self.banner.lower().endswith(VIDEO_EXTENSIONS)

    @property
    def is_lab(self) -> bool:
        """Whether the project is listed with the small lab projects."""
        return self.tier == "lab"
    #endregion
#endregion
