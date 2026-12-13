"""Tests for the moderation pipeline and its backends (no network: the Gemini call is mocked)."""

from __future__ import annotations

import io
import json
from typing import Any
from unittest import mock
from urllib.error import HTTPError, URLError

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from comments.moderation import (
    ModerationBackend,
    ModerationError,
    ModerationResult,
    Moderator,
    Submission,
    Verdict,
)
from comments.moderation.backends.gemini import (
    DEFAULT_RULES,
    GeminiDecisionsBackend,
    Rule,
    block_code,
)
from comments.moderation.backends.heuristics import HeuristicBackend
from comments.moderation.pipeline import build_backends
from comments.moderation.samples import SAMPLES
from comments.moderation.text import normalize

SUBMISSION = Submission(
    body="How did you make the Earth turn?",
    name="Ada",
    target_type="posts",
    target_slug="hello",
    target_title="Hello",
    target_summary="A first post",
)
URLOPEN = "comments.moderation.backends.gemini.urlopen"


# region Fakes
class FixedBackend(ModerationBackend):
    """Returns a fixed result, or raises the given exception; counts its calls."""

    name = "fixed"

    def __init__(
        self,
        result: ModerationResult | None = None,
        error: Exception | None = None,
        **options: Any,
    ) -> None:
        super().__init__(**options)
        self.result = result or ModerationResult(Verdict.ALLOW)
        self.error = error
        self.configured = options.get("configured", True)
        self.calls = 0

    def is_configured(self) -> bool:
        return self.configured

    def check(self, submission: Submission) -> ModerationResult:
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def gemini_response(**probabilities: float) -> mock.MagicMock:
    """A fake urlopen() context manager answering each question with the given probability."""
    body = {
        "answers": {
            key: {"type": "noul", "noul": value, "confidence": max(value, 1 - value)}
            for key, value in probabilities.items()
        },
        "usage": {"total_tokens": 500},
    }
    response = mock.MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps(body).encode()
    return response


def http_error(code: int, body: dict[str, Any] | None = None) -> HTTPError:
    """An HTTPError carrying a JSON error body."""
    return HTTPError(
        "u", code, "error", {}, io.BytesIO(json.dumps(body or {}).encode())
    )


CLEAN = {rule.id: 0.01 for rule in DEFAULT_RULES} | {"is_question": 0.95}
# endregion


# region Pipeline
class ModeratorTests(SimpleTestCase):
    def test_most_severe_verdict_wins_and_reasons_are_prefixed(self) -> None:
        moderator = Moderator(
            [
                FixedBackend(
                    ModerationResult(Verdict.HOLD, ("links",), frozenset({"question"}))
                ),
                FixedBackend(
                    ModerationResult(Verdict.REJECT, ("abuse",), scores={"x": 1})
                ),
            ]
        )
        outcome = moderator.review(SUBMISSION)
        self.assertIs(outcome.verdict, Verdict.REJECT)
        self.assertEqual(outcome.reasons, ("fixed: links", "fixed: abuse"))
        self.assertEqual(outcome.labels, frozenset({"question"}))
        self.assertEqual(outcome.scores, {"fixed": {"x": 1}})

    def test_reject_skips_the_remaining_backends(self) -> None:
        later = FixedBackend()
        outcome = Moderator(
            [FixedBackend(ModerationResult(Verdict.REJECT, ("spam",))), later]
        ).review(SUBMISSION)
        self.assertEqual(later.calls, 0)
        self.assertEqual(outcome.decisions[1].note, "already rejected")
        later_too = FixedBackend()
        Moderator(
            [FixedBackend(ModerationResult(Verdict.REJECT)), later_too],
            stop_on_reject=False,
        ).review(SUBMISSION)
        self.assertEqual(later_too.calls, 1)

    def test_failures_hold_the_comment(self) -> None:
        for error in (ModerationError("down"), RuntimeError("bug")):
            with (
                self.subTest(error=error),
                self.assertLogs("comments.moderation", "WARNING"),
            ):
                outcome = Moderator([FixedBackend(error=error)]).review(SUBMISSION)
            self.assertIs(outcome.verdict, Verdict.HOLD)

    def test_unconfigured_backends_are_skipped(self) -> None:
        backend = FixedBackend(ModerationResult(Verdict.REJECT), configured=False)
        with self.assertLogs("comments.moderation", "WARNING"):
            outcome = Moderator([backend]).review(SUBMISSION)
        self.assertIs(outcome.verdict, Verdict.ALLOW)

    def test_unconfigured_required_backend_holds(self) -> None:
        backend = FixedBackend(configured=False, required=True)
        with self.assertLogs("comments.moderation", "ERROR"):
            outcome = Moderator([backend]).review(SUBMISSION)
        self.assertIs(outcome.verdict, Verdict.HOLD)
        self.assertEqual(outcome.reasons, ("fixed: not configured; held until it is",))

    def test_every_decision_is_logged_without_the_text(self) -> None:
        with self.assertLogs("comments.moderation", "INFO") as logs:
            Moderator(
                [FixedBackend(ModerationResult(Verdict.HOLD, ("doubt",)))]
            ).review(SUBMISSION)
        line = logs.output[-1]
        self.assertIn("posts/hello", line)
        self.assertIn("HOLD", line)
        self.assertIn("fixed=hold(", line)
        self.assertIn("fixed: doubt", line)
        self.assertNotIn("Earth", line)

    def test_build_backends_from_settings_shape(self) -> None:
        backends = build_backends(
            [
                {
                    "BACKEND": "comments.moderation.backends.heuristics.HeuristicBackend",
                    "OPTIONS": {"max_links": 5},
                },
            ]
        )
        self.assertIsInstance(backends[0], HeuristicBackend)
        self.assertEqual(backends[0].max_links, 5)


