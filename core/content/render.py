"""Markdown rendering for posts and projects."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Final

import markdown

#region Configuration
MARKDOWN_EXTENSIONS: Final[list[str]] = [
    "fenced_code",
    "codehilite",
    "tables",
    "sane_lists",
    "smarty",
]
MARKDOWN_EXTENSION_CONFIGS: Final[dict[str, dict[str, object]]] = {
    # Pygments marks up code blocks with CSS classes; the colours live in the site stylesheet.
    "codehilite": {"css_class": "highlight", "guess_lang": False},
}
SECTION_HEADING: Final[re.Pattern[str]] = re.compile(r"^##[ \t]+(?P<title>.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
FENCE: Final[re.Pattern[str]] = re.compile(r"^(```|~~~)", re.MULTILINE)
WORDS_PER_MINUTE: Final[int] = 220
TAG: Final[re.Pattern[str]] = re.compile(r"<[^>]+>")
SENTENCE_END: Final[re.Pattern[str]] = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'“‘])")
#endregion


#region Data definitions
@dataclass(frozen=True, slots=True)
class Section:
    """One ``## heading`` block of a Markdown body.

    Attributes:
        key: Lower-case, hyphenated heading, e.g. ``"problem"`` or ``"what-i-learned"``.
        title: Heading text as written.
        html: Rendered body of the section, without the heading itself.
    """

    key: str
    title: str
    html: str
#endregion


#region Rendering
def render_markdown(text: str) -> str:
    """Render Markdown to HTML with code highlighting, tables and smart punctuation.

    Args:
        text: Markdown source.

    Returns:
        The rendered HTML. Raw HTML in the source is kept, since all content is authored in the repo.
    """
    return markdown.markdown(
        text,
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
        output_format="html",
    )


def _heading_matches(text: str) -> list[re.Match[str]]:
    """Return the ``##`` headings in ``text`` that are not inside fenced code blocks."""
    fences = [m.start() for m in FENCE.finditer(text)]
    # Pair the fences up as open/close ranges; an unclosed final fence runs to the end.
    ranges = [
        (fences[i], fences[i + 1] if i + 1 < len(fences) else len(text))
        for i in range(0, len(fences), 2)
    ]
    return [
        m for m in SECTION_HEADING.finditer(text)
        if not any(start <= m.start() < end for start, end in ranges)
    ]


def split_sections(text: str) -> tuple[str, list[Section]]:
    """Split Markdown into the text before the first ``##`` heading and one section per heading.

    Project pages use this to lay out ``## problem``, ``## role`` and the like as labelled rows.

    Args:
        text: Markdown source.

    Returns:
        ``(intro_html, sections)``; ``intro_html`` is empty when the body starts with a heading.
    """
    matches = _heading_matches(text)
    intro_end = matches[0].start() if matches else len(text)
    intro = text[:intro_end].strip()
    sections: list[Section] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        title = match["title"].strip()
        key = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        sections.append(Section(key=key, title=title, html=render_markdown(text[match.end():end].strip())))
    return (render_markdown(intro) if intro else ""), sections


def plain_text(rendered: str) -> str:
    """Rendered HTML as one line of plain text: tags dropped, entities decoded, whitespace collapsed.

    Tags are removed without a space, so inline markup doesn't split words from their punctuation; the
    Markdown renderer puts a line break between block elements, which keeps paragraphs apart.
    """
    return " ".join(html.unescape(TAG.sub("", rendered)).split())


def describe(*parts: str, limit: int = 200) -> str:
    """Join text into one description of at most ``limit`` characters, for search results and link previews.

    Each part is added a sentence at a time while it fits, so the result ends on a whole sentence; a first
    sentence too long to fit is cut at a word and gets an ellipsis.

    Args:
        parts: Text in order of importance, e.g. a summary and then the lead paragraph.
        limit: Longest result, in characters (search results show about 155-160).
    """
    result = ""
    for part in parts:
        for sentence in SENTENCE_END.split(" ".join(part.split())):
            if not sentence:
                continue
            joined = f"{result} {sentence}".strip()
            if len(joined) <= limit:
                result = joined
            elif not result:
                return sentence[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
            else:
                return result
    return result


def reading_minutes(text: str) -> int:
    """Estimate reading time in whole minutes (at least 1) for a Markdown body."""
    words = len(re.findall(r"\w+", text))
    return max(1, round(words / WORDS_PER_MINUTE))
#endregion
