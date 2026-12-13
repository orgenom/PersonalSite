"""Split a content file into its TOML front matter and Markdown body."""

from __future__ import annotations

import re
import tomllib
from typing import Any, Final

from .errors import ContentError

#region Parsing
# Front matter is TOML between two "+++" lines at the very top of the file (Hugo's convention).
# TOML is in the standard library and keeps dates, lists and booleans typed without a YAML dependency.
FRONT_MATTER_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\A\+\+\+[ \t]*\r?\n(?P<meta>.*?)^\+\+\+[ \t]*(?:\r?\n|\Z)(?P<body>.*)\Z",
    re.DOTALL | re.MULTILINE,
)


def split_front_matter(text: str, source: str = "<string>") -> tuple[dict[str, Any], str]:
    """Return the parsed front matter and the Markdown body of a content file.

    Args:
        text: Full text of the file.
        source: Name used in error messages, usually the file path.

    Returns:
        A ``(meta, body)`` pair. ``meta`` is empty when the file has no front matter.

    Raises:
        ContentError: If the front matter is not valid TOML.
    """
    match = FRONT_MATTER_PATTERN.match(text.lstrip("﻿"))
    if match is None:
        return {}, text
    try:
        meta = tomllib.loads(match["meta"])
    except tomllib.TOMLDecodeError as exc:
        raise ContentError(f"{source}: invalid front matter ({exc})") from exc
    return meta, match["body"]
#endregion