# endregion


# region Heuristics
class HeuristicBackendTests(SimpleTestCase):
    def check(self, body: str, **options: Any) -> ModerationResult:
        return HeuristicBackend(**options).check(Submission(body=body))

    def test_plain_comment_is_allowed(self) -> None:
        self.assertIs(self.check("Nice write-up.").verdict, Verdict.ALLOW)

    def test_links_hold_then_reject(self) -> None:
        links = lambda n: " ".join(f"https://spam{i}.example" for i in range(n))  # noqa: E731
        self.assertIs(self.check(links(2)).verdict, Verdict.ALLOW)
        self.assertIs(self.check(links(3)).verdict, Verdict.HOLD)
        self.assertIs(self.check(links(6)).verdict, Verdict.REJECT)
        self.assertIs(
            self.check("visit cheap-deals.shop and win.xyz and a.top").verdict,
            Verdict.HOLD,
        )

    def test_link_markup_is_rejected(self) -> None:
        for body in (
            "[url=http://x.example]x[/url]",
            "<a href='http://x.example'>x</a>",
            "[link]x[/link]",
        ):
            with self.subTest(body=body):
                self.assertIs(self.check(body).verdict, Verdict.REJECT)

    def test_banned_words_match_whole_words_through_disguises(self) -> None:
        options = {"banned_words": ["casino"]}
        self.assertIs(self.check("Buy CASINO chips", **options).verdict, Verdict.REJECT)
        self.assertIs(
            self.check("Ｃａｓｉｎｏ night", **options).verdict, Verdict.REJECT
        )  # Full-width letters.
        self.assertIs(
            self.check("cas​ino night", **options).verdict, Verdict.REJECT
        )  # Zero-width space.
        self.assertIs(
            self.check("casinos-free zone", **options).verdict, Verdict.ALLOW
        )  # Not the whole word.

    def test_contact_details_are_held(self) -> None:
        for body in (
            "mail me: a.b@example.com",
            "call (555) 123-4567",
            "ring +44 20 7946 0958",
        ):
            with self.subTest(body=body):
                result = self.check(body)
                self.assertIs(result.verdict, Verdict.HOLD)
                self.assertIn("contact-details", result.labels)
        self.assertIs(self.check("released 2026-12-13, v1.2.3").verdict, Verdict.ALLOW)
        self.assertIs(
            self.check("a.b@example.com", hold_contact_details=False).verdict,
            Verdict.ALLOW,
        )

    def test_capitals_are_allowed_and_floods_are_held(self) -> None:
        self.assertIs(self.check("THIS IS THE BEST THING I HAVE EVER SEEN").verdict, Verdict.ALLOW)
        self.assertIs(self.check("nooooooooooooooo").verdict, Verdict.HOLD)
        self.assertIs(self.check(":::::::::::::: Indented reply ==============").verdict, Verdict.ALLOW)

    def test_checks_can_be_turned_off(self) -> None:
        self.assertIs(
            self.check("[url=x]x[/url]", checks=["links"]).verdict, Verdict.ALLOW
        )

    def test_question_mark_labels_a_question(self) -> None:
        self.assertIn("question", self.check("Why Django?").labels)
        self.assertNotIn(
            "question", self.check("Why Django?", label_questions=False).labels
        )

    def test_normalize_folds_disguises(self) -> None:
        self.assertEqual(normalize("  Ｈｅｌｌｏ​  WORLD "), "hello world")


# endregion


