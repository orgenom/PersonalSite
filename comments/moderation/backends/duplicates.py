"""Reject a comment identical to one posted recently: copy-paste floods and double submits."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.utils import timezone

from ..base import ModerationBackend, ModerationResult, Submission, Verdict
from ..text import normalize


class DuplicateBackend(ModerationBackend):
    """Compares the comment with every comment stored in the last ``window_hours``, on any page.

    The comparison uses folded text, so case, spacing and look-alike characters don't make a copy new.
    Comments shorter than ``min_length`` are never treated as duplicates ("thanks!" can be said twice).

    Options:
        window_hours: How far back to look (default 24).
        min_length: Shortest folded comment that counts (default 20).
        max_recent: Most recent comments to compare against (default 500).
    """

    name = "duplicates"

    def __init__(self, **options: Any) -> None:
        super().__init__(**options)
        self.window_hours: float = float(options.get("window_hours", 24))
        self.min_length: int = int(options.get("min_length", 20))
        self.max_recent: int = int(options.get("max_recent", 500))

    def check(self, submission: Submission) -> ModerationResult:
        """Reject when the same text was already posted within the window."""
        # Imported here so the moderation package loads without the app registry.
        from comments.models import Comment

        text = normalize(submission.body)
        if len(text) < self.min_length:
            return ModerationResult()
        since = timezone.now() - timedelta(hours=self.window_hours)
        recent = Comment.objects.filter(created_at__gte=since).order_by("-created_at")
        recent_bodies = recent.values_list("body", flat=True)[: self.max_recent]
        if any(normalize(body) == text for body in recent_bodies):
            return ModerationResult(
                Verdict.REJECT,
                (f"same text posted in the last {self.window_hours:g}h",),
                frozenset({"duplicate"}),
            )
        return ModerationResult()
