"""Tests for counting page views and reporting them."""

from __future__ import annotations

import io

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from visits.models import DailyVisit
from visits.services import count_view

BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


class VisitTestCase(TestCase):
    """Drives the real middleware through the test client, with a browser user agent by default."""

    def get(self, path: str = "/", **headers: str):
        headers.setdefault("HTTP_USER_AGENT", BROWSER)
        return self.client.get(path, **headers)

    def counts(self) -> dict[tuple[str, str], int]:
        return {(row.path, row.source): row.count for row in DailyVisit.objects.all()}


#region Sources
class SourceTests(VisitTestCase):
    def test_no_referrer_is_direct(self) -> None:
        self.get("/")
        self.assertEqual(self.counts(), {("/", "direct"): 1})

    def test_x_link_wrapper_and_subdomains_count_as_x(self) -> None:
        self.get("/", HTTP_REFERER="https://t.co/abc123")
        self.get("/", HTTP_REFERER="https://mobile.x.com/someone/status/1")
        self.assertEqual(self.counts(), {("/", "x"): 2})

    def test_own_host_is_internal(self) -> None:
        self.get("/projects/", HTTP_REFERER="http://www.testserver/")
        self.assertEqual(self.counts(), {("/projects/", "internal"): 1})

    def test_unknown_referrer_keeps_its_host(self) -> None:
        self.get("/", HTTP_REFERER="https://www.example.org/links")
        self.assertEqual(self.counts(), {("/", "example.org"): 1})

    def test_ref_parameter_wins_and_query_is_not_stored(self) -> None:
        self.get("/?ref=X", HTTP_REFERER="https://github.com/")
        self.assertEqual(self.counts(), {("/", "x"): 1})

    def test_junk_ref_value_is_ignored(self) -> None:
        self.get("/?ref=<script>", HTTP_REFERER="https://github.com/")
        self.assertEqual(self.counts(), {("/", "github"): 1})
#endregion


#region What is counted
class FilterTests(VisitTestCase):
    def test_repeat_views_add_to_one_row(self) -> None:
        for _ in range(3):
            self.get("/")
        row = DailyVisit.objects.get()
        self.assertEqual((row.day, row.count), (timezone.localdate(), 3))

    def test_bots_and_missing_user_agents_are_skipped(self) -> None:
        self.get("/", HTTP_USER_AGENT="Twitterbot/1.0")
        self.get("/", HTTP_USER_AGENT="")
        self.assertEqual(self.counts(), {})

    def test_uptime_probes_are_skipped(self) -> None:
        self.get("/", HTTP_USER_AGENT="Blackbox Exporter/0.25.0")
        self.get("/", HTTP_USER_AGENT="Prometheus/3.0.0")
        self.assertEqual(self.counts(), {})

    def test_prefetch_is_skipped(self) -> None:
        self.get("/", HTTP_SEC_PURPOSE="prefetch;prerender")
        self.assertEqual(self.counts(), {})

    def test_missing_pages_and_non_html_are_skipped(self) -> None:
        self.assertEqual(self.get("/no-such-page/").status_code, 404)
        self.get("/robots.txt")
        self.assertEqual(self.counts(), {})

    def test_excluded_prefixes_are_skipped(self) -> None:
        self.get("/admin/login/")
        self.assertEqual(self.counts(), {})

    def test_staff_views_are_skipped(self) -> None:
        staff = get_user_model().objects.create_user("chris", password="x", is_staff=True)
        self.client.force_login(staff)
        self.get("/")
        self.assertEqual(self.counts(), {})

    def test_post_is_skipped(self) -> None:
        request = RequestFactory().post("/", HTTP_USER_AGENT=BROWSER)
        count_view(request, HttpResponse("<p>ok</p>"))
        self.assertEqual(self.counts(), {})

    def test_disabled_counts_nothing(self) -> None:
        with override_settings(VISITS={**self.settings_visits(), "ENABLED": False}):
            self.get("/")
        self.assertEqual(self.counts(), {})

    def test_counting_error_does_not_break_the_page(self) -> None:
        with override_settings(VISITS={**self.settings_visits(), "SOURCES": None}), self.assertLogs("visits", "ERROR"):
            response = self.get("/", HTTP_REFERER="https://t.co/x")
        self.assertEqual(response.status_code, 200)

    @staticmethod
    def settings_visits() -> dict:
        from django.conf import settings
        return dict(settings.VISITS)
#endregion


#region Report
class CommandTests(TestCase):
    def test_report_lists_sources_and_pages(self) -> None:
        today = timezone.localdate()
        DailyVisit.objects.create(day=today, path="/", source="x", count=5)
        DailyVisit.objects.create(day=today, path="/projects/praxis/", source="x", count=2)
        DailyVisit.objects.create(day=today, path="/", source="direct", count=4)
        DailyVisit.objects.create(day=today - timezone.timedelta(days=30), path="/", source="x", count=99)

        out = io.StringIO()
        call_command("visits", "--days", "7", stdout=out)
        text = out.getvalue()
        self.assertIn(": 11", text.splitlines()[0])
        self.assertRegex(text, r"x\s+7")
        self.assertRegex(text, r"/\s+9")

        out = io.StringIO()
        call_command("visits", "--source", "x", stdout=out)
        self.assertIn("from x", out.getvalue())
        self.assertIn(": 7", out.getvalue().splitlines()[0])
#endregion
