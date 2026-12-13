"""Tests for the dataset evaluation command (no network: the pipeline is replaced by a fixed backend)."""

from __future__ import annotations

import csv
import io
import json
import tempfile
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase

from comments.management.commands.evaluate_dataset import (
    BUCKETS,
    balanced_sample,
    read_rows,
    redact,
)
from comments.moderation import ModerationResult, Verdict

from .test_moderation import FixedBackend

LABELS = ("toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate")


def write_dataset(path: Path, per_bucket: int = 8) -> None:
    """A tiny Jigsaw-format CSV with ``per_bucket`` comments per bucket, clean ones included."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "comment_text", *LABELS])
        for bucket in ("clean", *BUCKETS):
            for n in range(per_bucket):
                flags = [
                    "1" if label in (bucket, "toxic") and bucket != "clean" else "0"
                    for label in LABELS
                ]
                writer.writerow([f"{bucket}-{n}", f"{bucket} comment {n}", *flags])
        writer.writerow(["too-long", "x" * 2001, *["0"] * len(LABELS)])


class EvaluateDatasetTests(SimpleTestCase):
    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp())
        self.csv = self.dir / "train.csv"
        write_dataset(self.csv)

    def test_rows_skip_comments_too_long_for_the_form(self) -> None:
        rows = read_rows(self.csv)
        self.assertNotIn("too-long", {row.id for row in rows})
        self.assertEqual({row.bucket for row in rows}, {"clean", *BUCKETS})

    def test_sample_is_balanced_and_repeatable(self) -> None:
        rows = read_rows(self.csv)
        sample = balanced_sample(rows, 14, clean_share=0.5, seed=1)
        self.assertEqual(sum(row.bucket == "clean" for row in sample), 7)
        self.assertEqual({row.bucket for row in sample} - {"clean"}, set(BUCKETS))
        self.assertEqual(sample, balanced_sample(rows, 14, clean_share=0.5, seed=1))

    def test_redact_masks_vulgar_words_and_shortens(self) -> None:
        self.assertEqual(redact("what the fuck\n  is this"), "what the f*** is this")
        self.assertLessEqual(len(redact("word " * 40)), 70)

    def test_run_resumes_and_reports(self) -> None:
        out = self.dir / "results.jsonl"
        backend = FixedBackend(
            ModerationResult(Verdict.REJECT, ("gemini: is_harassment = 0.99 (reject)",))
        )
        with mock.patch(
            "comments.management.commands.evaluate_dataset.build_backends",
            return_value=[backend],
        ):
            call_command(
                "evaluate_dataset",
                str(self.csv),
                "--sample",
                "12",
                "--out",
                str(out),
                stdout=io.StringIO(),
            )
            self.assertEqual(backend.calls, 12)
            report = io.StringIO()
            call_command(
                "evaluate_dataset",
                str(self.csv),
                "--sample",
                "12",
                "--out",
                str(out),
                stdout=report,
            )
        self.assertEqual(backend.calls, 12)  # Nothing left to do on the second run.
        self.assertEqual(len(out.read_text(encoding="utf-8").splitlines()), 12)
        self.assertTrue(
            all(
                json.loads(line)["verdict"] == "reject"
                for line in out.open(encoding="utf-8")
            )
        )
        text = report.getvalue()
        self.assertIn("False-publish rate (abusive comments published): 0.0%", text)
        self.assertIn("False-reject rate (clean comments rejected):      100.0%", text)
        self.assertIn("Clean comments rejected", text)


class HeldOutTests(SimpleTestCase):
    def test_exclude_keeps_a_held_out_sample_disjoint(self) -> None:
        directory = Path(tempfile.mkdtemp())
        dataset = directory / "train.csv"
        write_dataset(dataset, per_bucket=20)
        first, second = directory / "first.jsonl", directory / "second.jsonl"
        with mock.patch("comments.management.commands.evaluate_dataset.build_backends", return_value=[FixedBackend()]):
            call_command("evaluate_dataset", str(dataset), "--sample", "12", "--out", str(first), stdout=io.StringIO())
            call_command("evaluate_dataset", str(dataset), "--sample", "12", "--out", str(second),
                         "--exclude", str(first), stdout=io.StringIO())
        ids = lambda path: {json.loads(line)["id"] for line in path.open(encoding="utf-8")}  # noqa: E731
        self.assertEqual(len(ids(second)), 12)
        self.assertFalse(ids(first) & ids(second))
