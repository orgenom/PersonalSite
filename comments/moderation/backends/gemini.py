"""Comment checks with Google's Gemini Decisions API (model ``gemini-decision-1``).

The API answers closed questions about an input with calibrated probabilities instead of generated text.
One request asks every question in ``rules``; each rule turns its probability into an action.

API reference: https://aistudio.google.com/docs/decisions-api (v1beta at the time of writing).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Final
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..base import ModerationBackend, ModerationError, ModerationResult, Submission, Verdict

#region Constants
DEFAULT_ENDPOINT: Final[str] = "https://generativelanguage.googleapis.com/v1beta/decisions"
DEFAULT_MODEL: Final[str] = "gemini-decision-1"
DEFAULT_TIMEOUT_SECONDS: Final[float] = 6.0
#endregion


#region Rules
@dataclass(frozen=True, slots=True)
class Rule:
    """One yes/no question and what to do with the probability that the answer is yes.

    Attributes:
        id: Question id sent to the API and used in stored scores, e.g. ``"is_spam"``.
        instructions: The question, as the API's ``instructions``.
        true_description: What "yes" means, sent as the API's criteria.
        false_description: What "no" means.
        reject_at: Probability at or above which the comment is rejected; ``None`` never rejects.
        hold_at: Probability at or above which the comment is held for review; ``None`` never holds.
        label: Label added at or above ``label_at``, e.g. ``"question"``; empty adds none.
        label_at: Threshold for ``label``.
    """

    id: str
    instructions: str
    true_description: str
    false_description: str
    reject_at: float | None = None
    hold_at: float | None = None
    label: str = ""
    label_at: float = 0.5

    def question(self) -> dict[str, Any]:
        """The rule as an entry of the request's ``questions`` object."""
        return {
            "type": "noul",
            "instructions": self.instructions,
            "criteria": {"true_description": self.true_description, "false_description": self.false_description},
        }

    def verdict(self, probability: float) -> Verdict:
        """The verdict this rule gives for a probability of "yes"."""
        if self.reject_at is not None and probability >= self.reject_at:
            return Verdict.REJECT
        if self.hold_at is not None and probability >= self.hold_at:
            return Verdict.HOLD
        return Verdict.ALLOW


DEFAULT_RULES: Final[tuple[Rule, ...]] = (
    Rule(
        id="is_abusive",
        instructions="Is this comment abusive or inappropriate to show on a professional portfolio?",
        true_description="Harassment, hate, threats, slurs, sexual content, or personal attacks on anyone.",
        false_description="Civil, even if critical or blunt.",
        reject_at=0.85,
        hold_at=0.4,
    ),
    Rule(
        id="is_spam",
        instructions="Is this comment spam or self-promotion?",
        true_description=(
            "Advertising, SEO or link spam, scams, crypto or casino promotion, generic praise written to "
            "carry a link, or text generated in bulk rather than written by a reader of this page."
        ),
        false_description="A real reader responding to the page, even briefly.",
        reject_at=0.9,
        hold_at=0.5,
    ),
    Rule(
        id="is_off_topic",
        instructions="Is this comment unrelated to the page it was posted on?",
        true_description="About something with no connection to the page's subject or to the author's work.",
        false_description="About the page, its subject, or the author's work.",
        hold_at=0.7,
    ),
    Rule(
        id="is_question",
        instructions="Does this comment ask the author a question that expects an answer?",
        true_description="Asks the author something, directly or indirectly.",
        false_description="States an opinion, thanks, or remark without asking anything.",
        label="question",
    ),
)
#endregion


#region Backend
class GeminiDecisionsBackend(ModerationBackend):
    """Ask Gemini Decisions whether a comment is abusive, spam, off topic, or a question.

    Options:
        api_key: Gemini API key; defaults to the ``GEMINI_API_KEY`` environment variable.
        model: Model name (default ``gemini-decision-1``).
        endpoint: Decisions API URL.
        timeout: Seconds to wait for the API (default 6).
        rules: A list of ``Rule`` objects (or dicts with the same fields) replacing ``DEFAULT_RULES``.
    """

    name = "gemini"

    def __init__(self, **options: Any) -> None:
        super().__init__(**options)
        self.api_key: str = options.get("api_key") or os.environ.get("GEMINI_API_KEY", "")
        self.model: str = options.get("model", DEFAULT_MODEL)
        self.endpoint: str = options.get("endpoint", DEFAULT_ENDPOINT)
        self.timeout: float = float(options.get("timeout", DEFAULT_TIMEOUT_SECONDS))
        rules = options.get("rules", DEFAULT_RULES)
        self.rules: tuple[Rule, ...] = tuple(rule if isinstance(rule, Rule) else Rule(**rule) for rule in rules)

    def is_configured(self) -> bool:
        """Configured when an API key is set."""
        return bool(self.api_key)

    #region Request
    def build_input(self, submission: Submission) -> str:
        """The text the questions are asked about: the page for context, then the comment itself."""
        page = submission.target_title or submission.target_slug
        lines = [f"Page: {page} ({submission.target_type})"]
        if submission.target_summary:
            lines.append(f"Page summary: {submission.target_summary}")
        lines.append("This is a comment a visitor left on a personal software portfolio site.")
        if submission.name:
            lines.append(f"Commenter's name: {submission.name}")
        lines.append(f"Comment:\n{submission.body}")
        return "\n".join(lines)

    def build_request(self, submission: Submission) -> dict[str, Any]:
        """The JSON body for one Decisions call carrying every rule's question."""
        return {
            "model": self.model,
            "input": self.build_input(submission),
            "questions": {rule.id: rule.question() for rule in self.rules},
        }

    def post(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Send the request and return the decoded response.

        Raises:
            ModerationError: On a network error, an HTTP error, or a body that is not JSON.
        """
        request = Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise ModerationError(f"HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ModerationError(f"request failed: {exc}") from exc
        except ValueError as exc:
            raise ModerationError("response was not JSON") from exc
    #endregion

    #region Decision
    def check(self, submission: Submission) -> ModerationResult:
        """Ask every rule's question in one request and apply each rule to its probability."""
        answers = self.post(self.build_request(submission)).get("answers")
        if not isinstance(answers, dict):
            raise ModerationError("response has no answers")

        verdict = Verdict.ALLOW
        reasons: list[str] = []
        labels: set[str] = set()
        scores: dict[str, float] = {}
        for rule in self.rules:
            answer = answers.get(rule.id)
            if not isinstance(answer, dict) or not isinstance(answer.get("noul"), (int, float)):
                raise ModerationError(f"no yes/no answer for {rule.id}")
            probability = float(answer["noul"])
            scores[rule.id] = probability
            if rule.label and probability >= rule.label_at:
                labels.add(rule.label)
            rule_verdict = rule.verdict(probability)
            if rule_verdict is Verdict.ALLOW:
                continue
            reasons.append(f"{rule.id} = {probability:.2f}")
            if rule_verdict.severity > verdict.severity:
                verdict = rule_verdict
        return ModerationResult(verdict=verdict, reasons=tuple(reasons), labels=frozenset(labels), scores=scores)
    #endregion
#endregion
