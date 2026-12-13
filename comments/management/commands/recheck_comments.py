"""Moderate held comments again: the ones a provider outage or rate limit kept from being checked.

Usage: ``python manage.py recheck_comments [--all-pending]``

Safe to run on a schedule (e.g. every 15 minutes from cron on the host): comments held for their content
stay held unless ``--all-pending`` is given, and approved or rejected comments are never touched.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from comments.models import Comment, Status
from comments.services import recheck, was_unchecked


class Command(BaseCommand):
    """Re-run moderation on pending comments."""

    help = (
        "Moderate pending comments again (by default only those a failed check held)."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        """``--all-pending`` also re-checks comments held for their content."""
        parser.add_argument(
            "--all-pending", action="store_true", help="Re-check every pending comment."
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Re-check the selected comments and print how many ended up in each status."""
        pending = Comment.objects.filter(status=Status.PENDING)
        selected = [c for c in pending if options["all_pending"] or was_unchecked(c)]
        counts = Counter(recheck(comment).status for comment in selected)
        self.stdout.write(
            f"Re-checked {len(selected)} comment(s): {counts[Status.APPROVED]} published, "
            f"{counts[Status.REJECTED]} rejected, {counts[Status.PENDING]} still held."
        )
