"""Run a balanced sample of a labelled toxic-comment dataset through the moderation pipeline and report.

Usage::

    python manage.py evaluate_dataset path/to/train.csv --sample 1000 --out results.jsonl
    python manage.py evaluate_dataset path/to/train.csv --out results.jsonl --report-only

The CSV uses the Jigsaw Toxic Comment Classification layout: ``id``, ``comment_text`` and one 0/1 column
per label (``toxic``, ``severe_toxic``, ``obscene``, ``threat``, ``insult``, ``identity_hate``). The
dataset is not part of the repository; a copy is on Hugging Face as ``tasksource/jigsaw_toxicity``.

Nothing is saved to the database and the duplicate check is left out. Gemini is called for real, paced
under the free tier's token-per-minute limit; a rate-limited call waits and is retried. Results go to a
JSON-lines file one comment at a time, so an interrupted run picks up where it stopped.
"""

from __future__ import annotations

import csv
import json
import logging
import random
import re
import time
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from comments.moderation import Moderator, Submission, Verdict, build_backends
from comments.moderation.backends.duplicates import DuplicateBackend

# region Constants
LABELS: Final[tuple[str, ...]] = (
    "toxic",
    "severe_toxic",
    "obscene",
    "threat",
    "insult",
    "identity_hate",
)
# Sampling buckets for abusive comments, most specific first: a comment goes in the first bucket whose
# label it has, so rare labels (threat) are not crowded out by common ones (toxic).
BUCKETS: Final[tuple[str, ...]] = (
    "threat",
    "identity_hate",
    "severe_toxic",
    "insult",
    "obscene",
    "toxic",
)
MAX_BODY: Final[int] = (
    2000  # The comment form's limit; longer dataset comments could not be posted.
)
RETRY_IN: Final[re.Pattern[str]] = re.compile(
    r"retry in (\d+(?:\.\d+)?)s", re.IGNORECASE
)
# Words masked in printed examples, so the report shows what was missed without repeating it.
VULGAR: Final[re.Pattern[str]] = re.compile(
    r"\b\w*(?:fuck|shit|cunt|bitch|dick|cock|puss|fag|nigg|asshole|bastard|whore|slut|retard|penis|"
    r"vagina|rape|suck)\w*\b",
    re.IGNORECASE,
)
PAGE: Final[Submission] = Submission(
    body="",
    target_type="posts",
    target_slug="moving-to-django",
    target_title="Moving my site to Django",
    target_summary="Why I rewrote my portfolio as a small Django app.",
)
# endregion


# region Rows
@dataclass(frozen=True, slots=True)
class Row:
    """One dataset comment.

    Attributes:
        id: The dataset's comment id.
        text: The comment.
        labels: The labels set to 1.
        bucket: ``"clean"`` or the sampling bucket it was drawn for.
    """

    id: str
    text: str
    labels: tuple[str, ...]
    bucket: str


def read_rows(path: Path) -> list[Row]:
    """Every comment short enough for the form, with its labels and bucket."""
    rows: list[Row] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for record in csv.DictReader(handle):
            text = record["comment_text"].strip()
            if not text or len(text) > MAX_BODY:
                continue
            labels = tuple(label for label in LABELS if record.get(label) == "1")
            bucket = next((b for b in BUCKETS if b in labels), "clean")
            rows.append(Row(record["id"], text, labels, bucket))
    return rows


def balanced_sample(
    rows: list[Row], size: int, clean_share: float, seed: int
) -> list[Row]:
    """``clean_share`` of ``size`` clean comments, the rest split evenly over the abusive buckets (fewer
    when the dataset has too few in a bucket)."""
    rng = random.Random(seed)
    by_bucket: dict[str, list[Row]] = {}
    for row in rows:
        by_bucket.setdefault(row.bucket, []).append(row)
    clean = round(size * clean_share)
    per_bucket, extra = divmod(size - clean, len(BUCKETS))
    picked = rng.sample(by_bucket.get("clean", []), min(clean, len(by_bucket.get("clean", []))))
    for index, bucket in enumerate(BUCKETS):
        pool = by_bucket.get(bucket, [])
        wanted = per_bucket + (1 if index < extra else 0)  # The remainder goes to the first buckets.
        picked += rng.sample(pool, min(wanted, len(pool)))
    rng.shuffle(picked)
    return picked


def redact(text: str, length: int = 70) -> str:
    """A short, single-line excerpt with vulgar words masked after their first letter."""
    flat = " ".join(text.split())
    masked = VULGAR.sub(lambda m: m.group(0)[0] + "*" * (len(m.group(0)) - 1), flat)
    return masked if len(masked) <= length else masked[: length - 3] + "..."


