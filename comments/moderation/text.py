"""Text clean-up shared by the local checks, so look-alike characters cannot slip past them."""

from __future__ import annotations

import re
import unicodedata

#region Normalising
# Zero-width and bidirectional control characters, used to split words so filters miss them.
INVISIBLE = re.compile(r"[​-‏‪-‮⁠-⁤﻿]")
WHITESPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Fold a comment for comparison: NFKC (full-width and styled letters to plain), invisible characters
    removed, case folded and whitespace collapsed.

    Args:
        text: Raw comment text.

    Returns:
        The folded text. Only used for checks; the comment is stored as written.
    """
    folded = unicodedata.normalize("NFKC", text)
    folded = INVISIBLE.sub("", folded).casefold()
    return WHITESPACE.sub(" ", folded).strip()
#endregion
