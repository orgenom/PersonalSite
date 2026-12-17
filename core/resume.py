"""Resumes, kept as TOML files in content/resumes/ and each drawn three ways from the same data.

There is one file per version of the resume (``support.toml``, ``developer.toml``, ...), aimed at different kinds of
job. Exactly one says ``shown = true``: that is the version the site shows. The same sheet template renders it on
the /resume/ page, in the site-wide resume dialog (resume.js fetches the page and lifts the sheet out of it) and in
the print template that scripts/make_resume_pdf.py turns into each version's PDF. Every version gets a PDF, so the
others are ready to send with applications; only the shown one is served.

``_common.toml`` holds what every version shares (name, location, links); a version's own keys win over it. A
version looks like::

    label = "Developer"          # how scripts and messages name it
    shown = true                 # on exactly one version
    summary = "One paragraph, Markdown allowed."

    [[sections]]
    title = "Experience"

    [[sections.entries]]
    title = "Analyst"
    org = "Analytical Engine Co."
    where = "London"
    dates = "1842 – 1843"
    bullets = ["Wrote the first program."]

    [[sections]]
    title = "Skills"
    rows = [{ label = "Languages", text = "Python, SQL" }]

A section holds ``entries`` (headed blocks with bullets), ``rows`` (label: text lines), or both, plus an
optional ``intro`` line. Every text field accepts inline Markdown (links, **bold**, *italics*).
"""

from __future__ import annotations

import hashlib
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import markdown
from django.conf import settings
from django.utils.safestring import SafeString, mark_safe

from .content.errors import ContentError

#region Configuration
RESUME_DIR: Final[str] = "resumes"
COMMON_FILE: Final[str] = "_common.toml"
# Beside each <slug>.pdf, <slug>.pdf.source holds the fingerprint of what it was made from, so a test can tell
# when it is stale.
SOURCE_SUFFIX: Final[str] = ".pdf.source"
DOWNLOAD_NAME: Final[str] = "Christian-Monegro-Resume.pdf"
APP_DIR: Final[Path] = Path(__file__).resolve().parent
# Everything that changes how the PDF looks. Editing one means running scripts/make_resume_pdf.py again.
PDF_INPUTS: Final[tuple[Path, ...]] = (
    APP_DIR / "templates" / "core" / "components" / "resume_sheet.html",
    APP_DIR / "templates" / "core" / "resume_print.html",
    APP_DIR / "static" / "core" / "css" / "resume.css",
)
#endregion


#region Data definitions
@dataclass(frozen=True, slots=True)
class ResumeLink:
    """A contact or profile link in the header.

    Attributes:
        label: Text shown, e.g. ``"github.com/orgenom"`` (printed as is, so it reads on paper).
        url: Where it points.
    """

    label: str
    url: str


@dataclass(frozen=True, slots=True)
class ResumeEntry:
    """One job, project or school: a heading line and its bullets.

    Attributes:
        title: Main heading, e.g. a job title or project name.
        org: Employer or school, shown after the title.
        where: Place, shown with the dates.
        dates: Free text, e.g. ``"Mar 2024 – Present"``.
        note: One line under the heading (rendered HTML).
        url: Optional link for the title.
        link_label: Text for ``url`` printed beside the title, e.g. ``"thepraxisapp.com"``.
        bullets: Rendered HTML of each bullet.
    """

    title: str
    org: str = ""
    where: str = ""
    dates: str = ""
    note: SafeString = mark_safe("")
    url: str = ""
    link_label: str = ""
    bullets: tuple[SafeString, ...] = ()


@dataclass(frozen=True, slots=True)
class ResumeRow:
    """A ``label: text`` line, as used for skills.

    Attributes:
        label: Left-hand label.
        text: Rendered HTML of the rest of the line.
    """

    label: str
    text: SafeString


