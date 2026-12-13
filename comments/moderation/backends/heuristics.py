"""Local checks that need no network: links, link markup, banned words, contact details, shouting and
character floods, plus a question-mark label.

Each check is a small method returning a ``Finding`` or ``None``; ``CHECKS`` lists them in order, and the
``checks`` option can turn some off. To add one, write a ``check_<name>`` method and add its name.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final

from ..base import ModerationBackend, ModerationResult, Submission, Verdict
from ..text import normalize

# region Patterns
# One match per link: a full URL is consumed whole, so its host is not counted a second time.
LINK = re.compile(
    r"https?://\S+|www\.\S+"
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|io|xyz|ru|top|info|biz|shop|online|site|click|link|live)\b(?:/\S*)?",
    re.IGNORECASE,
)
# BBCode and HTML links: real readers of a plain-text comment box don't write these; spam kits do.
LINK_MARKUP = re.compile(r"\[url[=\]]|\[link[=\]]|<a\s+href", re.IGNORECASE)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PHONE = re.compile(
    r"(?:\+\d{1,3}[\s.-]?)?\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b|\+\d[\d\s().-]{8,}\d"
)
CHARACTER_FLOOD = re.compile(r"(\S)\1{11,}")
# endregion


# region Findings
@dataclass(frozen=True, slots=True)
class Finding:
    """What one check found.

    Attributes:
        verdict: Hold or reject.
        reason: Shown in the admin.
        label: Optional label to add, e.g. ``"contact-details"``.
    """

    verdict: Verdict
    reason: str
    label: str = ""


# endregion


# region Backend
class HeuristicBackend(ModerationBackend):
    """Cheap rules that run before any API call.

    Options:
        max_links: More links than this holds the comment (default 2).
        reject_links: More links than this rejects it outright (default 5).
        banned_words: Case-insensitive whole words or phrases that reject the comment outright. Matched
            after Unicode folding, so full-width or zero-width tricks don't hide them.
        hold_contact_details: Hold comments containing an email address or phone number (default True),
            so nobody's contact details are published without a look.
        shouting_ratio: Hold comments with at least 20 letters of which this share is upper case
            (default 0.7); ``None`` turns it off.
        label_questions: Label comments containing ``?`` as questions (default True). An AI backend's
            own question label is usually better; this is the fallback when none is configured.
        checks: Names of the checks to run (default all of ``CHECKS``).
    """

    name = "heuristics"

    CHECKS: Final[tuple[str, ...]] = (
        "banned_words",
        "link_markup",
        "links",
        "contact_details",
        "shouting",
        "character_flood",
    )

    def __init__(self, **options: Any) -> None:
        super().__init__(**options)
        self.max_links: int = int(options.get("max_links", 2))
        self.reject_links: int = int(options.get("reject_links", 5))
        self.banned_words: list[str] = [
            normalize(word) for word in options.get("banned_words", [])
        ]
        self.hold_contact_details: bool = bool(
            options.get("hold_contact_details", True)
        )
        ratio = options.get("shouting_ratio", 0.7)
        self.shouting_ratio: float | None = None if ratio is None else float(ratio)
        self.label_questions: bool = bool(options.get("label_questions", True))
        self.checks: tuple[str, ...] = tuple(options.get("checks", self.CHECKS))
        self._banned = (
            re.compile(
                r"\b(?:"
                + "|".join(re.escape(word) for word in self.banned_words)
                + r")\b"
            )
            if self.banned_words
            else None
        )

    def check(self, submission: Submission) -> ModerationResult:
        """Run every enabled check; the most severe finding sets the verdict."""
        findings = [
            finding
            for name in self.checks
            if (finding := getattr(self, f"check_{name}")(submission))
        ]
        verdict = max(
            (finding.verdict for finding in findings),
            key=lambda v: v.severity,
            default=Verdict.ALLOW,
        )
        labels = {finding.label for finding in findings if finding.label}
        if self.label_questions and "?" in submission.body:
            labels.add("question")
        scores = {"links": len(LINK.findall(submission.body))}
        return ModerationResult(
            verdict,
            tuple(finding.reason for finding in findings),
            frozenset(labels),
            scores,
        )

    # region Checks
    def check_banned_words(self, submission: Submission) -> Finding | None:
        """Reject a comment containing a banned word or phrase."""
        if self._banned is None:
            return None
        found = sorted(set(self._banned.findall(normalize(submission.body))))
        return (
            Finding(Verdict.REJECT, f"banned words: {', '.join(found)}")
            if found
            else None
        )

    def check_link_markup(self, submission: Submission) -> Finding | None:
        """Reject BBCode or HTML links, which only spam kits put in a plain-text box."""
        if LINK_MARKUP.search(submission.body):
            return Finding(Verdict.REJECT, "link markup (BBCode or HTML)", "spam")
        return None

    def check_links(self, submission: Submission) -> Finding | None:
        """Hold comments with more than ``max_links`` links; reject above ``reject_links``."""
        links = len(LINK.findall(submission.body))
        if links > self.reject_links:
            return Finding(
                Verdict.REJECT,
                f"{links} links (reject above {self.reject_links})",
                "spam",
            )
        if links > self.max_links:
            return Finding(Verdict.HOLD, f"{links} links (limit {self.max_links})")
        return None

    def check_contact_details(self, submission: Submission) -> Finding | None:
        """Hold comments that contain an email address or a phone number."""
        if not self.hold_contact_details:
            return None
        if EMAIL.search(submission.body) or PHONE.search(submission.body):
            return Finding(
                Verdict.HOLD,
                "contains an email address or phone number",
                "contact-details",
            )
        return None

    def check_shouting(self, submission: Submission) -> Finding | None:
        """Hold comments written mostly in capitals."""
        letters = [char for char in submission.body if char.isalpha()]
        if self.shouting_ratio is None or len(letters) < 20:
            return None
        upper = sum(1 for char in letters if char.isupper()) / len(letters)
        return (
            Finding(Verdict.HOLD, f"{upper:.0%} capitals")
            if upper >= self.shouting_ratio
            else None
        )

    def check_character_flood(self, submission: Submission) -> Finding | None:
        """Hold comments with one character repeated a dozen or more times in a row."""
        match = CHARACTER_FLOOD.search(submission.body)
        return (
            Finding(
                Verdict.HOLD, f"'{match.group(1)}' repeated {len(match.group(0))} times"
            )
            if match
            else None
        )

    # endregion


# endregion
