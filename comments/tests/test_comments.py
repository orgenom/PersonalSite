"""Tests for submitting, listing and showing comments."""

from __future__ import annotations

import io
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from comments.models import Comment, Kind, Status
from comments.moderation import ModerationError, ModerationResult, Moderator, Verdict
from comments.moderation.backends.duplicates import DuplicateBackend
from comments.moderation.backends.heuristics import HeuristicBackend
from comments.services import recheck, was_unchecked
from core.tests.content_helpers import TemporaryContent

from .test_moderation import FixedBackend

POST = 'title = "Hello"\ndate = 2026-01-01\nsummary = "First"'
JSON = {"HTTP_ACCEPT": "application/json"}


class CommentTestCase(TestCase):
    """Runs each test with one post and project, the heuristic checker only, and a fresh rate limit."""

    moderator = Moderator([HeuristicBackend()])

    def setUp(self) -> None:
        cache.clear()
        self.content = TemporaryContent()
        self.content.__enter__()
        self.addCleanup(self.content.__exit__, None, None, None)
        self.content.write("posts", "hello.md", POST, "Body")
        self.content.write("projects", "demo.md", 'title = "Demo"')
        patcher = mock.patch("comments.services.get_moderator", return_value=self.moderator)
        patcher.start()
        self.addCleanup(patcher.stop)

    def url(self, target_type: str = "posts", slug: str = "hello") -> str:
        return reverse("comments:thread", args=[target_type, slug])

    def add(self, status: str = Status.APPROVED, **fields: object) -> Comment:
        values = {"target_type": "posts", "target_slug": "hello", "body": "Nice", "status": status, **fields}
        return Comment.objects.create(**values)