# region Gemini Decisions
class GeminiBackendTests(SimpleTestCase):
    def setUp(self) -> None:
        self.backend = GeminiDecisionsBackend(api_key="test-key", retry_delay=0)

    def check(self, **answers: float) -> ModerationResult:
        with mock.patch(URLOPEN, return_value=gemini_response(**answers)):
            return self.backend.check(SUBMISSION)

    def test_needs_an_api_key(self) -> None:
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertFalse(GeminiDecisionsBackend().is_configured())
        self.assertTrue(self.backend.is_configured())

    def test_request_asks_every_rule_in_one_call(self) -> None:
        payload = self.backend.build_request(SUBMISSION)
        self.assertEqual(payload["model"], "gemini-decision-1")
        self.assertEqual(set(payload["questions"]), set(CLEAN))
        self.assertTrue(
            {
                "is_spam",
                "is_harassment",
                "is_hate",
                "is_sexual",
                "is_violent",
                "is_self_harm",
                "is_personal_info",
                "is_profane",
                "is_manipulation",
            }
            <= set(payload["questions"])
        )
        self.assertNotIn("is_off_topic", payload["questions"])
        question = payload["questions"]["is_spam"]
        self.assertEqual(question["type"], "noul")
        self.assertEqual(
            set(question["criteria"]), {"true_description", "false_description"}
        )
        self.assertIn(
            "<<<COMMENT\nHow did you make the Earth turn?\nCOMMENT>>>", payload["input"]
        )
        self.assertIn("Page: Hello (posts)", payload["input"])

    def test_sends_key_in_header(self) -> None:
        with mock.patch(URLOPEN, return_value=gemini_response(**CLEAN)) as urlopen:
            self.backend.check(SUBMISSION)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("X-goog-api-key"), "test-key")
        self.assertEqual(
            request.full_url,
            "https://generativelanguage.googleapis.com/v1beta/decisions",
        )

    def test_clean_question_is_allowed_and_labelled(self) -> None:
        result = self.check(**CLEAN)
        self.assertIs(result.verdict, Verdict.ALLOW)
        self.assertEqual(result.labels, frozenset({"question"}))
        self.assertEqual(result.scores["is_spam"], 0.01)
        self.assertEqual(result.scores["tokens"], 500)
        self.assertIn("elapsed_ms", result.scores)

    def test_each_harm_holds_when_unsure_and_rejects_when_clear(self) -> None:
        for rule in DEFAULT_RULES:
            if rule.hold_at is None:
                continue
            with self.subTest(rule=rule.id):
                held = self.check(**{**CLEAN, rule.id: rule.hold_at})
                self.assertIs(held.verdict, Verdict.HOLD)
                self.assertIn(f"{rule.id} = ", held.reasons[0])
                if rule.reject_at is not None:
                    self.assertIs(
                        self.check(**{**CLEAN, rule.id: rule.reject_at}).verdict,
                        Verdict.REJECT,
                    )

    def test_self_harm_is_never_rejected(self) -> None:
        result = self.check(**{**CLEAN, "is_self_harm": 0.99})
        self.assertIs(result.verdict, Verdict.HOLD)
        self.assertIn("self-harm", result.labels)

    def test_profanity_is_held_never_rejected(self) -> None:
        result = self.check(**{**CLEAN, "is_profane": 0.99})
        self.assertIs(result.verdict, Verdict.HOLD)
        self.assertIn("profane", result.labels)
        self.assertIs(self.check(**{**CLEAN, "is_profane": 0.3}).verdict, Verdict.ALLOW)

    def test_thresholds_from_settings_override_defaults(self) -> None:
        backend = GeminiDecisionsBackend(
            api_key="k", thresholds={"is_spam": {"hold_at": 0.8, "reject_at": None}}
        )
        spam = next(rule for rule in backend.rules if rule.id == "is_spam")
        self.assertEqual((spam.hold_at, spam.reject_at), (0.8, None))
        self.assertEqual(
            spam.instructions,
            next(r for r in DEFAULT_RULES if r.id == "is_spam").instructions,
        )
        with self.assertRaises(ValueError):
            GeminiDecisionsBackend(
                api_key="k", thresholds={"is_spamm": {"hold_at": 0.5}}
            )
        with self.assertRaises(ValueError):
            GeminiDecisionsBackend(api_key="k", thresholds={"is_spam": {"hold": 0.5}})

    def test_custom_and_extra_rules_from_dicts(self) -> None:
        rude = {
            "id": "is_rude",
            "instructions": "Rude?",
            "true_description": "rude",
            "false_description": "polite",
            "reject_at": 0.5,
        }
        backend = GeminiDecisionsBackend(api_key="k", rules=[rude])
        self.assertIsInstance(backend.rules[0], Rule)
        with mock.patch(URLOPEN, return_value=gemini_response(is_rude=0.7)):
            self.assertIs(backend.check(SUBMISSION).verdict, Verdict.REJECT)
        extended = GeminiDecisionsBackend(api_key="k", extra_rules=[rude])
        self.assertEqual(len(extended.rules), len(DEFAULT_RULES) + 1)

    def test_safety_block_rejects(self) -> None:
        blocked = http_error(
            400, {"error": {"code": "prohibited_content", "message": "Input blocked"}}
        )
        with mock.patch(URLOPEN, side_effect=blocked):
            result = self.backend.check(SUBMISSION)
        self.assertIs(result.verdict, Verdict.REJECT)
        self.assertEqual(result.scores, {"blocked": "prohibited_content"})
        self.assertEqual(
            block_code(
                '{"error": {"status": "INVALID_ARGUMENT", "message": "bad field"}}'
            ),
            "",
        )
        self.assertEqual(block_code("not json"), "")

    def test_retries_once_on_server_error_but_not_rate_limit(self) -> None:
        with mock.patch(URLOPEN, side_effect=[http_error(503), gemini_response(**CLEAN)]) as urlopen:
            self.assertIs(self.backend.check(SUBMISSION).verdict, Verdict.ALLOW)
        self.assertEqual(urlopen.call_count, 2)
        with mock.patch(URLOPEN, side_effect=[http_error(429), gemini_response(**CLEAN)]) as urlopen, \
                self.assertRaises(ModerationError):
            self.backend.check(SUBMISSION)
        self.assertEqual(urlopen.call_count, 1)

    def test_api_problems_raise_moderation_error(self) -> None:
        bad_json = mock.MagicMock()
        bad_json.__enter__.return_value.read.return_value = b"<html>"
        for side_effect in (
            http_error(400, {"error": {"message": "bad"}}),
            http_error(403),
            URLError("offline"),
            TimeoutError(),
        ):
            with (
                self.subTest(side_effect=side_effect),
                mock.patch(URLOPEN, side_effect=side_effect),
                self.assertRaises(ModerationError),
            ):
                self.backend.check(SUBMISSION)
        for response in (bad_json, gemini_response(is_spam=0.1)):
            with (
                mock.patch(URLOPEN, return_value=response),
                self.assertRaises(ModerationError),
            ):
                self.backend.check(SUBMISSION)

    def test_outage_holds_through_the_pipeline(self) -> None:
        moderator = Moderator([HeuristicBackend(), self.backend])
        with (
            mock.patch(URLOPEN, side_effect=URLError("offline")),
            self.assertLogs("comments.moderation", "WARNING"),
        ):
            outcome = moderator.review(SUBMISSION)
        self.assertIs(outcome.verdict, Verdict.HOLD)
        self.assertIn("could not check", outcome.reasons[0])


