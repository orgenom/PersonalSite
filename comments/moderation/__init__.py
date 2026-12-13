"""Pluggable comment moderation.

Each comment passes through the backends listed in ``settings.COMMENT_MODERATION["BACKENDS"]``. Each
backend returns allow, hold or reject with reasons and labels; the most severe verdict wins. Held and
allowed comments wait in the Django admin for approval unless ``AUTO_APPROVE`` is on; rejected ones are
kept, hidden, so they can be reviewed.

To add a provider, subclass ``ModerationBackend``, implement ``check`` and list it in settings.
"""

from .base import ModerationBackend, ModerationError, ModerationResult, Submission, Verdict
from .pipeline import ModerationOutcome, Moderator, build_backends, get_moderator

__all__ = [
    "ModerationBackend",
    "ModerationError",
    "ModerationOutcome",
    "ModerationResult",
    "Moderator",
    "Submission",
    "Verdict",
    "build_backends",
    "get_moderator",
]
