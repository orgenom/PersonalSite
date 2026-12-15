"""Find media dropped into static folders: a project's screenshots and clips, and the home page's photos.

Drop image or video files in ``static/projects/<slug>/shots/`` and the project page shows them; nothing to list
in front matter. Drop photos in ``HOME_PHOTOS_DIR`` (``core/static/core/images/photos/`` by default) and the
home page's photo reel cycles through them. Files show in name order, so a number prefix sets the order, and
the rest of the name is the caption::

    static/projects/praxis/shots/01-library.png       → "Library"
    static/projects/praxis/shots/02-match-stats.webp  → "Match stats"
    static/projects/grand-adventure/shots/03-oil-fire.mp4  (videos play muted, on a loop)
    core/static/core/images/photos/01-graduation-with-dad.jpg  → "Graduation with dad"

How the photo reel looks and moves comes from content/photo_reel.json, the photo gallery tuner's export
(``load_reel_settings``).
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

#region Configuration
IMAGE_EXTENSIONS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif")
VIDEO_EXTENSIONS: tuple[str, ...] = (".mp4", ".webm")
PREVIEW_COUNT = 5  # Thumbnails on the project page before the "+N more" tile.
ORDER_PREFIX = re.compile(r"^\d+[-_ .]*")
DEFAULT_HOME_PHOTOS_DIR = "core/images/photos"  # Static path of the home page's photos; settings.HOME_PHOTOS_DIR.

logger = logging.getLogger(__name__)

#: The photo reel's looks; each keeps its own settings in content/photo_reel.json.
REEL_LOOKS: tuple[str, ...] = ("peek", "coverflow")
#: Number settings: (lowest, highest, CSS unit, divisor). The file holds what the tuner's sliders show (e.g.
#: ``"dim": 55`` for 55%); the page gets the value divided by the divisor, with the unit (``--reel-dim: 0.55``).
REEL_NUMBERS: dict[str, tuple[float, float, str, float]] = {
    "space": (24, 120, "px", 1),  # Between the name and the reel.
    "photo": (40, 100, "%", 1),  # Middle photo's width, of the reel's.
    "gap": (40, 130, "%", 1),  # How far over each side photo sits, of a photo's width.
    "show": (1, 3, "", 1),  # Side photos shown each way.
    "scale": (50, 100, "", 100),  # Side photo size.
    "dim": (0, 90, "", 100),  # Side photo dimming.
    "blur": (0, 6, "px", 1),  # Side photo blur.
    "tilt": (0, 75, "deg", 1),  # Side photos' turn (coverflow).
    "depth": (0, 300, "px", 1),  # How far back side photos are pushed.
    "persp": (300, 2000, "px", 1),  # Camera distance for the 3D.
    "radius": (0, 24, "px", 1),  # Corner rounding.
    "glow": (0, 100, "", 100),  # Red glow behind the middle photo.
    "bw": (1, 4, "px", 1),  # Middle photo border: line width.
    "bo": (2, 16, "px", 1),  # Border: echo/shadow offset, double/viewfinder inset, matte padding.
    "bs": (6, 40, "px", 1),  # Border: viewfinder bracket or cut corner size.
    "speed": (200, 1500, "ms", 1),  # Slide time.
    "seconds": (2, 15, "s", 1),  # Each photo's time up.
}
#: Easing curves by the names the tuner offers.
REEL_EASES: dict[str, str] = {
    "smooth": "cubic-bezier(0.2, 0.7, 0.2, 1)",
    "snappy": "cubic-bezier(0.6, 0, 0.1, 1)",
    "linear": "linear",
    "springy": "cubic-bezier(0.3, 1.45, 0.5, 1)",
}
#: Border colours by the names the tuner offers.
REEL_BORDER_COLOURS: dict[str, str] = {
    "muted": "rgba(244, 236, 232, 0.45)",
    "accent": "var(--accent)",
    "light": "var(--fg)",
}
#: Borders that reach past the photo's bottom edge, so the photo is lifted by their offset to keep them in view.
REEL_OFFSET_BORDERS: tuple[str, ...] = ("echo", "shadow")
#: Settings picked from a list; the first is the default.
REEL_CHOICES: dict[str, tuple[str, ...]] = {
    "sides": ("hairline", "none", "same"),  # Side photos' edge; "same" gives them the middle photo's border.
    "border": ("line", "none", "echo", "shadow", "viewfinder", "cut", "matte", "double", "dashed"),
    "bcolor": ("muted", "accent", "light"),  # Border colour, see REEL_BORDER_COLOURS.
    "tab": ("off", "on"),  # File name tab on the middle photo.
    "ease": tuple(REEL_EASES),
    "arrows": ("photo", "edges", "bar", "none"),
    "indicator": ("dashes", "dots", "count", "none"),
    "caption": ("on", "off"),
}
_REEL_BASE: dict[str, Any] = {
    "space": 56, "photo": 64, "gap": 96, "show": 1, "scale": 84, "dim": 55, "blur": 0, "tilt": 0, "depth": 0,
    "persp": 900, "radius": 0, "glow": 0, "bw": 1, "bo": 6, "bs": 16, "speed": 650, "seconds": 6,
    **{name: options[0] for name, options in REEL_CHOICES.items()},
}
#: Each look's starting point, the same as the tuner's; content/photo_reel.json lists only what differs.
REEL_DEFAULTS: dict[str, dict[str, Any]] = {
    "peek": dict(_REEL_BASE),
    "coverflow": {**_REEL_BASE, "photo": 58, "gap": 70, "dim": 45, "tilt": 42, "depth": 110},
}
#endregion


#region Data definitions
@dataclass(frozen=True, slots=True)
class Shot:
    """One screenshot or clip.

    Attributes:
        url: Static URL of the file.
        caption: Readable name from the file name, e.g. ``"Match stats"``.
        is_video: Whether it is a video, which plays muted on a loop.
        path: Its static path, which the ``picture`` tag finds its smaller copies by (core/images.py).
    """

    url: str
    caption: str
    is_video: bool = False
    path: str = ""

    @property
    def file_name(self) -> str:
        """The file's name, e.g. ``"01-graduation.jpg"``, for the reel's file name tab."""
        return (self.path or self.url).rsplit("/", 1)[-1]


@dataclass(frozen=True, slots=True)
class Gallery:
    """A project's shots, split into what the project page previews and what it only counts.

    Attributes:
        shots: Every shot, in file-name order.
        preview: The first ``PREVIEW_COUNT``.
        more: How many more there are past the preview.
    """

    shots: tuple[Shot, ...]

    @property
    def preview(self) -> tuple[Shot, ...]:
        """The thumbnails the project page shows."""
        return self.shots[:PREVIEW_COUNT]

    @property
    def more(self) -> int:
        """How many shots the project page leaves for the "+N more" page."""
        return max(len(self.shots) - PREVIEW_COUNT, 0)

    @property
    def as_data(self) -> list[dict[str, object]]:
        """Every shot as plain data for the lightbox script (``json_script``), so it can page past the preview."""
        return [{"url": shot.url, "caption": shot.caption, "video": shot.is_video} for shot in self.shots]


@dataclass(frozen=True, slots=True)
class ReelSettings:
    """How the home page's photo reel looks and moves, from content/photo_reel.json over ``REEL_DEFAULTS``.

    Attributes:
        look: ``"peek"`` or ``"coverflow"``.
        values: Every setting of that look, checked: numbers within ``REEL_NUMBERS``, choices from ``REEL_CHOICES``.
    """

    look: str = "peek"
    values: dict[str, Any] = field(default_factory=lambda: dict(REEL_DEFAULTS["peek"]))

    @property
    def css(self) -> str:
        """The values as CSS custom properties for the reel's ``style``, e.g. ``"--reel-photo: 64%; ..."``."""
        parts = []
        for name, (_, _, unit, divisor) in REEL_NUMBERS.items():
            number = self.values[name] / divisor
            parts.append(f"--reel-{name}: {number:g}{unit}")
        parts.append(f"--reel-ease: {REEL_EASES[self.values['ease']]}")
        parts.append(f"--reel-bc: {REEL_BORDER_COLOURS[self.values['bcolor']]}")
        room = self.values["bo"] + self.values["bw"] if self.values["border"] in REEL_OFFSET_BORDERS else 0
        parts.append(f"--reel-room: {room:g}px")
        return "; ".join(parts)

    @property
    def seconds(self) -> float:
        """How long each photo stays up, for reel.js."""
        return float(self.values["seconds"])
