"""Run a comment through every configured moderation backend and combine their answers."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from django.conf import settings
from django.utils.module_loading import import_string

from .base import (
    ModerationBackend,
    ModerationError,
    ModerationResult,
    Submission,
    Verdict,
)

logger = logging.getLogger(__name__)


# region Outcome
@dataclass(frozen=True, slots=True)
class BackendDecision:
    """What one backend decided, for the log.

    Attributes:
        name: The backend's name.
        verdict: Its verdict, or ``None`` when it was skipped.
        elapsed_ms: How long it took.
        note: Why it was skipped or failed, empty otherwise.
    """

    name: str
    verdict: Verdict | None
    elapsed_ms: int = 0
    note: str = ""

    def __str__(self) -> str:
        """``gemini=allow(412ms)``, or ``gemini=skipped(not configured)``."""
        if self.verdict is None:
            return f"{self.name}=skipped({self.note})"
        return f"{self.name}={self.verdict.value}({self.elapsed_ms}ms{', ' + self.note if self.note else ''})"


@dataclass(frozen=True, slots=True)
class ModerationOutcome:
    """The combined decision for one submission.

    Attributes:
        verdict: The most severe verdict any backend returned (allow if there were none).
        reasons: Every backend's reasons, prefixed with its name.
        labels: The union of every backend's labels.
        scores: Raw scores keyed by backend name.
        decisions: Each backend's own verdict and timing, in the order they ran.
    """

    verdict: Verdict = Verdict.ALLOW
    reasons: tuple[str, ...] = ()
    labels: frozenset[str] = frozenset()
    scores: dict[str, Any] = field(default_factory=dict)
    decisions: tuple[BackendDecision, ...] = ()


# endregion


# region Pipeline
class Moderator:
    """Runs a submission through a list of backends.

    Fail-safe rules: a backend that raises is treated as a hold, and so is a required backend that is not
    configured, so a provider outage or a missing key sends comments to the admin queue instead of
    publishing them or losing them. Once a backend rejects, later (slower, paid) backends are skipped.

    Args:
        backends: Backends to run, in order: cheap local checks first.
        stop_on_reject: Skip the remaining backends once one rejects (default True).
    """

    def __init__(
        self, backends: list[ModerationBackend], stop_on_reject: bool = True
    ) -> None:
        self.backends = backends
        self.stop_on_reject = stop_on_reject

    def review(self, submission: Submission) -> ModerationOutcome:
        """Return the combined outcome of every configured backend, and log it."""
        verdict = Verdict.ALLOW
        reasons: list[str] = []
        labels: set[str] = set()
        scores: dict[str, Any] = {}
        decisions: list[BackendDecision] = []
        for backend in self.backends:
            if self.stop_on_reject and verdict is Verdict.REJECT:
                decisions.append(
                    BackendDecision(backend.name, None, note="already rejected")
                )
                continue
            started = time.perf_counter()
            result, note = self._run(backend, submission)
            elapsed_ms = round((time.perf_counter() - started) * 1000)
            if result is None:
                decisions.append(BackendDecision(backend.name, None, note=note))
                continue
            decisions.append(
                BackendDecision(backend.name, result.verdict, elapsed_ms, note)
            )
            if result.verdict.severity > verdict.severity:
                verdict = result.verdict
            reasons.extend(f"{backend.name}: {reason}" for reason in result.reasons)
            labels |= result.labels
            if result.scores:
                scores[backend.name] = result.scores
        outcome = ModerationOutcome(
            verdict, tuple(reasons), frozenset(labels), scores, tuple(decisions)
        )
        log_outcome(submission, outcome)
        return outcome

    @staticmethod
    def _run(
        backend: ModerationBackend, submission: Submission
    ) -> tuple[ModerationResult | None, str]:
        """Run one backend; ``(None, note)`` when it was skipped, a hold when it failed."""
        if not backend.is_configured():
            if backend.required:
                logger.error(
                    "Required comment moderation backend %s is not configured; holding",
                    backend.name,
                )
                return ModerationResult(
                    Verdict.HOLD, ("not configured; held until it is",)
                ), "not configured"
            logger.warning(
                "Comment moderation backend %s is not configured; skipping it",
                backend.name,
            )
            return None, "not configured"
        try:
            return backend.check(submission), ""
        except ModerationError as exc:
            logger.warning(
                "Comment moderation backend %s failed: %s", backend.name, exc
            )
            return ModerationResult(
                Verdict.HOLD, (f"could not check: {exc}",)
            ), "failed"
        except Exception:  # A buggy backend must not lose the comment.
            logger.exception("Comment moderation backend %s crashed", backend.name)
            return ModerationResult(
                Verdict.HOLD, ("crashed; see the server log",)
            ), "crashed"


def log_outcome(submission: Submission, outcome: ModerationOutcome) -> None:
    """One INFO line per comment: the page, the verdict, each backend's verdict and the reasons.

    The comment text is not logged; held and rejected comments are kept in the admin with their reasons.
    """
    logger.info(
        "comment on %s/%s (%d chars): %s [%s] %s",
        submission.target_type or "-",
        submission.target_slug or "-",
        len(submission.body),
        outcome.verdict.value.upper(),
        " ".join(str(decision) for decision in outcome.decisions),
        "; ".join(outcome.reasons) or "no reasons",
    )


def build_backends(config: list[dict[str, Any]]) -> list[ModerationBackend]:
    """Instantiate backends from ``[{"BACKEND": "dotted.path", "OPTIONS": {...}}, ...]``."""
    backends: list[ModerationBackend] = []
    for entry in config:
        backend_class = import_string(entry["BACKEND"])
        backends.append(backend_class(**entry.get("OPTIONS", {})))
    return backends


@lru_cache(maxsize=1)
def get_moderator() -> Moderator:
    """The moderator built from ``settings.COMMENT_MODERATION``, created once per process."""
    config = settings.COMMENT_MODERATION
    return Moderator(
        build_backends(config.get("BACKENDS", [])),
        stop_on_reject=config.get("STOP_ON_REJECT", True),
    )


# endregion
