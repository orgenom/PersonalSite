"""Draw model files as isometric towers of layer blocks, in SVG, for project write-ups.

Each tower is one model file. Each row of a tower is one part of the model (the embeddings, a
transformer layer, the output heads), stacked bottom to top. A block's top face has an area
proportional to the row's size in bytes, and its colour shows the row's bits per weight: dim for few
bits, the site's accent red for 32. Towers share one scale, so a smaller file is a thinner tower.

The SVG holds shapes only, no text: labels and numbers go in the page's HTML around it, so they use
the site's fonts. Towers are laid out left to right at ``column_width`` each, so the HTML can line
its columns up with them.

Usage:
    python scripts/towers.py scripts/figures/opinonion-towers.toml > static/projects/opinonion/towers.svg

The input format is described in scripts/figures/opinonion-towers.toml.
"""

from __future__ import annotations

import argparse
import math
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

# region Style
LOW_COLOUR = (0x4a, 0x41, 0x4b)  # Fewest bits per weight: a dim plum that reads on the dark page.
HIGH_COLOUR = (0xff, 0x5a, 0x4f)  # Most bits per weight: the site's accent (--accent).
EDGE = "#07080d"  # Page background (--bg), used for the hairlines between blocks.
TOP_LIGHTEN = 0.22  # Top faces mix this much white in; right faces this much black.
RIGHT_DARKEN = 0.32
FILL_WIDTH = 0.9  # The widest block spans this share of a column.
ISO = math.cos(math.radians(30))  # Horizontal stretch of the isometric projection.
# endregion


# region Data
@dataclass(frozen=True, slots=True)
class Row:
    """One block of a tower.

    Attributes:
        part: Name of the model part, a key of the input's ``[params]`` table.
        bytes: Size of the part in this file.
        bits: Bits per weight: ``bytes * 8 / params``.
    """

    part: str
    bytes: int
    bits: float


@dataclass(frozen=True, slots=True)
class Tower:
    """One model file.

    Attributes:
        key: Short id, used as the SVG group id (``tower-<key>``).
        rows: Blocks from bottom to top.
    """

    key: str
    rows: tuple[Row, ...]


def load(path: Path) -> tuple[dict, list[Tower]]:
    """Read a towers TOML file.

    Args:
        path: The input file.

    Returns:
        ``(figure settings, towers)``.

    Raises:
        SystemExit: When a row names a part with no entry in ``[params]``.
    """
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    params: dict[str, int] = data["params"]
    towers = []
    for spec in data["towers"]:
        rows = []
        for row in spec["rows"]:
            if row["part"] not in params:
                sys.exit(f"{path}: tower {spec['key']} names unknown part {row['part']!r}")
            bits = row["bytes"] * 8 / params[row["part"]]
            rows += [Row(row["part"], row["bytes"], bits)] * row.get("repeat", 1)
        towers.append(Tower(spec["key"], tuple(rows)))
    return data["figure"], towers
# endregion


# region Colour
def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    """Blend colour ``a`` towards ``b`` by ``t`` (0 to 1)."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))  # type: ignore[return-value]


def _hex(colour: tuple[int, int, int]) -> str:
    return "#" + "".join(f"{c:02x}" for c in colour)


def bit_colour(bits: float, low: float, high: float) -> tuple[int, int, int]:
    """Colour for a bits-per-weight value, on a log scale from ``low`` to ``high`` bits."""
    t = (math.log2(bits) - math.log2(low)) / (math.log2(high) - math.log2(low))
    return _mix(LOW_COLOUR, HIGH_COLOUR, min(1.0, max(0.0, t)))
# endregion


# region Drawing
def _block(cx: float, base_y: float, side: float, height: float, colour: tuple[int, int, int]) -> str:
    """SVG for one isometric block: a square of ``side`` seen from 30 degrees, ``height`` tall.

    ``(cx, base_y)`` is the centre of the block's bottom face, in SVG units.
    """
    half_w, half_h = side * ISO, side / 2  # Half the width and height of the top diamond.
    top = base_y - height
    left = f"{cx - half_w:.2f},{base_y:.2f} {cx:.2f},{base_y + half_h:.2f} {cx:.2f},{top + half_h:.2f} {cx - half_w:.2f},{top:.2f}"
    right = f"{cx:.2f},{base_y + half_h:.2f} {cx + half_w:.2f},{base_y:.2f} {cx + half_w:.2f},{top:.2f} {cx:.2f},{top + half_h:.2f}"
    lid = f"{cx - half_w:.2f},{top:.2f} {cx:.2f},{top - half_h:.2f} {cx + half_w:.2f},{top:.2f} {cx:.2f},{top + half_h:.2f}"
    white, black = (255, 255, 255), (0, 0, 0)
    return (
        f'<polygon points="{left}" fill="{_hex(colour)}"/>'
        f'<polygon points="{right}" fill="{_hex(_mix(colour, black, RIGHT_DARKEN))}"/>'
        f'<polygon points="{lid}" fill="{_hex(_mix(colour, white, TOP_LIGHTEN))}"/>'
    )


def render(figure: dict, towers: list[Tower]) -> str:
    """Draw every tower side by side and return the SVG document.

    Args:
        figure: The input's ``[figure]`` table (``row_height``, ``column_width``, ``bits_low``, ``bits_high``).
        towers: Towers from left to right.

    Returns:
        A standalone SVG whose width is ``column_width`` per tower.
    """
    row_h, col_w = figure["row_height"], figure["column_width"]
    low, high = figure["bits_low"], figure["bits_high"]
    biggest = max(row.bytes for tower in towers for row in tower.rows)
    # Side length per square-root byte, so the biggest block's diamond fills FILL_WIDTH of a column.
    scale = (col_w * FILL_WIDTH / (2 * ISO)) / math.sqrt(biggest)
    tallest = max(len(tower.rows) for tower in towers)
    bottom_half = max(math.sqrt(tower.rows[0].bytes) * scale / 2 for tower in towers)
    top_half = max(math.sqrt(tower.rows[-1].bytes) * scale / 2 for tower in towers)
    pad = 2
    ground = pad + top_half + tallest * row_h  # The y of the bottom block's centre point.
    height = ground + bottom_half + pad
    width = col_w * len(towers)

    groups = []
    for index, tower in enumerate(towers):
        cx = col_w * (index + 0.5)
        blocks = []
        for level, row in enumerate(tower.rows):
            side = math.sqrt(row.bytes) * scale
            base_y = ground - level * row_h
            blocks.append(_block(cx, base_y, side, row_h, bit_colour(row.bits, low, high)))
        groups.append(f'<g id="tower-{tower.key}" stroke="{EDGE}" stroke-width="0.6" stroke-linejoin="round">{"".join(blocks)}</g>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:.1f}" '
        f'width="{width:g}" height="{height:.1f}">{"".join(groups)}</svg>\n'
    )
# endregion


def main(argv: list[str] | None = None) -> None:
    """Read a towers TOML file and print the SVG; with ``--bits``, print each tower's bits per row instead."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("spec", type=Path, help="towers TOML file")
    parser.add_argument("--bits", action="store_true", help="print bits per weight per row and stop")
    args = parser.parse_args(argv)
    figure, towers = load(args.spec)
    if args.bits:
        for tower in towers:
            seen = dict.fromkeys((row.part, round(row.bits, 1)) for row in tower.rows)
            total = sum(row.bytes for row in tower.rows)
            print(tower.key, f"{total / 1e6:.1f} MB", ", ".join(f"{part} {bits}" for part, bits in seen))
        return
    sys.stdout.write(render(figure, towers))


if __name__ == "__main__":
    main()