#endregion


#region Lookup
def caption_for(path: Path) -> str:
    """A caption from a file name: the order prefix dropped, dashes and underscores as spaces.

    Example: ``02-match_stats.png`` gives ``"Match stats"``.
    """
    words = ORDER_PREFIX.sub("", path.stem).replace("-", " ").replace("_", " ").strip()
    return (words[:1].upper() + words[1:]) if words else path.stem


def find_media(prefix: str, extensions: tuple[str, ...] = IMAGE_EXTENSIONS + VIDEO_EXTENSIONS) -> tuple[Shot, ...]:
    """Every file with one of ``extensions`` in the static folder ``prefix``, in name order, possibly none.

    Hidden files (a leading dot) and other file types are skipped, so notes or ``_sized/`` copies can sit beside them.

    Args:
        prefix: The folder's static path, as given to ``{% static %}``, e.g. ``"projects/praxis/shots"``.
        extensions: Lower-case file extensions to keep.
    """
    folder = finders.find(prefix)
    if not folder or not Path(folder).is_dir():
        return ()
    shots = []
    for path in sorted(Path(folder).iterdir()):
        extension = path.suffix.lower()
        if path.name.startswith(".") or not path.is_file() or extension not in extensions:
            continue
        name = f"{prefix}/{path.name}"
        shots.append(Shot(static(name), caption_for(path), extension in VIDEO_EXTENSIONS, name))
    return tuple(shots)


