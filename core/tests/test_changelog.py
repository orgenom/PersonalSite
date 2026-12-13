"""Tests for the Recent Log: the git-reading script and the site's loader and pages."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from core.changelog import recent_log

#region Helpers
SCRIPT = Path(settings.BASE_DIR) / "scripts" / "changelog.py"
_spec = importlib.util.spec_from_file_location("changelog_script", SCRIPT)
changelog_script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(changelog_script)


def write_log(path: Path, entries: list[dict[str, str]]) -> None:
    """Write a changelog file in the script's format."""
    path.write_text(json.dumps({"generated_at": "2026-12-13T00:00:00+00:00", "entries": entries}), encoding="utf-8")
#endregion


class ChangelogScriptTests(SimpleTestCase):
    #region Script
    def test_keeps_only_allowed_types_and_strips_prefix(self) -> None:
        commits = [
            ("aaa1111", "2026-12-03T10:00:00+00:00", "feat(home): links-first hero row"),
            ("bbb2222", "2026-12-02T10:00:00+00:00", "wefwf"),
            ("ccc3333", "2026-12-01T10:00:00+00:00", "docs: add CLAUDE.md"),
            ("ddd4444", "2026-11-30T10:00:00+00:00", "Fix!: broken link"),
            ("eee5555", "2026-11-29T10:00:00+00:00", "style: center About on phones"),
        ]
        entries = changelog_script.build_entries(commits, ["feat", "fix", "style"], limit=10)
        self.assertEqual([e["hash"] for e in entries], ["aaa1111", "ddd4444", "eee5555"])
        self.assertEqual(entries[0]["subject"], "Links-first hero row")
        self.assertEqual(entries[0]["scope"], "home")
        self.assertEqual(entries[1]["type"], "fix")

    def test_limit(self) -> None:
        commits = [(f"h{i}", "2026-12-01T00:00:00+00:00", f"feat: change {i}") for i in range(5)]
        self.assertEqual(len(changelog_script.build_entries(commits, ["feat"], limit=2)), 2)

    @skipUnless(shutil.which("git"), "git is not installed")
    def test_reads_a_real_repository(self) -> None:
        repo = Path(tempfile.mkdtemp())
        try:
            run = lambda *args: subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
            run("init", "-q")
            for subject in ("feat: first feature", "chore: tidy", "fix: a bug"):
                run("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", subject)
            out = repo / "log.json"
            self.assertEqual(changelog_script.main(["--repo", str(repo), "--out", str(out)]), 0)
            payload = json.loads(out.read_text())
        finally:
            shutil.rmtree(repo, ignore_errors=True)
        self.assertEqual([e["subject"] for e in payload["entries"]], ["A bug", "First feature"])
    #endregion


class RecentLogPageTests(SimpleTestCase):
    #region Site
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.path = self.folder / "changelog.json"
        self.override = override_settings(RECENT_LOG_FILE=self.path)
        self.override.enable()

    def tearDown(self) -> None:
        self.override.disable()
        shutil.rmtree(self.folder, ignore_errors=True)

    def entries(self, count: int) -> list[dict[str, str]]:
        return [
            {"hash": f"abc{i:04d}", "date": f"2026-11-{20 - i:02d}T12:00:00+00:00", "type": "feat",
             "scope": "", "subject": f"Change number {i}"}
            for i in range(count)
        ]

    def test_missing_file_means_empty_log(self) -> None:
        self.assertEqual(recent_log(), [])
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "No changes logged yet.")

    def test_home_shows_latest_three(self) -> None:
        write_log(self.path, self.entries(5))
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "abc0000")
        self.assertContains(response, "Change number 2")
        self.assertNotContains(response, "Change number 3")
        self.assertContains(response, f'href="{reverse("core:log")}"')

    def test_full_log_page_lists_everything(self) -> None:
        write_log(self.path, self.entries(5))
        response = self.client.get(reverse("core:log"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Change number 4")
        self.assertContains(response, '<span class="status-bar__label">log</span>', html=True)

    def test_entries_link_to_their_commits(self) -> None:
        write_log(self.path, self.entries(2))
        commit = "https://github.com/orgenom/PersonalSite/commit/abc0000"
        self.assertEqual(recent_log()[0].url, commit)
        self.assertContains(self.client.get(reverse("core:home")), f'href="{commit}"')
        self.assertContains(self.client.get(reverse("core:log")), f'href="{commit}"')

    def test_empty_commit_url_shows_plain_hashes(self) -> None:
        write_log(self.path, self.entries(1))
        with override_settings(RECENT_LOG_COMMIT_URL=""):
            self.assertEqual(recent_log()[0].url, "")
            response = self.client.get(reverse("core:log"))
        self.assertContains(response, "abc0000")
        self.assertNotContains(response, "/commit/")

    def test_malformed_entries_are_skipped(self) -> None:
        write_log(self.path, [{"hash": "x"}, *self.entries(1)])
        self.assertEqual([e.hash for e in recent_log()], ["abc0000"])
    #endregion
