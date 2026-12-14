"""Draw words as a figlet ASCII-art banner in SVG, for the home page title.

The banner is drawn as shapes rather than text so it looks the same everywhere: the site's web
fonts don't include the block and box-drawing characters figlet uses, and fallback fonts don't
line up. Each word goes on its own line; shorter words are letter-spaced evenly to the widest word.

With --one-line the words share one line, three columns apart: that is how project titles are drawn
(blocks in the text colour, shadow lines in the accent).

Usage (pyfiglet is only needed here, not by the site):
    pip install pyfiglet
    python scripts/make_banner.py Christian Monegro > core/templates/core/components/name_banner.svg
    python scripts/make_banner.py --one-line Code Atlas > core/templates/core/components/titles/code-atlas.svg
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

# region Geometry
CELL_W = 6  # One character cell, in SVG units (monospace cells are 0.6 as wide as tall).
CELL_H = 10
WORD_GAP_COLUMNS = 3  # Blank columns between words in --one-line mode.
LINE_W = 0.9  # Stroke width of the box-drawing "shadow" lines.
NEAR, FAR = 3.0, 7.0  # Offsets of a double line's two strokes inside a cell (y for ═, scaled for ║).
NEAR_X, FAR_X = 1.8, 4.2


def box_path(char: str, x: float, y: float) -> str:
    """SVG path data for one double-line box-drawing character in the cell at (x, y)."""
    left, right, top, bottom = x, x + CELL_W, y, y + CELL_H
    hy1, hy2 = y + NEAR, y + FAR  # The two horizontal strokes.
    vx1, vx2 = x + NEAR_X, x + FAR_X  # The two vertical strokes.
    if char == "═":
        return f"M{left} {hy1}H{right}M{left} {hy2}H{right}"
    if char == "║":
        return f"M{vx1} {top}V{bottom}M{vx2} {top}V{bottom}"
    if char == "╗":  # Joins left and down.
        return f"M{left} {hy1}H{vx2}V{bottom}M{left} {hy2}H{vx1}V{bottom}"
    if char == "╔":  # Joins right and down.
        return f"M{right} {hy1}H{vx1}V{bottom}M{right} {hy2}H{vx2}V{bottom}"
    if char == "╝":  # Joins left and up.
        return f"M{left} {hy2}H{vx2}V{top}M{left} {hy1}H{vx1}V{top}"
    if char == "╚":  # Joins right and up.
        return f"M{right} {hy2}H{vx1}V{top}M{right} {hy1}H{vx2}V{top}"
    raise ValueError(f"no drawing for {char!r}")
# endregion


# region Layout
@dataclass(frozen=True)
class Glyph:
    """One letter's figlet rows and its left edge in SVG units."""

    rows: list[str]
    x: float


@dataclass(frozen=True)
class Line:
    """One word: its letters, already spaced to the banner's width."""

    glyphs: list[Glyph]
    css_class: str


def render_word(word: str, font: str) -> list[list[str]]:
    """Each letter of ``word`` rendered separately, as a list of rows per letter."""
    import pyfiglet  # Only needed to regenerate the banner.

    figlet = pyfiglet.Figlet(font=font, width=1000)
    letters = []
    for letter in word.upper():
        rows = figlet.renderText(letter).rstrip("\n").split("\n")
        width = max(len(row.rstrip()) for row in rows)
        letters.append([row.rstrip().ljust(width) for row in rows])
    return letters


def place_letters(letters: list[list[str]], width_units: float) -> list[Glyph]:
    """Lay letters left to right, sharing the spare width equally between every pair of letters.

    The gaps may be fractions of a column, so a word one column short of the widest still spreads
    evenly instead of putting the whole column between two letters.
    """
    natural = sum(len(rows[0]) for rows in letters) * CELL_W
    gaps = len(letters) - 1
    gap = max(width_units - natural, 0) / gaps if gaps else 0
    glyphs, x = [], 0.0
    for rows in letters:
        glyphs.append(Glyph(rows, round(x, 3)))
        x += len(rows[0]) * CELL_W + gap
    return glyphs


def one_line(words: list[list[list[str]]]) -> list[list[str]]:
    """Join rendered words into one run of letters, with a blank glyph of ``WORD_GAP_COLUMNS`` between words."""
    height = max(len(rows) for letters in words for rows in letters)
    joined: list[list[str]] = []
    for index, letters in enumerate(words):
        if index:
            joined.append([" " * WORD_GAP_COLUMNS] * height)
        joined += [rows + [" " * len(rows[0])] * (height - len(rows)) for rows in letters]
    return joined


def svg(lines: list[Line], width_units: float, gap_rows: int = 1, css_class: str = "banner") -> str:
    """The banner as one SVG: merged rectangles for blocks, thin paths for the shadow lines."""
    parts: list[str] = []
    y_row = 0
    for line in lines:
        rects, paths = [], []
        height = max(len(glyph.rows) for glyph in line.glyphs)
        for glyph in line.glyphs:
            for r, row in enumerate(glyph.rows):
                y = (y_row + r) * CELL_H
                c = 0
                while c < len(row):
                    if row[c] == "█":  # Merge a run of blocks into one rectangle.
                        start = c
                        while c < len(row) and row[c] == "█":
                            c += 1
                        x = round(glyph.x + start * CELL_W, 3)
                        rects.append(f'<rect x="{x:g}" y="{y}" width="{(c - start) * CELL_W}" height="{CELL_H}"/>')
                        continue
                    if row[c] != " ":
                        paths.append(box_path(row[c], round(glyph.x + c * CELL_W, 3), y))
                    c += 1
        parts.append(
            f'<g class="{line.css_class}"><g class="banner__blocks">{"".join(rects)}</g>'
            f'<path class="banner__shadow" d="{"".join(paths)}"/></g>'
        )
        y_row += height + gap_rows
    total_height = (y_row - gap_rows) * CELL_H
    return (
        f'<svg class="{css_class}" viewBox="0 0 {width_units:g} {total_height}" aria-hidden="true" focusable="false" '
        f'xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>\n'
    )
# endregion


def main(argv: list[str] | None = None) -> int:
    """Print the banner SVG for the given words."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("words", nargs="+", help="one line per word")
    parser.add_argument("--font", default="ansi_shadow", help="figlet font (default: ansi_shadow)")
    parser.add_argument("--one-line", action="store_true", help="all words on one line (project titles)")
    args = parser.parse_args(argv)
    words = [render_word(word, args.font) for word in args.words]
    if args.one_line:
        letters = one_line(words)
        width_units = sum(len(rows[0]) for rows in letters) * CELL_W
        line = Line(place_letters(letters, width_units), "banner__line banner__line--title")
        sys.stdout.write(svg([line], width_units, css_class="banner banner--title"))
        return 0
    width_units = max(sum(len(rows[0]) for rows in letters) for letters in words) * CELL_W
    lines = [
        Line(place_letters(letters, width_units), f"banner__line banner__line--{i + 1}")
        for i, letters in enumerate(words)
    ]
    sys.stdout.write(svg(lines, width_units))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
