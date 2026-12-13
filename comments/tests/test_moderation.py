"""Tests for the moderation pipeline and its backends (no network: the Gemini call is mocked)."""

from __future__ import annotations

import io
import json
from typing import Any
from unittest import mock
from urllib.error import HTTPError, URLError

from django.test import SimpleTestCase

from comments.moderation import (
    ModerationBackend,
    ModerationError,
    ModerationResult,
    Moderator,
    Submission,
    Verdict,
)
from comments.moderation.backends.gemini import GeminiDecisionsBackend, Rule
from comments.moderation.backends.heuristics import HeuristicBackend
from comments.moderation.pipeline import build_backends

SUBMISSION = Submission(
    body="How did you make the Earth turn?",
    name="Ada",
    target_type="posts",
    target_slug="hello",
    target_title="Hello",
    target_summary="A first post",
)


#region Fakes
class FixedBackend(ModerationBackend):
    """Returns a fixed result, or raises the given exception."""

    name = "fixed"

    def __init__(self, result: ModerationResult | None = None, error: Exception | None = None, **options: Any) -> None:
        super().__init__(**options)
        self.result = result or ModerationResult(Verdict.ALLOW)
        self.error = error
        self.configured = options.get("configured", True)

    def is_configured(self) -> bool:
        return self.configured

    def check(self, submission: Submission) -> ModerationResult:
        if self.error:
            raise self.error
        return self.result


def gemini_response(**probabilities: float) -> mock.MagicMock:
    """A fake urlopen() context manager answering each question with the given probability."""
    body = {"answers": {key: {"type": "noul", "noul": value} for key, value in probabilities.items()}}
    response = mock.MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps(body).encode()
    return response


CLEAN = {"is_abusive": 0.01, "is_spam": 0.02, "is_off_topic": 0.1, "is_question": 0.95}
#endregion


#region Pipeline
class ModeratorTests(SimpleTestCase):
    def test_most_severe_verdict_wins_and_reasons_are_prefixed(self) -> None:
        moderator = Moderator([
            FixedBackend(ModerationResult(Verdict.HOLD, ("links",), frozenset({"question"}))),
            FixedBackend(ModerationResult(Verdict.REJECT, ("abuse",), scores={"x": 1})),
            FixedBackend(ModerationResult(Verdict.ALLOW)),
        ])
        outcome = moderator.review(SUBMISSION)
        self.assertIs(outcome.verdict, Verdict.REJECT)
        self.assertEqual(outcome.reasons, ("fixed: links", "fixed: abuse"))
        self.assertEqual(outcome.labels, frozenset({"question"}))
        self.assertEqual(outcome.scores, {"fixed": {"x": 1}})

    def test_failures_hold_the_comment(self) -> None:
        for error in (ModerationError("down"), RuntimeError("bug")):
            with self.subTest(error=error), self.assertLogs("comments.moderation", "WARNING"):
                outcome = Moderator([FixedBackend(error=error)]).review(SUBMISSION)
            self.assertIs(outcome.verdict, Verdict.HOLD)

    def test_unconfigured_backends_are_skipped(self) -> None:
        backend = FixedBackend(ModerationResult(Verdict.REJECT), configured=False)
        with self.assertLogs("comments.moderation", "WARNING"):
            outcome = Moderator([backend]).review(SUBMISSION)
        self.assertIs(outcome.verdict, Verdict.ALLOW)

    def test_build_backends_from_settings_shape(self) -> None:
        backends = build_backends([
            {"BACKEND": "comments.moderation.backends.heuristics.HeuristicBackend", "OPTIONS": {"max_links": 5}},
        ])
        self.assertIsInstance(backends[0], HeuristicBackend)
        self.assertEqual(backends[0].max_links, 5)
#endregion


#region Heuristics
class HeuristicBackendTests(SimpleTestCase):
    def check(self, body: str, **options: Any) -> ModerationResult:
        return HeuristicBackend(**options).check(Submission(body=body))

    def test_plain_comment_is_allowed(self) -> None:
        self.assertIs(self.check("Nice write-up.").verdict, Verdict.ALLOW)

    def test_link_heavy_comment_is_held(self) -> None:
        body = " ".join(f"https://spam{n}.example" for n in range(3))
        self.assertIs(self.check(body, max_links=2).verdict, Verdict.HOLD)

    def test_banned_word_is_rejected(self) -> None:
        self.assertIs(self.check("Buy CASINO chips", banned_words=["casino"]).verdict, Verdict.REJECT)

    def test_question_mark_labels_a_question(self) -> None:
        self.assertIn("question", self.check("Why Django?").labels)
        self.assertNotIn("question", self.check("Why Django?", label_questions=False).labels)