#region Submitting
class SubmitTests(CommentTestCase):
    @override_settings(COMMENT_MODERATION={"BACKENDS": [], "AUTO_APPROVE": False})
    def test_json_submit_is_held_for_approval(self) -> None:
        response = self.client.post(self.url(), {"body": "How does it work?", "name": "Ada"}, **JSON)
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.json()["published"])
        comment = Comment.objects.get()
        self.assertEqual((comment.status, comment.kind, comment.name), (Status.PENDING, Kind.QUESTION, "Ada"))
        self.assertEqual(comment.moderation_verdict, "allow")

    @override_settings(COMMENT_MODERATION={"BACKENDS": [], "AUTO_APPROVE": True})
    def test_auto_approve_publishes_allowed_comments(self) -> None:
        response = self.client.post(self.url("projects", "demo"), {"body": "Great project"}, **JSON)
        self.assertTrue(response.json()["published"])
        self.assertEqual(Comment.objects.get().status, Status.APPROVED)

    @override_settings(COMMENT_MODERATION={"BACKENDS": [], "AUTO_APPROVE": True})
    def test_held_comment_waits_even_with_auto_approve(self) -> None:
        holding = Moderator([FixedBackend(ModerationResult(Verdict.HOLD, ("doubt",)))])
        with mock.patch("comments.services.get_moderator", return_value=holding):
            response = self.client.post(self.url(), {"body": "Hmm"}, **JSON)
        self.assertFalse(response.json()["published"])
        self.assertEqual(Comment.objects.get().status, Status.PENDING)

    def test_duplicate_text_is_rejected(self) -> None:
        duplicates = Moderator([DuplicateBackend()])
        body = "Check out my amazing course on building portfolios"
        with mock.patch("comments.services.get_moderator", return_value=duplicates):
            self.client.post(self.url(), {"body": body}, **JSON)
            self.client.post(self.url("projects", "demo"), {"body": "  CHECK out my amazing course on building portfolios "}, **JSON)
            self.client.post(self.url(), {"body": "thanks!"}, **JSON)
            self.client.post(self.url(), {"body": "thanks!"}, **JSON)
        statuses = list(Comment.objects.order_by("pk").values_list("status", flat=True))
        self.assertEqual(statuses[1], Status.REJECTED)
        self.assertNotEqual(statuses[0], Status.REJECTED)
        self.assertNotIn(Status.REJECTED, statuses[2:])  # Short comments are never duplicates.

    def test_rejected_comment_is_kept_hidden(self) -> None:
        rejecting = Moderator([FixedBackend(ModerationResult(Verdict.REJECT, ("abuse",)))])
        with mock.patch("comments.services.get_moderator", return_value=rejecting):
            self.client.post(self.url(), {"body": "nasty"}, **JSON)
        comment = Comment.objects.get()
        self.assertEqual(comment.status, Status.REJECTED)
        self.assertEqual(comment.moderation_reasons, ["fixed: abuse"])

    def test_invalid_form_returns_errors(self) -> None:
        response = self.client.post(self.url(), {"body": " "}, **JSON)
        self.assertEqual(response.status_code, 400)
        self.assertIn("body", response.json()["errors"])
        self.assertFalse(Comment.objects.exists())

    def test_honeypot_looks_like_success_but_stores_nothing(self) -> None:
        response = self.client.post(self.url(), {"body": "Hi there", "website": "http://bot"}, **JSON)
        self.assertEqual(response.status_code, 201)
        self.assertFalse(Comment.objects.exists())

    @override_settings(COMMENT_RATE_LIMIT=(2, 60))
    def test_rate_limit(self) -> None:
        codes = [self.client.post(self.url(), {"body": f"Note {n}"}, **JSON).status_code for n in range(3)]
        self.assertEqual(codes, [201, 201, 429])

    @override_settings(COMMENT_MODERATION={"BACKENDS": [], "AUTO_APPROVE": False})
    def test_form_post_without_javascript_redirects_back(self) -> None:
        response = self.client.post(self.url(), {"body": "Plain post"})
        self.assertRedirects(response, "/posts/hello/?comment=sent#comments", fetch_redirect_response=False)

    @override_settings(COMMENT_MODERATION={"BACKENDS": [], "AUTO_APPROVE": True})
    def test_published_form_post_says_posted(self) -> None:
        response = self.client.post(self.url(), {"body": "Plain post"})
        self.assertRedirects(response, "/posts/hello/?comment=posted#comments", fetch_redirect_response=False)

    def test_dropped_submissions_are_logged(self) -> None:
        with self.assertLogs("comments.views", "INFO") as logs:
            self.client.post(self.url(), {"body": "Hi there", "website": "http://bot"}, **JSON)
        self.assertIn("honeypot", logs.output[0])

    def test_unknown_page_or_type_is_404(self) -> None:
        self.assertEqual(self.client.post(self.url("posts", "missing"), {"body": "Hi"}).status_code, 404)
        self.assertEqual(self.client.get(self.url("log", "hello")).status_code, 404)

    def test_csrf_is_enforced(self) -> None:
        client = self.client_class(enforce_csrf_checks=True)
        self.assertEqual(client.post(self.url(), {"body": "Hi there"}).status_code, 403)
#endregion


#region Re-checking
@override_settings(COMMENT_MODERATION={"BACKENDS": [], "AUTO_APPROVE": True})
class RecheckTests(CommentTestCase):
    def submit(self, moderator: Moderator, body: str) -> Comment:
        with mock.patch("comments.services.get_moderator", return_value=moderator), self.assertLogs("comments", "INFO"):
            self.client.post(self.url(), {"body": body}, **JSON)
        return Comment.objects.get(body=body)

    def test_outage_holds_then_recheck_publishes(self) -> None:
        down = Moderator([FixedBackend(error=ModerationError("HTTP 429"))])
        failed = self.submit(down, "How does the map work?")
        doubtful = self.submit(Moderator([FixedBackend(ModerationResult(Verdict.HOLD, ("is_off_topic",)))]), "Pizza?")
        self.assertEqual((failed.status, doubtful.status), (Status.PENDING, Status.PENDING))
        self.assertTrue(was_unchecked(failed))
        self.assertFalse(was_unchecked(doubtful))

        out = io.StringIO()
        with mock.patch("comments.services.get_moderator", return_value=Moderator([FixedBackend()])), \
                self.assertLogs("comments", "INFO"):
            call_command("recheck_comments", stdout=out)
        self.assertIn("Re-checked 1 comment(s): 1 published", out.getvalue())
        failed.refresh_from_db()
        doubtful.refresh_from_db()
        self.assertEqual((failed.status, doubtful.status), (Status.APPROVED, Status.PENDING))
        self.assertEqual(failed.moderation_reasons, [])

    def test_recheck_skips_the_duplicate_check(self) -> None:
        comment = self.add(status=Status.PENDING, body="A long enough comment to count as a duplicate")
        moderator = Moderator([DuplicateBackend()])
        with mock.patch("comments.services.get_moderator", return_value=moderator), self.assertLogs("comments", "INFO"):
            self.assertEqual(recheck(comment).status, Status.APPROVED)

    def test_admin_check_again_action(self) -> None:
        user = get_user_model().objects.create_superuser("chris", password="pw-for-tests")
        self.client.force_login(user)
        pending = self.add(status=Status.PENDING, body="Waiting")
        approved = self.add(body="Already up")
        with mock.patch("comments.services.get_moderator",
                        return_value=Moderator([FixedBackend(ModerationResult(Verdict.REJECT, ("spam",)))])), \
                self.assertLogs("comments", "INFO"):
            self.client.post(reverse("admin:comments_comment_changelist"),
                             {"action": "check_again", "_selected_action": [pending.pk, approved.pk]})
        pending.refresh_from_db()
        approved.refresh_from_db()
        self.assertEqual((pending.status, approved.status), (Status.REJECTED, Status.APPROVED))