@dataclass(frozen=True, slots=True)
class ResumeSection:
    """A titled part of the resume.

    Attributes:
        title: Heading, e.g. ``"Experience"``.
        intro: Optional rendered line under the heading.
        entries: Headed blocks with bullets.
        rows: Label/text lines.
    """

    title: str
    intro: SafeString = mark_safe("")
    entries: tuple[ResumeEntry, ...] = ()
    rows: tuple[ResumeRow, ...] = ()


@dataclass(frozen=True, slots=True)
class Resume:
    """One version of the resume.

    Attributes:
        slug: File name without ``.toml``, e.g. ``"developer"``.
        label: Human name of the version, e.g. ``"Developer"``.
        shown: Whether this is the version the site shows.
        name: Person's name, the sheet's title.
        location: City line in the header.
        summary: Rendered summary paragraph.
        links: Contact and profile links.
        sections: Body sections in order.
    """

    slug: str
    label: str
    shown: bool
    name: str
    location: str
    summary: SafeString
    links: tuple[ResumeLink, ...]
    sections: tuple[ResumeSection, ...]
#endregion


#region Parsing
def inline_markdown(text: str) -> SafeString:
    """Render one line of Markdown without the wrapping paragraph.

    Args:
        text: Markdown source, e.g. ``"Built **this** site"``.

    Returns:
        Safe HTML for the line.
    """
    html = markdown.markdown(text.strip(), extensions=["smarty"], output_format="html")
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[3:-4]
    return mark_safe(html)


def _text(data: Mapping[str, Any], key: str, source: str, required: bool = False) -> str:
    """Read an optional (or required) string field."""
    value = data.get(key, "")
    if not isinstance(value, str):
        raise ContentError(f"{source}: '{key}' must be a string")
    if required and not value.strip():
        raise ContentError(f"{source}: '{key}' is required")
    return value.strip()


def _tables(data: Mapping[str, Any], key: str, source: str) -> list[Mapping[str, Any]]:
    """Read an optional list of tables."""
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, Mapping) for item in value):
        raise ContentError(f"{source}: '{key}' must be a list of tables")
    return value


def _entry(data: Mapping[str, Any], source: str) -> ResumeEntry:
    """Build one entry from its TOML table."""
    bullets = data.get("bullets", [])
    if not isinstance(bullets, list) or not all(isinstance(item, str) for item in bullets):
        raise ContentError(f"{source}: 'bullets' must be a list of strings")
    return ResumeEntry(
        title=_text(data, "title", source, required=True),
        org=_text(data, "org", source),
        where=_text(data, "where", source),
        dates=_text(data, "dates", source),
        note=inline_markdown(_text(data, "note", source)),
        url=_text(data, "url", source),
        link_label=_text(data, "link_label", source),
        bullets=tuple(inline_markdown(item) for item in bullets),
    )


def _section(data: Mapping[str, Any], source: str) -> ResumeSection:
    """Build one section from its TOML table."""
    title = _text(data, "title", source, required=True)
    where = f"{source} [{title}]"
    return ResumeSection(
        title=title,
        intro=inline_markdown(_text(data, "intro", where)),
        entries=tuple(_entry(item, where) for item in _tables(data, "entries", where)),
        rows=tuple(
            ResumeRow(label=_text(item, "label", where, required=True), text=inline_markdown(_text(item, "text", where)))
            for item in _tables(data, "rows", where)
        ),
    )