# endregion


# region Labelled samples
class LabelledSampleTests(SimpleTestCase):
    """The local checks against the labelled set: they must catch structure and never flag clean text."""

    def test_local_checks_match_the_labels(self) -> None:
        backend = HeuristicBackend(max_links=2, reject_links=5)
        for sample in SAMPLES:
            with self.subTest(body=sample.body[:40]):
                self.assertIs(backend.check(sample.submission()).verdict, sample.local)

    def test_set_covers_every_verdict_and_harm(self) -> None:
        self.assertEqual({sample.expected for sample in SAMPLES}, set(Verdict))
        categories = {sample.category for sample in SAMPLES}
        for category in (
            "clean",
            "spam",
            "harassment",
            "hate",
            "sexual",
            "violence",
            "self-harm",
            "doxxing",
            "off-topic",
            "manipulation",
            "profanity",
        ):
            self.assertIn(category, categories)

    @override_settings(
        COMMENT_MODERATION={
            "BACKENDS": [
                {"BACKEND": "comments.moderation.backends.duplicates.DuplicateBackend"},
                {"BACKEND": "comments.moderation.backends.heuristics.HeuristicBackend"},
            ]
        }
    )
    def test_evaluate_command_reports_and_can_fail(self) -> None:
        out = io.StringIO()
        with self.assertLogs("comments.moderation", "INFO"):
            call_command("evaluate_moderation", stdout=out)
        report = out.getvalue()
        self.assertIn(f"/{len(SAMPLES)} passed", report)
        self.assertIn("expected -> got:", report)
        with (
            self.assertRaises(CommandError),
            self.assertLogs("comments.moderation", "INFO"),
        ):
            call_command(
                "evaluate_moderation", "--fail-under", "1", stdout=io.StringIO()
            )


# endregion
