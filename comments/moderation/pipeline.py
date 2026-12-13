"""Run a comment through every configured moderation backend and combine their answers."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from django.conf import settings
from django.utils.module_loading import import_string

from .base import ModerationBackend, ModerationError, ModerationResult, Submission, Verdict

logger = logging.getLogger(__name__)


#region Outcome
@dataclass(frozen=True, slots=True)
class ModerationOutcome:
    """The combined decision for one submission.

    Attributes:
        verdict: The most severe verdict any backend returned (allow if there were none).
        reasons: Every backend's reasons, prefixed with its name.
        labels: The union of every backend's labels.
        scores: Raw scores keyed by backend name.
    """

    verdict: Verdict = Verdict.ALLOW
    reasons: tuple[str, ...] = ()
    labels: frozenset[str] = frozenset()
    scores: dict[str, Any] = field(default_factory=dict)
#endregion


#region Pipeline
class Moderator:
    """Runs a submission through a list of backends.

    A backend that raises is treated as a hold, so a provider outage sends comments to the admin queue
    instead of publishing them or losing them.

    Args:
        backends: Backends to run, in order.
    """

    def __init__(self, backends: list[ModerationBackend]) -> None:
        self.backends = backends

    def review(self, submission: Submission) -> ModerationOutcome:
        """Return the combined outcome of every configured backend."""
        verdict = Verdict.ALLOW
        reasons: list[str] = []
        labels: set[str] = set()
        scores: dict[str, Any] = {}
        for backend in self.backends:
            if not backend.is_configured():
                logger.warning("Comment moderation backend %s is not configured; skipping it", backend.name)
                continue
            try:
                result = backend.check(submission)
            except ModerationError as exc:
                logger.warning("Comment moderation backend %s failed: %s", backend.name, exc)
                result = ModerationResult(verdict=Verdict.HOLD, reasons=(f"could not check: {exc}",))
            except Exception:  # A buggy backend must not lose the comment.
                logger.exception("Comment moderation backend %s crashed", backend.name)
                result = ModerationResult(verdict=Verdict.HOLD, reasons=("crashed; see the server log",))
            if result.verdict.severity > verdict.severity:
                verdict = result.verdict
            reasons.extend(f"{backend.name}: {reason}" for reason in result.reasons)
            labels |= result.labels
            if result.scores:
                scores[backend.name] = result.scores
        return ModerationOutcome(verdict=verdict, reasons=tuple(reasons), labels=frozenset(labels), scores=scores)


def build_backends(config: list[dict[str, Any]]) -> list[ModerationBackend]:
    """Instantiate backends from ``[{"BACKEND": "dotted.path", "OPTIONS": {...}}, ...]``."""
    backends: list[ModerationBackend] = []
    for entry in config:
        backend_class = import_string(entry["BACKEND"])
        backends.append(backend_class(**entry.get("OPTIONS", {})))
    return backends


@lru_cache(maxsize=1)
def get_moderator() -> Moderator:
    """The moderator built from ``settings.COMMENT_MODERATION["BACKENDS"]``, created once per process."""
    return Moderator(build_backends(settings.COMMENT_MODERATION.get("BACKENDS", [])))
#endregion