def find_gallery(slug: str) -> Gallery:
    """Every shot in the project's static folder (``PROJECT_MEDIA_DIR``/<slug>/shots), possibly none.

    Args:
        slug: The project's slug.
    """
    if not slug or "/" in slug or "\\" in slug or slug.startswith("."):
        return Gallery(())
    return Gallery(find_media(f"{getattr(settings, 'PROJECT_MEDIA_DIR', 'projects')}/{slug}/shots"))


def find_photos() -> tuple[Shot, ...]:
    """The home page's photos: every image in ``HOME_PHOTOS_DIR``, in name order, possibly none."""
    return find_media(getattr(settings, "HOME_PHOTOS_DIR", DEFAULT_HOME_PHOTOS_DIR), IMAGE_EXTENSIONS)
#endregion


#region Reel settings
def parse_reel_settings(data: Any) -> ReelSettings:
    """Check a photo gallery tuner export (``{"look": ..., "peek": {...}, "coverflow": {...}}``) over the defaults.

    Unknown names are ignored, numbers are held within their range and a choice not on its list keeps the default,
    so a hand-edited file can't break the page.
    """
    data = data if isinstance(data, dict) else {}
    look = data.get("look") if data.get("look") in REEL_LOOKS else REEL_LOOKS[0]
    values = dict(REEL_DEFAULTS[look])
    given = data.get(look)
    for name, value in (given.items() if isinstance(given, dict) else ()):
        if name in REEL_NUMBERS and isinstance(value, (int, float)) and not isinstance(value, bool):
            low, high, _, _ = REEL_NUMBERS[name]
            values[name] = min(max(value, low), high)
        elif name in REEL_CHOICES and value in REEL_CHOICES[name]:
            values[name] = value
    return ReelSettings(look, values)


def load_reel_settings() -> ReelSettings:
    """The reel's settings from ``HOME_PHOTOS_SETTINGS`` (content/photo_reel.json); the defaults if it is missing
    or not valid JSON."""
    path = getattr(settings, "HOME_PHOTOS_SETTINGS", None)
    if not path:
        return parse_reel_settings({})
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        data = {}
    except (OSError, ValueError) as error:
        logger.warning("Ignoring %s: %s", path, error)
        data = {}
    return parse_reel_settings(data)
#endregion
