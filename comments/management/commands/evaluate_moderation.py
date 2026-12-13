"""Run the labelled sample comments through the real moderation pipeline and report how it did.

Usage: ``python manage.py evaluate_moderation [--fail-under 0.9] [--verbose]``

This calls the configured backends for real (Gemini included, about one request per sample), so it needs
``GEMINI_API_KEY``. Nothing is saved; the duplicate check is left out because it reads saved comments.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from comments.moderation import Moderator, build_backends
from comments.moderation.backends.duplicates import DuplicateBackend
from comments.moderation.samples import SAMPLES, LabelledSample


class Command(BaseCommand):
    """Score the moderation pipeline against ``comments.moderation.samples.SAMPLES``."""

    help = "Run the labelled sample comments through the moderation pipeline (calls Gemini) and report."

    def add_arguments(self, parser: CommandParser) -> None:
        """``--fail-under`` exits non-zero below a pass rate; ``--verbose`` prints every score."""
        parser.add_argument(
            "--fail-under",
            type=float,
            default=0.0,
            help="Fail below this pass rate (0 to 1).",
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Print each sample's reasons and scores.",
        )

    def build_moderator(self) -> Moderator:
        """The configured pipeline without the duplicate check, which needs saved comments."""
        config = settings.COMMENT_MODERATION
        backends = [
            b
            for b in build_backends(config.get("BACKENDS", []))
            if not isinstance(b, DuplicateBackend)
        ]
        return Moderator(backends, stop_on_reject=config.get("STOP_ON_REJECT", True))

    def handle(self, *args: Any, **options: Any) -> None:
        """Review every sample, print a row each, then the pass rate and the confusion counts."""
        moderator = self.build_moderator()
        passed = 0
        confusion: Counter[tuple[str, str]] = Counter()
        for sample in SAMPLES:
            outcome = moderator.review(sample.submission())
            ok = sample.passes(outcome.verdict)
            passed += ok
            confusion[(sample.expected.value, outcome.verdict.value)] += 1
            self.stdout.write(self.row(sample, outcome.verdict.value, ok))
            if options["verbose"] or not ok:
                self.stdout.write(f"      reasons: {'; '.join(outcome.reasons) or '-'}")
                self.stdout.write(f"      scores:  {outcome.scores}")

        rate = passed / len(SAMPLES)
        self.stdout.write(f"\n{passed}/{len(SAMPLES)} passed ({rate:.0%})")
        self.stdout.write(
            "expected -> got: "
            + ", ".join(
                f"{expected}->{got} x{count}"
                for (expected, got), count in sorted(confusion.items())
            )
        )
        if rate < options["fail_under"]:
            raise CommandError(
                f"pass rate {rate:.0%} is under {options['fail_under']:.0%}"
            )

    def row(self, sample: LabelledSample, got: str, ok: bool) -> str:
        """One aligned result line: pass mark, category, expected and actual verdicts, start of the text."""
        mark = self.style.SUCCESS("ok  ") if ok else self.style.ERROR("MISS")
        text = sample.body if len(sample.body) <= 60 else sample.body[:57] + "..."
        return f"{mark} {sample.category:<12} want {sample.expected.value:<6} got {got:<6} {text}"