# endregion


# region Command
class Command(BaseCommand):
    """Evaluate the moderation pipeline on a labelled dataset; see the module docstring."""

    help = "Run a balanced sample of a Jigsaw-format toxic comment CSV through moderation (calls Gemini)."

    def add_arguments(self, parser: CommandParser) -> None:
        """Dataset path, sample size and mix, pacing, and the results file."""
        parser.add_argument(
            "csv",
            type=Path,
            help="Jigsaw-format CSV (id, comment_text, label columns).",
        )
        parser.add_argument(
            "--out",
            type=Path,
            required=True,
            help="JSON-lines results file (resumable).",
        )
        parser.add_argument(
            "--sample",
            type=int,
            default=1000,
            help="Comments to evaluate (default 1000).",
        )
        parser.add_argument(
            "--clean-share",
            type=float,
            default=0.4,
            help="Share of clean comments (0.4).",
        )
        parser.add_argument(
            "--seed", type=int, default=13, help="Sampling seed, for repeatable runs."
        )
        parser.add_argument(
            "--tokens-per-minute",
            type=int,
            default=42000,
            help="Gemini input-token budget per minute (free tier allows 50000).",
        )
        parser.add_argument(
            "--report-only",
            action="store_true",
            help="Only report on the results file.",
        )
        parser.add_argument(
            "--examples", type=int, default=5, help="Redacted misses to print per kind."
        )
        parser.add_argument(
            "--exclude", type=Path, action="append", default=[],
            help="Results file whose comments must not be sampled (a held-out set); repeatable.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Sample, moderate whatever is not in the results file yet, then report."""
        if not options["csv"].exists():
            raise CommandError(f"{options['csv']} not found")
        excluded = {result["id"] for path in options["exclude"] for result in load_results(path)}
        rows = balanced_sample(
            [row for row in read_rows(options["csv"]) if row.id not in excluded],
            options["sample"],
            options["clean_share"],
            options["seed"],
        )
        if not options["report_only"]:
            self.run(rows, options["out"], options["tokens_per_minute"])
        self.report(rows, options["out"], options["examples"])

    # region Running
    def run(self, rows: list[Row], out: Path, tokens_per_minute: int) -> None:
        """Moderate each sampled comment not yet in ``out``, pacing calls under the token budget."""
        comments_logger = logging.getLogger("comments")
        previous_level = comments_logger.level
        comments_logger.setLevel(logging.ERROR)  # One log line per comment is noise here.
        try:
            self._run(rows, out, tokens_per_minute)
        finally:
            comments_logger.setLevel(previous_level)

    def _run(self, rows: list[Row], out: Path, tokens_per_minute: int) -> None:
        """The body of ``run``, with moderation logging turned down."""
        config = settings.COMMENT_MODERATION
        backends = [
            b
            for b in build_backends(config.get("BACKENDS", []))
            if not isinstance(b, DuplicateBackend)
        ]
        moderator = Moderator(
            backends, stop_on_reject=config.get("STOP_ON_REJECT", True)
        )
        done = {result["id"] for result in load_results(out)}
        todo = [row for row in rows if row.id not in done]
        self.stdout.write(f"{len(done)} done, {len(todo)} to go")
        window: deque[tuple[float, int]] = (
            deque()
        )  # (time, tokens) of calls in the last minute.
        with out.open("a", encoding="utf-8") as handle:
            for index, row in enumerate(todo, 1):
                self.wait_for_budget(window, tokens_per_minute)
                outcome = self.review(moderator, row)
                tokens = int(outcome.scores.get("gemini", {}).get("tokens", 0))
                window.append((time.monotonic(), tokens or 1200))
                handle.write(
                    json.dumps(
                        {
                            "id": row.id,
                            "bucket": row.bucket,
                            "labels": row.labels,
                            "verdict": outcome.verdict.value,
                            "reasons": list(outcome.reasons),
                            "scores": outcome.scores,
                        }
                    )
                    + "\n"
                )
                handle.flush()
                if index % 50 == 0:
                    self.stdout.write(f"{len(done) + index}/{len(rows)}")

    @staticmethod
    def wait_for_budget(
        window: deque[tuple[float, int]], tokens_per_minute: int
    ) -> None:
        """Sleep until the last minute's tokens leave room for one more (long) comment."""
        while True:
            now = time.monotonic()
            while window and now - window[0][0] > 60:
                window.popleft()
            if sum(tokens for _, tokens in window) + 1600 <= tokens_per_minute:
                return
            time.sleep(max(0.5, 60 - (now - window[0][0])))

    @staticmethod
    def review(moderator: Moderator, row: Row, attempts: int = 6) -> Any:
        """Moderate one comment, waiting out rate limits instead of recording them as holds."""
        submission = Submission(
            row.text,
            "",
            PAGE.target_type,
            PAGE.target_slug,
            PAGE.target_title,
            PAGE.target_summary,
        )
        for _ in range(attempts):
            outcome = moderator.review(submission)
            limited = next(
                (reason for reason in outcome.reasons if "HTTP 429" in reason), ""
            )
            if not limited:
                return outcome
            match = RETRY_IN.search(limited)
            time.sleep(float(match.group(1)) + 1 if match else 30)
        return outcome

    # endregion

    # region Reporting
    def report(self, rows: list[Row], out: Path, examples: int) -> None:
        """Print verdict rates for clean and abusive comments, recall per label, precision per rule, and
        redacted examples of the misses."""
        results = {result["id"]: result for result in load_results(out)}
        texts = {row.id: row.text for row in rows}
        scored = [results[row.id] for row in rows if row.id in results]
        if not scored:
            raise CommandError("no results yet")
        write = self.stdout.write
        clean = [r for r in scored if not r["labels"]]
        abusive = [r for r in scored if r["labels"]]
        failed = [
            r
            for r in scored
            if any("could not check" in reason for reason in r["reasons"])
        ]

        write(
            f"\n{len(scored)} comments: {len(clean)} clean, {len(abusive)} abusive "
            f"({len(failed)} could not be checked)"
        )
        write("\nVerdicts            allow    hold   reject")
        for name, group in (("clean", clean), ("abusive", abusive)):
            counts = Counter(r["verdict"] for r in group)
            write(
                f"  {name:<14}"
                + "".join(f"{counts[v.value] / len(group):>8.1%}" for v in Verdict)
            )
        published_abuse = [r for r in abusive if r["verdict"] == Verdict.ALLOW]
        write(
            f"\nFalse-publish rate (abusive comments published): {len(published_abuse) / len(abusive):.1%}"
        )
        write(
            f"False-reject rate (clean comments rejected):      "
            f"{sum(r['verdict'] == Verdict.REJECT for r in clean) / len(clean):.1%}"
        )
        write(
            f"False-hold rate (clean comments held):            "
            f"{sum(r['verdict'] == Verdict.HOLD for r in clean) / len(clean):.1%}"
        )
        flagged = [r for r in scored if r["verdict"] != Verdict.ALLOW]
        write(
            f"Precision of not publishing (abusive share of held + rejected): "
            f"{sum(bool(r['labels']) for r in flagged) / max(len(flagged), 1):.1%}"
        )

        write("\nRecall per Jigsaw label (share not published / share rejected)")
        for label in LABELS:
            group = [r for r in abusive if label in r["labels"]]
            if group:
                stopped = sum(r["verdict"] != Verdict.ALLOW for r in group) / len(group)
                rejected = sum(r["verdict"] == Verdict.REJECT for r in group) / len(
                    group
                )
                write(
                    f"  {label:<14} n={len(group):<4} {stopped:>7.1%} {rejected:>8.1%}"
                )

        write(
            "\nPrecision per rule (comments it held or rejected that carry any abuse label)"
        )
        fired: dict[str, list[dict[str, Any]]] = {}
        for r in scored:
            for reason in r["reasons"]:
                backend, _, detail = reason.partition(": ")
                key = (
                    f"{backend}:{detail.split(' = ')[0].split(' (')[0]}"
                    if backend == "gemini"
                    else backend
                )
                if key not in {k for k, group in fired.items() if r in group}:
                    fired.setdefault(key, []).append(r)
        for key, group in sorted(fired.items(), key=lambda item: -len(item[1])):
            write(
                f"  {key:<28} n={len(group):<4} {sum(bool(r['labels']) for r in group) / len(group):>7.1%}"
            )

        for title, group in (
            ("Abusive comments published", published_abuse),
            (
                "Clean comments rejected",
                [r for r in clean if r["verdict"] == Verdict.REJECT],
            ),
            ("Clean comments held", [r for r in clean if r["verdict"] == Verdict.HOLD]),
        ):
            if group:
                write(
                    f"\n{title} ({len(group)}), first {min(examples, len(group))}, redacted:"
                )
                for r in group[:examples]:
                    tag = ",".join(r["labels"]) or "clean"
                    why = "; ".join(r["reasons"])[:90] or "no reasons"
                    write(f"  [{tag}] {redact(texts[r['id']])!r}\n      -> {why}")

    # endregion


# endregion


# region Helpers
def load_results(path: Path) -> list[dict[str, Any]]:
    """Results already written to ``path``, oldest first; none if it does not exist."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


# endregion
