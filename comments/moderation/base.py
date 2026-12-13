"""The moderation contract: what a backend receives and what it returns."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


#region Verdicts
class Verdict(StrEnum):
    """A backend's decision. When backends disagree, the most severe verdict wins."""

    ALLOW = "allow"
    HOLD = "hold"
    REJECT = "reject"

    @property
    def severity(self) -> int:
        """0 for allow, 1 for hold, 2 for reject."""
        return list(Verdict).index(self)
#endregion


#region Data definitions
@dataclass(frozen=True, slots=True)
class Submission:
    """A comment as moderation sees it, before anything is saved.

    Attributes:
        body: The comment text.
        name: Name the visitor gave, possibly empty.
        target_type: Content type name, ``"posts"`` or ``"projects"``.
        target_slug: Slug of the post or project.
        target_title: Title of the page, so backends can judge whether the comment is on topic.
        target_summary: The page's one-line summary, for the same reason.
    """

    body: str
    name: str = ""
    target_type: str = ""
    target_slug: str = ""
    target_title: str = ""
    target_summary: str = ""


@dataclass(frozen=True, slots=True)
class ModerationResult:
    """One backend's answer.

    Attributes:
        verdict: Allow, hold for review, or reject.
        reasons: Human-readable reasons, shown in the admin.
        labels: Tags such as ``"question"`` that describe the comment without judging it.
        scores: Raw numbers from the backend, kept for tuning thresholds later.
    """

    verdict: Verdict = Verdict.ALLOW
    reasons: tuple[str, ...] = ()
    labels: frozenset[str] = frozenset()
    scores: dict[str, Any] = field(default_factory=dict)
#endregion


#region Backends
class ModerationError(Exception):
    """Raised by a backend that could not reach a decision (network error, bad response)."""


class ModerationBackend(ABC):
    """Base class for moderation backends.

    A backend is configured in ``settings.COMMENT_MODERATION["BACKENDS"]`` with its dotted path and an
    ``OPTIONS`` dict, which is passed to ``__init__`` as keyword arguments. Implement ``check``; override
    ``is_configured`` when the backend needs something (an API key) that may be missing.

    Every backend accepts the ``required`` option. A required backend that is not configured holds every
    comment instead of being skipped, so a missing API key can never publish comments unchecked.
    """

    #: Short name used in reasons and stored scores; defaults to the class name.
    name: str = ""

    def __init__(self, **options: Any) -> None:
        self.options = options
        self.required: bool = bool(options.get("required", False))
        if not self.name:
            self.name = type(self).__name__

    def is_configured(self) -> bool:
        """Whether the backend can run; unconfigured backends are skipped with a warning."""
        return True

    @abstractmethod
    def check(self, submission: Submission) -> ModerationResult:
        """Judge one submission.

        Raises:
            ModerationError: When no decision could be made; the pipeline then holds the comment.
        """
#endregion
