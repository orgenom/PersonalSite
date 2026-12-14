"""Draw the site's icons: favicon (SVG and ICO), Apple touch icon and the web app manifest's icons.

The mark is pixel art on a 16 x 16 grid, so it stays sharp at 16 px: dark "CM" letters on an accent tile
whose top-left and bottom-right corners are cut, like the site's buttons. Edit ``MARK`` (``#`` is a letter
pixel) or the colours and run the script again; it rewrites every file in ``core/static/core/icons/``.

Usage (Pillow is only needed here, not by the site):
    pip install pillow
    python scripts/make_icons.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

# region Design
GRID = 16
CUT = 3  # Grid cells the tile's corners are cut by.
ACCENT = "#ff5a4f"  # --accent in base.css
INK = "#14090a"  # --accent-ink
BACKGROUND = "#07080d"  # --bg; behind the tile where an icon must be square (touch and maskable icons)
MARK = [
    "................",
    "................",
    "................",
    "................",
    "..####..##...##.",
    ".#####..###.###.",
    ".##.....#######.",
    ".##.....##.#.##.",
    ".##.....##...##.",
    ".##.....##...##.",
    ".#####..##...##.",
    "..####..##...##.",
    "................",
    "................",
    "................",
    "................",
]
OUT_DIR = Path(__file__).resolve().parent.parent / "core" / "static" / "core" / "icons"
# endregion


# region Drawing
def tile_points(size: float, offset: float = 0) -> list[tuple[float, float]]:
    """Corners of the cut tile, ``size`` across, starting at ``offset``."""
    cut = size * CUT / GRID
    o, s = offset, offset + size
    return [(o + cut, o), (s, o), (s, s - cut), (s - cut, s), (o, s), (o, o + cut)]


def pixels() -> list[tuple[int, int]]:
    """(column, row) of every letter pixel in ``MARK``."""
    return [(x, y) for y, row in enumerate(MARK) for x, char in enumerate(row) if char == "#"]


def svg() -> str:
    """The mark as an SVG favicon: the tile and one path of letter pixels."""
    points = " ".join(f"{x:g},{y:g}" for x, y in tile_points(GRID))
    letters = "".join(f"M{x} {y}h1v1h-1z" for x, y in pixels())
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {GRID} {GRID}" shape-rendering="crispEdges">'
        f'<polygon points="{points}" fill="{ACCENT}"/><path d="{letters}" fill="{INK}"/></svg>\n'
    )


def raster(size: int, *, padding: float = 0, background: str | None = None) -> Image.Image:
    """The mark as a ``size`` px square PNG image.

    Args:
        size: Width and height in pixels.
        padding: Space around the tile, as a fraction of ``size`` (the touch and maskable icons need some).
        background: Fill behind the tile; ``None`` leaves it transparent.
    """
    scale = 8  # Draw large and shrink, so the cut corners are smooth at sizes that are not a multiple of 16.
    big = size * scale
    image = Image.new("RGBA", (big, big), background or (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    tile = big * (1 - 2 * padding)
    offset = big * padding
    draw.polygon(tile_points(tile, offset), fill=ACCENT)
    cell = tile / GRID
    for x, y in pixels():
        left, top = offset + x * cell, offset + y * cell
        draw.rectangle((round(left), round(top), round(left + cell) - 1, round(top + cell) - 1), fill=INK)
    return image.resize((size, size), Image.Resampling.LANCZOS if size % GRID else Image.Resampling.BOX)
# endregion


# region Output
def write_all(out_dir: Path) -> list[Path]:
    """Write every icon file into ``out_dir`` and return their paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []

    def save(name: str, image: Image.Image, **kwargs: object) -> None:
        path = out_dir / name
        image.save(path, **kwargs)
        written.append(path)

    (out_dir / "favicon.svg").write_text(svg(), encoding="utf-8")
    written.append(out_dir / "favicon.svg")
    # Each size drawn on its own, so 16 and 32 px stay on the pixel grid instead of being shrunk from 48.
    save("favicon.ico", raster(48), sizes=[(16, 16), (32, 32), (48, 48)], append_images=[raster(16), raster(32)])
    # iOS rounds the corners itself and shows transparency as black, so the touch icon is a full square.
    save("apple-touch-icon.png", raster(180, padding=0.06, background=BACKGROUND), optimize=True)
    for size in (192, 512):
        save(f"icon-{size}.png", raster(size), optimize=True)
    # Android crops maskable icons to a circle or squircle: keep the tile inside the central safe zone.
    save("icon-maskable-512.png", raster(512, padding=0.16, background=BACKGROUND), optimize=True)
    return written


def main() -> None:
    """Parse arguments and write the icons."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT_DIR, help="folder to write into (default: %(default)s)")
    args = parser.parse_args()
    for path in write_all(args.out):
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
# endregion
