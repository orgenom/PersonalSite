"""Local checks that need no network: link counts, banned words, and a question-mark label."""

from __future__ import annotations

import re
from typing import Any

from ..base import ModerationBackend, ModerationResult, Submission, Verdict

LINK = re.compile(r"https?://|www\.", re.IGNORECASE)


class HeuristicBackend(ModerationBackend):
    """Cheap rules that run before any API call.

    Options:
        max_links: More links than this holds the comment (default 2).
        banned_words: Case-insensitive words or phrases that reject the comment outright.
        label_questions: Label comments containing ``?`` as questions (default True). An AI backend's
            own question label is usually better; this is the fallback when none is configured.
    """

    name = "heuristics"

    def __init__(self, **options: Any) -> None:
        super().__init__(**options)
        self.max_links: int = int(options.get("max_links", 2))
        self.banned_words: list[str] = [w.lower() for w in options.get("banned_words", [])]
        self.label_questions: bool = bool(options.get("label_questions", True))

    def check(self, submission: Submission) -> ModerationResult:
        """Reject banned words, hold link-heavy comments, label questions."""
        text = submission.body.lower()
        links = len(LINK.findall(submission.body))
        labels = frozenset({"question"}) if self.label_questions and "?" in submission.body else frozenset()
        scores = {"links": links}
        banned = [word for word in self.banned_words if word in text]
        if banned:
            return ModerationResult(Verdict.REJECT, (f"banned words: {', '.join(banned)}",), labels, scores)
        if links > self.max_links:
            return ModerationResult(Verdict.HOLD, (f"{links} links (limit {self.max_links})",), labels, scores)
        return ModerationResult(Verdict.ALLOW, (), labels, scores)