#endregion


#region Reading
class ListTests(CommentTestCase):
    def test_get_lists_only_approved_comments(self) -> None:
        self.add(body="Visible", author_reply="Thanks!")
        self.add(status=Status.PENDING, body="Waiting")
        self.add(target_slug="other", body="Elsewhere")
        comments = self.client.get(self.url()).json()["comments"]
        self.assertEqual([c["body"] for c in comments], ["Visible"])
        self.assertEqual(comments[0]["name"], "anonymous")
        self.assertEqual(comments[0]["reply"], "Thanks!")
        self.assertIsNotNone(comments[0]["replied_at"])

    def test_reply_timestamp_follows_reply(self) -> None:
        comment = self.add()
        self.assertIsNone(comment.replied_at)
        comment.author_reply = "Answer"
        comment.save()
        self.assertIsNotNone(comment.replied_at)
        comment.author_reply = ""
        comment.save()
        self.assertIsNone(comment.replied_at)

    def test_dock_on_post_page(self) -> None:
        self.add(body="A comment")
        self.add(body="A question?", kind=Kind.QUESTION, author_reply="An answer")
        self.add(status=Status.PENDING, body="Hidden one")
        response = self.client.get(reverse("core:post-detail", args=["hello"]))
        self.assertContains(response, 'id="comments" data-dock>')
        self.assertContains(response, "1 comment · 1 question")
        self.assertContains(response, "An answer")
        self.assertNotContains(response, "Hidden one")
        self.assertContains(response, 'action="/comments/posts/hello/"')
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertContains(response, "comments/js/comments.js")

    def test_dock_opens_with_status_after_plain_post(self) -> None:
        response = self.client.get(reverse("core:project-detail", args=["demo"]) + "?comment=sent")
        self.assertContains(response, "data-dock open>")
        self.assertContains(response, "no comments yet")
        self.assertContains(response, "Thanks. It shows up once approved.")

    def test_post_list_shows_reply_counts(self) -> None:
        self.add()
        self.add()
        self.assertContains(self.client.get(reverse("core:post-list")), "2 replies")
#endregion


#region Admin
class AdminTests(CommentTestCase):
    def test_admin_lists_pending_first_and_approves(self) -> None:
        user = get_user_model().objects.create_superuser("chris", password="pw-for-tests")
        self.client.force_login(user)
        approved = self.add(body="Old approved")
        pending = self.add(status=Status.PENDING, body="Needs review")
        response = self.client.get(reverse("admin:comments_comment_changelist"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertLess(content.index("Needs review"), content.index("Old approved"))
        self.client.post(
            reverse("admin:comments_comment_changelist"),
            {"action": "approve", "_selected_action": [pending.pk]},
        )
        pending.refresh_from_db()
        self.assertEqual(pending.status, Status.APPROVED)
        self.assertEqual(approved.status, Status.APPROVED)
#endregion
