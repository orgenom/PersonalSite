"""Find a project's screenshots and clips in ``static/projects/<slug>/shots/``.

Drop image or video files in that folder and the project page shows them; nothing to list in front matter.
Files show in name order, so a number prefix sets the order, and the rest of the name is the caption::

    static/projects/praxis/shots/01-library.png       → "Library"
    static/projects/praxis/shots/02-match-stats.webp  → "Match stats"
    static/projects/grand-adventure/shots/03-oil-fire.mp4  (videos play muted, on a loop)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

#region Configuration
IMAGE_EXTENSIONS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif")
VIDEO_EXTENSIONS: tuple[str, ...] = (".mp4", ".webm")
PREVIEW_COUNT = 5  # Thumbnails on the project page before the "+N more" tile.
ORDER_PREFIX = re.compile(r"^\d+[-_ .]*")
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
#endregion


#region Lookup
def caption_for(path: Path) -> str:
    """A caption from a file name: the order prefix dropped, dashes and underscores as spaces.

    Example: ``02-match_stats.png`` gives ``"Match stats"``.
    """
    words = ORDER_PREFIX.sub("", path.stem).replace("-", " ").replace("_", " ").strip()
    return (words[:1].upper() + words[1:]) if words else path.stem


def find_gallery(slug: str) -> Gallery:
    """Every shot in the project's static folder (``PROJECT_MEDIA_DIR``/<slug>/shots), possibly none.

    Args:
        slug: The project's slug.
    """
    if not slug or "/" in slug or "\\" in slug or slug.startswith("."):
        return Gallery(())
    prefix = f"{getattr(settings, 'PROJECT_MEDIA_DIR', 'projects')}/{slug}/shots"
    folder = finders.find(prefix)
    if not folder or not Path(folder).is_dir():
        return Gallery(())
    shots = []
    for path in sorted(Path(folder).iterdir()):
        extension = path.suffix.lower()
        if path.name.startswith(".") or extension not in IMAGE_EXTENSIONS + VIDEO_EXTENSIONS:
            continue
        name = f"{prefix}/{path.name}"
        shots.append(Shot(static(name), caption_for(path), extension in VIDEO_EXTENSIONS, name))
    return Gallery(tuple(shots))
#endregion
