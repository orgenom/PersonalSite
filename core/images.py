"""Smaller copies of the site's images, and the ``<picture>`` that lets each browser pick the one it needs.

A phone showing a still 390 pixels wide used to download the same 1100-pixel JPEG as a desktop. Next to each
image, ``scripts/images.py`` writes a ``_sized/`` folder of copies at a few widths in modern formats::

    static/atlases/praxis.jpg  →  static/atlases/_sized/praxis.ae2b41de-480.avif
                                  static/atlases/_sized/praxis.ae2b41de-480.webp
                                  static/atlases/_sized/praxis.ae2b41de-800.avif  ... up to the image's own width

The part after the name is a hash of the image the copies were made from, so a copy of an old version (an
atlas still taken again, a shot replaced) is never shown: until the copies are made again the page simply
uses the image itself. Templates ask for an image with ``{% picture "atlases/praxis.jpg" ... %}``
(``core/templatetags/pictures.py``), which lists whatever copies exist for it.

Making the copies needs Pillow, which only ``scripts/images.py`` imports; serving them needs nothing.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

#region Configuration
#: The folder, beside an image, that holds its copies.
SIZED_DIR = "_sized"
#: Widths the copies are made at, in pixels; an image is never made larger, so a narrower one stops at its own
#: width. Settings can override with ``RESPONSIVE_IMAGE_WIDTHS``.
DEFAULT_WIDTHS: tuple[int, ...] = (480, 800, 1200, 1600)
#: Formats the copies are made in, best first: the browser takes the first it can show. Settings can override
#: with ``RESPONSIVE_IMAGE_FORMATS``.
DEFAULT_FORMATS: tuple[str, ...] = ("avif", "webp")
#: Image types that get copies; anything else (SVG, GIF, video) is used as it is.
SOURCE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".webp")
#: Length of the source hash in a copy's name.
DIGEST_LENGTH = 8
MIME_TYPES: dict[str, str] = {"avif": "image/avif", "webp": "image/webp", "jpeg": "image/jpeg", "png": "image/png"}
#endregion


#region Data definitions
@dataclass(frozen=True, slots=True)
class PictureSource:
    """One format's copies, for a ``<source>`` element.

    Attributes:
        type: The format's MIME type, e.g. ``"image/avif"``.
        srcset: Every width of it, e.g. ``"/static/a/_sized/x.1a2b3c4d-480.avif 480w, ..."``.
    """

    type: str
    srcset: str


@dataclass(frozen=True, slots=True)
class Picture:
    """An image and its smaller copies.

    Attributes:
        src: URL of the image itself, which browsers that cannot read any copy show.
        sources: The copies, one entry per format, best format first; empty when none have been made.
    """

    src: str
    sources: tuple[PictureSource, ...] = ()
#endregion


#region Naming
def widths() -> tuple[int, ...]:
    """The widths copies are made at (``RESPONSIVE_IMAGE_WIDTHS``, or ``DEFAULT_WIDTHS``), smallest first."""
    return tuple(sorted(getattr(settings, "RESPONSIVE_IMAGE_WIDTHS", DEFAULT_WIDTHS)))


def formats() -> tuple[str, ...]:
    """The formats copies are made in (``RESPONSIVE_IMAGE_FORMATS``, or ``DEFAULT_FORMATS``), best first."""
    return tuple(getattr(settings, "RESPONSIVE_IMAGE_FORMATS", DEFAULT_FORMATS))


def widths_for(source_width: int, wanted: tuple[int, ...]) -> tuple[int, ...]:
    """The widths to copy an image ``source_width`` pixels wide at: each wanted width below it, then its own
    width (or the largest wanted width, if it is wider than that).

    Example: an 1100-pixel image with the default widths gives ``(480, 800, 1100)``.
    """
    if not wanted:
        return ()
    top = min(source_width, max(wanted))
    return tuple(sorted({width for width in wanted if width < top} | {top}))


def digest(data: bytes) -> str:
    """The short hash of an image's bytes that its copies carry in their names."""
    return hashlib.sha256(data).hexdigest()[:DIGEST_LENGTH]


def copy_name(source: Path, source_digest: str, width: int, fmt: str) -> Path:
    """Where the copy of ``source`` at ``width`` in ``fmt`` lives: ``<folder>/_sized/<stem>.<hash>-<width>.<fmt>``."""
    return source.parent / SIZED_DIR / f"{source.stem}.{source_digest}-{width}.{fmt}"


def copy_pattern(source: Path, source_digest: str | None = None) -> re.Pattern[str]:
    """Matches the names of ``source``'s copies made from the version with ``source_digest`` (any version when
    ``None``); groups: width, format."""
    version = re.escape(source_digest) if source_digest else f"[0-9a-f]{{{DIGEST_LENGTH}}}"
    return re.compile(rf"^{re.escape(source.stem)}\.{version}-(\d+)\.([a-z0-9]+)$")
#endregion


#region Lookup
@lru_cache(maxsize=256)
def _file_digest(path: str, modified: int) -> str:
    """``digest`` of a file, read once per version of it (``modified`` is its modification time)."""
    return digest(Path(path).read_bytes())


@lru_cache(maxsize=256)
def _copies(path: str, modified: int, folder_modified: int) -> tuple[tuple[str, int], ...]:
    """The copies of the image at ``path`` that match its current bytes, as ``(format, width)``.

    Read once per version of the image and of its ``_sized`` folder (the two modification times).
    """
    source = Path(path)
    folder = source.parent / SIZED_DIR
    pattern = copy_pattern(source, _file_digest(path, modified))
    found: list[tuple[str, int]] = []
    for item in folder.iterdir():
        match = pattern.match(item.name)
        if match and item.is_file():
            found.append((match.group(2), int(match.group(1))))
    return tuple(found)


def find_picture(static_path: str) -> Picture:
    """The image at ``static_path`` (relative to the static folders, e.g. ``"atlases/praxis.jpg"``) and whichever
    of its copies exist for its current version; a picture without copies when there are none.

    Args:
        static_path: The image's static path, as given to ``{% static %}``.
    """
    picture = Picture(static(static_path))
    if Path(static_path).suffix.lower() not in SOURCE_EXTENSIONS:
        return picture
    found = finders.find(static_path)
    if not found:
        return picture
    source = Path(found)
    folder = source.parent / SIZED_DIR
    try:
        modified = source.stat().st_mtime_ns
        copies = _copies(str(source), modified, folder.stat().st_mtime_ns)
    except OSError:
        return picture
    source_digest = _file_digest(str(source), modified)
    base = static_path.rsplit("/", 1)[0] + "/" if "/" in static_path else ""
    sources: list[PictureSource] = []
    for fmt in formats():
        sized = sorted(width for kind, width in copies if kind == fmt)
        if not sized:
            continue
        srcset = ", ".join(
            f"{static(f'{base}{SIZED_DIR}/{source.stem}.{source_digest}-{width}.{fmt}')} {width}w" for width in sized
        )
        sources.append(PictureSource(MIME_TYPES.get(fmt, f"image/{fmt}"), srcset))
    return Picture(picture.src, tuple(sources))
#endregion
