"""Pluggable comment moderation.

Each comment passes through the backends listed in ``settings.COMMENT_MODERATION["BACKENDS"]``: duplicate
detection, local heuristics, then Gemini Decisions. Each backend returns allow, hold or reject with reasons
and labels; the most severe verdict wins, and a reject skips the remaining backends. Allowed comments are
published at once when ``AUTO_APPROVE`` is on; held ones wait in the Django admin; rejected ones are kept,
hidden, so false positives can be found. A failing or missing required backend holds, never publishes.
The honeypot and the rate limit run earlier, in the view, and drop submissions without storing them.

To add a provider, subclass ``ModerationBackend``, implement ``check`` and list it in settings.
"""

from .base import ModerationBackend, ModerationError, ModerationResult, Submission, Verdict
from .pipeline import BackendDecision, ModerationOutcome, Moderator, build_backends, get_moderator

__all__ = [
    "BackendDecision",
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
