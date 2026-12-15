#!/usr/bin/env python3
"""Make the smaller copies of the site's images that phones download instead (see core/images.py).

Examples:
  python scripts/images.py                 copy every image that has no copies of its current version yet
  python scripts/images.py static/atlases/praxis.jpg     just this image
  python scripts/images.py --force         make every copy again
  python scripts/images.py --check         list images whose copies are missing or old; exit 1 if any

Copies go in a ``_sized/`` folder beside each image, named after a hash of the image, and copies of an older
version are deleted. Commit them with the image. ``scripts/atlas.py`` runs this for a still it has just taken.

Needs Pillow 11.3 or newer (``pip install pillow``), which reads and writes AVIF; the site itself does not.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "personal_site.settings")

from core.images import (  # noqa: E402 - needs the repository on the path first
    DEFAULT_FORMATS,
    DEFAULT_WIDTHS,
    SIZED_DIR,
    SOURCE_EXTENSIONS,
    copy_name,
    copy_pattern,
    digest,
    widths_for,
)

# region Configuration
#: Where the site's images are, as globs from the repository root. A new kind of image goes here.
IMAGE_GLOBS: tuple[str, ...] = (
    "static/atlases/*",  # atlas stills (scripts/atlas.py)
    "static/projects/*/shots/*",  # project screenshots (core/gallery.py)
    "core/static/core/images/*",  # photos
    "core/static/core/images/photos/*",  # the home page's photo reel (settings.HOME_PHOTOS_DIR)
)
#: Encoder settings per format: about the same look for each, at the smallest size.
QUALITY: dict[str, dict[str, object]] = {
    "avif": {"quality": 55, "speed": 4},
    "webp": {"quality": 78, "method": 6},
}
# endregion


# region Copies
def images(paths: Iterable[str]) -> list[Path]:
    """The images to copy: ``paths`` as given, or every image ``IMAGE_GLOBS`` finds."""
    found = [Path(path).resolve() for path in paths] if paths else [path for pattern in IMAGE_GLOBS for path in ROOT.glob(pattern)]
    return sorted(path for path in found if path.is_file() and path.suffix.lower() in SOURCE_EXTENSIONS)


def planned(source: Path, source_width: int) -> list[Path]:
    """Every copy ``source`` (``source_width`` pixels wide) should have, for its current bytes."""
    source_digest = digest(source.read_bytes())
    return [
        copy_name(source, source_digest, width, fmt)
        for width in widths_for(source_width, DEFAULT_WIDTHS)
        for fmt in DEFAULT_FORMATS
    ]


def stale(source: Path, keep: list[Path]) -> list[Path]:
    """Copies of ``source`` in its ``_sized`` folder that are not in ``keep`` (made from an older version)."""
    folder = source.parent / SIZED_DIR
    if not folder.is_dir():
        return []
    names = {path.name for path in keep}
    pattern = copy_pattern(source)
    return [path for path in folder.iterdir() if pattern.match(path.name) and path.name not in names]


def make_copies(source: Path, force: bool = False) -> tuple[list[Path], list[Path]]:
    """Write ``source``'s missing copies (all of them with ``force``) and delete its old ones.

    Returns:
        The copies written and the old copies deleted.
    """
    from PIL import Image

    with Image.open(source) as opened:
        opened.load()
        image = opened.convert("RGBA" if opened.has_transparency_data else "RGB")
    written: list[Path] = []
    wanted = planned(source, image.width)
    for target in wanted:
        if target.exists() and not force:
            continue
        width = int(target.stem.rsplit("-", 1)[1])
        height = max(1, round(image.height * width / image.width))
        sized = image if width == image.width else image.resize((width, height), Image.Resampling.LANCZOS)
        target.parent.mkdir(exist_ok=True)
        fmt = target.suffix[1:]
        sized.save(target, fmt.upper(), **QUALITY.get(fmt, {}))
        written.append(target)
    removed = stale(source, wanted)
    for path in removed:
        path.unlink()
    return written, removed


def check(sources: list[Path]) -> list[Path]:
    """The images whose copies are missing or were made from an older version; nothing is written."""
    from PIL import Image

    behind = []
    for source in sources:
        with Image.open(source) as opened:
            wanted = planned(source, opened.width)
        if any(not path.exists() for path in wanted) or stale(source, wanted):
            behind.append(source)
    return behind
# endregion


# region Command line
def main(argv: list[str] | None = None) -> int:
    """Run the command line; returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="images to copy (default: every image in IMAGE_GLOBS)")
    parser.add_argument("--force", action="store_true", help="make every copy again")
    parser.add_argument("--check", action="store_true", help="only list images whose copies are missing or old")
    args = parser.parse_args(argv)
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("images.py needs Pillow: pip install pillow", file=sys.stderr)
        return 2
    sources = images(args.paths)
    if args.check:
        behind = check(sources)
        for source in behind:
            print(f"needs copies: {source.relative_to(ROOT)}")
        return 1 if behind else 0
    for source in sources:
        written, removed = make_copies(source, force=args.force)
        if written or removed:
            size = sum(path.stat().st_size for path in written)
            print(f"{source.relative_to(ROOT)}: {len(written)} written ({size // 1024} kB), {len(removed)} old removed")
    return 0
# endregion


if __name__ == "__main__":
    sys.exit(main())