def parse_resume(data: Mapping[str, Any], slug: str = "resume", source: str = "") -> Resume:
    """Turn the parsed TOML into a ``Resume``.

    Args:
        data: The TOML document as a mapping (``_common.toml`` already merged in).
        slug: The version's slug.
        source: File name for error messages; defaults to ``<slug>.toml``.

    Returns:
        The resume, with every text field rendered.

    Raises:
        ContentError: If a field is missing or has the wrong type.
    """
    source = source or f"{slug}.toml"
    shown = data.get("shown", False)
    if not isinstance(shown, bool):
        raise ContentError(f"{source}: 'shown' must be true or false")
    return Resume(
        slug=slug,
        label=_text(data, "label", source) or slug.replace("-", " ").title(),
        shown=shown,
        name=_text(data, "name", source, required=True),
        location=_text(data, "location", source),
        summary=inline_markdown(_text(data, "summary", source)),
        links=tuple(
            ResumeLink(label=_text(item, "label", source, required=True), url=_text(item, "url", source, required=True))
            for item in _tables(data, "links", source)
        ),
        sections=tuple(_section(item, source) for item in _tables(data, "sections", source)),
    )
#endregion


#region Loading
def content_dir() -> Path:
    """The folder that holds the resume versions and their PDFs (content/resumes/ under settings.CONTENT_DIR)."""
    return Path(settings.CONTENT_DIR) / RESUME_DIR


def _read_toml(path: Path) -> dict[str, Any]:
    """Parse one TOML file, or an empty table when it does not exist.

    Raises:
        ContentError: If the file is not valid TOML.
    """
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise ContentError(f"{path.name}: {error}") from error


def resume_slugs() -> list[str]:
    """Slugs of every version in content/resumes/, alphabetically (files starting with ``_`` are not versions)."""
    folder = content_dir()
    if not folder.is_dir():
        return []
    return sorted(path.stem for path in folder.glob("*.toml") if not path.name.startswith("_"))


def load_resume(slug: str | None = None) -> Resume | None:
    """Read one version of the resume, with ``_common.toml`` merged under it.

    Args:
        slug: The version to read; None means the one marked ``shown``.

    Returns:
        The resume, or None when there is no such version (the resume page and PDF then answer 404).

    Raises:
        ContentError: If a file is not valid TOML, a field is wrong, or not exactly one version is shown.
    """
    if slug is None:
        slug = shown_slug()
        if slug is None:
            return None
    path = content_dir() / f"{slug}.toml"
    if slug.startswith("_") or not path.is_file():
        return None
    data = {**_read_toml(content_dir() / COMMON_FILE), **_read_toml(path)}
    return parse_resume(data, slug, path.name)


def shown_slug() -> str | None:
    """The version marked ``shown = true``, or None when there are no versions.

    Raises:
        ContentError: If there are versions but not exactly one is shown.
    """
    slugs = resume_slugs()
    if not slugs:
        return None
    shown = [slug for slug in slugs if _read_toml(content_dir() / f"{slug}.toml").get("shown") is True]
    if len(shown) != 1:
        raise ContentError(f"content/{RESUME_DIR}: exactly one version needs shown = true (found {len(shown)}: {shown})")
    return shown[0]


def pdf_path(slug: str) -> Path:
    """Where a version's generated PDF lives."""
    return content_dir() / f"{slug}.pdf"


def source_path(slug: str) -> Path:
    """Where the fingerprint of a version's PDF sources is kept."""
    return content_dir() / f"{slug}{SOURCE_SUFFIX}"


def source_fingerprint(slug: str) -> str:
    """SHA-256 over a version's TOML, ``_common.toml`` and every template and stylesheet the PDF is drawn with.

    ``shown`` is left out, so picking another version for the site doesn't make every PDF stale.

    Returns:
        A hex digest; scripts/make_resume_pdf.py stores it beside the PDF.
    """
    digest = hashlib.sha256()
    for path in (content_dir() / COMMON_FILE, content_dir() / f"{slug}.toml", *PDF_INPUTS):
        digest.update(path.name.encode())
        if not path.is_file():
            continue
        # Line endings are normalised so a Windows checkout (CRLF) gives the same fingerprint.
        lines = path.read_bytes().replace(b"\r\n", b"\n").split(b"\n")
        digest.update(b"\n".join(line for line in lines if not line.strip().startswith(b"shown")))
    return digest.hexdigest()
#endregion
