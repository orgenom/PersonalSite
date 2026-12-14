"""The resume, kept as one TOML file (content/resume.toml) and drawn three ways from the same data.

The same sheet template renders it on the /resume/ page, in the site-wide resume dialog (resume.js fetches the
page and lifts the sheet out of it) and in the print template that scripts/make_resume_pdf.py turns into the
downloadable PDF. So an edit to the TOML changes all three; only the PDF needs regenerating by hand.

The file looks like::

    name = "Ada Lovelace"
    location = "London"
    summary = "One paragraph, Markdown allowed."
    links = [{ label = "ada@example.com", url = "mailto:ada@example.com" }]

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
RESUME_FILE: Final[str] = "resume.toml"
PDF_FILE: Final[str] = "resume.pdf"
# Holds the fingerprint of the sources the PDF was made from, so a test can tell when it is stale.
PDF_SOURCE_FILE: Final[str] = "resume.pdf.source"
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
    """The whole resume.

    Attributes:
        name: Person's name, the sheet's title.
        location: City line in the header.
        summary: Rendered summary paragraph.
        links: Contact and profile links.
        sections: Body sections in order.
    """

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


def parse_resume(data: Mapping[str, Any], source: str = RESUME_FILE) -> Resume:
    """Turn the parsed TOML into a ``Resume``.

    Args:
        data: The TOML document as a mapping.
        source: File name for error messages.

    Returns:
        The resume, with every text field rendered.

    Raises:
        ContentError: If a field is missing or has the wrong type.
    """
    return Resume(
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
    """The folder that holds resume.toml and the generated PDF (settings.CONTENT_DIR)."""
    return Path(settings.CONTENT_DIR)


def load_resume() -> Resume | None:
    """Read content/resume.toml.

    Returns:
        The resume, or None when the file does not exist (the site then hides its resume links' targets with a 404).

    Raises:
        ContentError: If the file is not valid TOML or a field is wrong.
    """
    path = content_dir() / RESUME_FILE
    if not path.is_file():
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise ContentError(f"{path.name}: {error}") from error
    return parse_resume(data, path.name)


def pdf_path() -> Path:
    """Where the generated PDF lives."""
    return content_dir() / PDF_FILE


def source_fingerprint() -> str:
    """SHA-256 over resume.toml and every template and stylesheet the PDF is drawn with.

    Returns:
        A hex digest; scripts/make_resume_pdf.py stores it beside the PDF.
    """
    digest = hashlib.sha256()
    for path in (content_dir() / RESUME_FILE, *PDF_INPUTS):
        digest.update(path.name.encode())
        # Line endings are normalised so a Windows checkout (CRLF) gives the same fingerprint.
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()
#endregion