#endregion


#region Gemini Decisions
class GeminiBackendTests(SimpleTestCase):
    def setUp(self) -> None:
        self.backend = GeminiDecisionsBackend(api_key="test-key")

    def test_needs_an_api_key(self) -> None:
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertFalse(GeminiDecisionsBackend().is_configured())
        self.assertTrue(self.backend.is_configured())

    def test_request_asks_every_rule_in_one_call(self) -> None:
        payload = self.backend.build_request(SUBMISSION)
        self.assertEqual(payload["model"], "gemini-decision-1")
        self.assertEqual(set(payload["questions"]), set(CLEAN))
        question = payload["questions"]["is_spam"]
        self.assertEqual(question["type"], "noul")
        self.assertEqual(set(question["criteria"]), {"true_description", "false_description"})
        self.assertIn("How did you make the Earth turn?", payload["input"])
        self.assertIn("Page: Hello (posts)", payload["input"])

    def test_sends_key_in_header(self) -> None:
        with mock.patch("comments.moderation.backends.gemini.urlopen", return_value=gemini_response(**CLEAN)) as urlopen:
            self.backend.check(SUBMISSION)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("X-goog-api-key"), "test-key")
        self.assertEqual(request.full_url, "https://generativelanguage.googleapis.com/v1beta/decisions")
        self.assertEqual(json.loads(request.data)["model"], "gemini-decision-1")

    def test_clean_question_is_allowed_and_labelled(self) -> None:
        with mock.patch("comments.moderation.backends.gemini.urlopen", return_value=gemini_response(**CLEAN)):
            result = self.backend.check(SUBMISSION)
        self.assertIs(result.verdict, Verdict.ALLOW)
        self.assertEqual(result.labels, frozenset({"question"}))
        self.assertEqual(result.scores["is_spam"], 0.02)

    def test_thresholds_hold_and_reject(self) -> None:
        cases = {
            Verdict.HOLD: {**CLEAN, "is_spam": 0.6},
            Verdict.REJECT: {**CLEAN, "is_abusive": 0.9},
        }
        for expected, answers in cases.items():
            with self.subTest(expected=expected), mock.patch(
                "comments.moderation.backends.gemini.urlopen", return_value=gemini_response(**answers)
            ):
                result = self.backend.check(SUBMISSION)
            self.assertIs(result.verdict, expected)
            self.assertTrue(result.reasons)

    def test_custom_rules_from_dicts(self) -> None:
        backend = GeminiDecisionsBackend(
            api_key="k",
            rules=[{"id": "is_rude", "instructions": "Rude?", "true_description": "rude",
                    "false_description": "polite", "reject_at": 0.5}],
        )
        self.assertIsInstance(backend.rules[0], Rule)
        with mock.patch("comments.moderation.backends.gemini.urlopen", return_value=gemini_response(is_rude=0.7)):
            self.assertIs(backend.check(SUBMISSION).verdict, Verdict.REJECT)

    def test_api_problems_raise_moderation_error(self) -> None:
        http_error = HTTPError("u", 400, "Bad Request", {}, io.BytesIO(b'{"error": {"message": "bad"}}'))
        bad_json = mock.MagicMock()
        bad_json.__enter__.return_value.read.return_value = b"<html>"
        missing = gemini_response(is_spam=0.1)
        for side_effect in (http_error, URLError("offline"), TimeoutError()):
            with self.subTest(side_effect=side_effect), mock.patch(
                "comments.moderation.backends.gemini.urlopen", side_effect=side_effect
            ), self.assertRaises(ModerationError):
                self.backend.check(SUBMISSION)
        for response in (bad_json, missing):
            with mock.patch("comments.moderation.backends.gemini.urlopen", return_value=response), self.assertRaises(
                ModerationError
            ):
                self.backend.check(SUBMISSION)
#endregion
