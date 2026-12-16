"""Tests for finding published Code Atlas maps, the project page's atlas panel, and scripts/atlas.py."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.atlas import find_atlas

from .content_helpers import TemporaryContent

SITE = {
    "title": "Demo Atlas",
    "atlas": "atlas/demo-0123456789.atlas.json",
    "published_at": "2026-12-13T03:49:13Z",
    "generated_at": "2026-12-12T15:08:41Z",
    "sources": [{"id": "demo", "atlas": "ade459d31ee26d50981cd8d7df471ff9dcf52c10"}],
}
VIEWER_URL = "/static/atlases/_viewer/index.html"
SITE_QUERY = "site=/static/atlases/demo/site.json"
# The site's look for the viewer (settings.ATLAS_UI_CSS), after the site query.
UI_QUERY = "ui=/static/core/css/atlas-ui.css"


class AtlasTests(TestCase):
    #region Setup
    def setUp(self) -> None:
        self.static = Path(tempfile.mkdtemp())
        viewer = self.static / "atlases" / "_viewer"
        viewer.mkdir(parents=True)
        (viewer / "index.html").write_text("<!doctype html><title>viewer</title>", encoding="utf-8")
        folder = self.static / "atlases" / "demo"
        folder.mkdir()
        (folder / "site.json").write_text(json.dumps(SITE), encoding="utf-8")
        self.override = override_settings(STATICFILES_DIRS=[self.static])
        self.override.enable()

    def tearDown(self) -> None:
        self.override.disable()
        shutil.rmtree(self.static, ignore_errors=True)

    def _write_stories(self) -> None:
        """Publish the demo atlas file with two stories, one without a summary."""
        folder = self.static / "atlases" / "demo" / "atlas"
        folder.mkdir(exist_ok=True)
        stories = [
            {"id": "demo/checkout", "name": "A shopper checks out", "summary": "From the cart to a receipt.", "beats": []},
            {"id": "demo/signup", "name": "A visitor signs up", "beats": []},
            {"name": "No id, so left out"},
        ]
        (folder / "demo-0123456789.atlas.json").write_text(json.dumps({"stories": stories}), encoding="utf-8")
    #endregion

    #region Lookup
    def test_finds_published_atlas_in_the_shared_viewer(self) -> None:
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(atlas.url, f"{VIEWER_URL}?{SITE_QUERY}&{UI_QUERY}")
        self.assertEqual(atlas.embed_url, f"{VIEWER_URL}?embed=1&full=0&{SITE_QUERY}&{UI_QUERY}")
        self.assertEqual(atlas.title, "Demo Atlas")
        assert atlas.published_at is not None and atlas.mapped_at is not None
        self.assertEqual((atlas.published_at.day, atlas.mapped_at.day), (13, 12))

    def test_without_a_site_look_the_viewer_keeps_its_own(self) -> None:
        with override_settings(ATLAS_UI_CSS=""):
            atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(atlas.url, f"{VIEWER_URL}?{SITE_QUERY}")
        self.assertNotIn("ui=", atlas.embed_url)
        self.assertEqual(atlas.revision, "ade459d")
        self.assertEqual(atlas.poster_url, "")

    def test_poster_is_picked_up(self) -> None:
        (self.static / "atlases" / "demo.jpg").write_bytes(b"\xff\xd8\xff")
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(atlas.poster_url, "/static/atlases/demo.jpg")

    def test_needs_the_shared_viewer(self) -> None:
        shutil.rmtree(self.static / "atlases" / "_viewer")
        self.assertIsNone(find_atlas("demo"))

    def test_reads_the_atlas_stories_and_leaves_them_to_the_page(self) -> None:
        self._write_stories()
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual([story.id for story in atlas.stories], ["demo/checkout", "demo/signup"])
        self.assertEqual(atlas.stories[1].summary, "")
        assert atlas.featured is not None
        self.assertEqual(atlas.featured.name, "A shopper checks out")
        self.assertEqual(atlas.embed_url, f"{VIEWER_URL}?embed=1&full=0&stories=page&{SITE_QUERY}&{UI_QUERY}")

    def test_no_stories_without_an_atlas_file_inside_the_folder(self) -> None:
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(atlas.stories, ())
        self.assertIsNone(atlas.featured)
        outside = self.static / "atlases" / "outside.atlas.json"
        outside.write_text(json.dumps({"stories": [{"id": "x", "name": "X"}]}), encoding="utf-8")
        site = self.static / "atlases" / "demo" / "site.json"
        site.write_text(json.dumps({**SITE, "atlas": "../outside.atlas.json"}), encoding="utf-8")
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(atlas.stories, ())

    def test_lists_what_the_viewer_loads_up_front_with_sizes(self) -> None:
        viewer = self.static / "atlases" / "_viewer"
        (viewer / "assets").mkdir()
        (viewer / "assets" / "main-AbC_12-x.js").write_bytes(b"x" * 300)
        (viewer / "assets" / "style-Zz.css").write_bytes(b"y" * 40)
        (viewer / "index.html").write_text(
            '<script type="module" crossorigin src="./assets/main-AbC_12-x.js"></script>'
            '<link rel="modulepreload" href="./assets/main-AbC_12-x.js">'
            '<link rel="stylesheet" href="./assets/style-Zz.css">'
            '<link rel="icon" href="./assets/style-Zz.css">'
            '<script src="https://cdn.example.com/x.js"></script>'
            '<script src="../outside.js"></script>'
            '<script src="./assets/missing.js"></script>',
            encoding="utf-8",
        )
        (self.static / "atlases" / "outside.js").write_text("x", encoding="utf-8")
        data = self.static / "atlases" / "demo" / "atlas"
        data.mkdir()
        (data / "demo-0123456789.atlas.json").write_bytes(b"z" * 1000)
        atlas = find_atlas("demo")
        assert atlas is not None
        self.assertEqual(
            atlas.preload,
            (("/static/atlases/_viewer/assets/main-AbC_12-x.js", 300), ("/static/atlases/_viewer/assets/style-Zz.css", 40)),
        )
        site_bytes = (self.static / "atlases" / "demo" / "site.json").stat().st_size
        self.assertEqual(atlas.data_bytes, site_bytes + 1000)
        self.assertEqual(json.loads(atlas.preload_json)[1], ["/static/atlases/_viewer/assets/style-Zz.css", 40])

    def test_missing_or_unsafe_slugs(self) -> None:
        for slug in ("", "nope", "../demo", "demo/../demo", "_viewer", ".hidden", "a\\b"):
            self.assertIsNone(find_atlas(slug), slug)
    #endregion

    #region Project page
    def test_project_page_shows_click_to_load_panel(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"\nstatus = "building"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, "atlas open demo")
        self.assertContains(response, f'href="{VIEWER_URL}?{SITE_QUERY}&amp;{UI_QUERY}"', count=2)
        self.assertContains(response, f'data-atlas-embed="{VIEWER_URL}?embed=1&amp;full=0&amp;{SITE_QUERY}&amp;{UI_QUERY}"')
        self.assertContains(response, 'data-hotkey="a"')
        self.assertContains(response, "core/js/atlas.js")
        self.assertNotContains(response, "<iframe")
        # This viewer loads nothing up front, so there is nothing for the panel to fetch first.
        self.assertNotContains(response, "data-atlas-preload")
        # Every atlas leads the page, above the title, drawn once.
        html = response.content.decode()
        self.assertContains(response, "atlas--banner", count=1)
        self.assertLess(html.index("data-atlas "), html.index('id="project-title"'))
        self.assertContains(response, "<code>ade459d</code>")
        self.assertContains(response, "Dec 12, 2026")
        self.assertContains(response, '<span class="status status--building">building</span>')
        self.assertContains(response, "the code has likely moved on")

    def test_project_page_leads_with_a_story_and_lists_them_for_the_player(self) -> None:
        self._write_stories()
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, 'data-atlas-featured="demo/checkout"')
        self.assertContains(response, "stories=page")
        self.assertContains(response, "watch the story")
        self.assertContains(response, "explore the map")
        self.assertContains(response, "◆ a story through the code · 1 of 2")
        self.assertContains(response, "A shopper checks out", count=2)
        self.assertContains(response, 'data-atlas-story="demo/signup"')
        self.assertNotContains(response, "2 stories through the code")
        self.assertContains(response, "data-atlas-stage")
        self.assertContains(response, "data-atlas-stories hidden")

    def test_panel_carries_the_viewer_files_to_fetch_first(self) -> None:
        viewer = self.static / "atlases" / "_viewer"
        (viewer / "assets").mkdir()
        (viewer / "assets" / "main-AbCd1234.js").write_bytes(b"x" * 12)
        (viewer / "index.html").write_text('<script type="module" src="./assets/main-AbCd1234.js"></script>', encoding="utf-8")
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, 'data-atlas-preload="[[&quot;/static/atlases/_viewer/assets/main-AbCd1234.js&quot;,12]]"')
        self.assertContains(response, "data-atlas-data-bytes=")

    def test_banner_still_is_not_lazy(self) -> None:
        (self.static / "atlases" / "demo.jpg").write_bytes(b"\xff\xd8\xff")
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, 'src="/static/atlases/demo.jpg"')
        self.assertContains(response, 'class="atlas__poster"')
        self.assertContains(response, 'fetchpriority="high"')
        self.assertNotContains(response, 'loading="lazy"')

    def test_atlas_as_banner_is_drawn_once_at_the_top(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"\nbanner = "atlas"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, "atlas--banner", count=1)
        self.assertContains(response, "data-atlas-embed", count=1)
        html = response.content.decode()
        self.assertLess(html.index("atlas--banner"), html.index('id="project-title"'))

    def test_live_project_does_not_say_the_code_moved_on(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"\nstatus = "live"')
            response = self.client.get(reverse("core:project-detail", args=["demo"]))
        self.assertContains(response, "status--live")
        self.assertNotContains(response, "the code has likely moved on")

    def test_project_without_published_atlas_has_no_panel(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "other.md", 'title = "Other"\natlas = "not-published"')
            response = self.client.get(reverse("core:project-detail", args=["other"]))
        self.assertNotContains(response, "data-atlas")
        self.assertNotContains(response, "core/js/atlas.js")

    def test_project_list_shows_status_and_atlas_badges(self) -> None:
        with TemporaryContent() as content:
            content.write("projects", "demo.md", 'title = "Demo"\natlas = "demo"\nstatus = "prototype"')
            response = self.client.get(reverse("core:project-list"))
        self.assertContains(response, '<span class="status status--prototype">prototype</span>')
        self.assertContains(response, '<span class="badge">atlas</span>')
    #endregion


def load_script() -> ModuleType:
    """Import scripts/atlas.py, which is a script and not a package module."""
    path = Path(settings.BASE_DIR) / "scripts" / "atlas.py"
    spec = importlib.util.spec_from_file_location("atlas_script", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["atlas_script"] = module
    spec.loader.exec_module(module)
    return module


class RepositoryAtlasTests(SimpleTestCase):
    def test_every_listed_atlas_is_published(self) -> None:
        """Each atlas in atlases.toml has a published folder, and the Code Atlas project's one is among them."""
        entries = load_script().read_manifest()
        self.assertIn("code-atlas", entries)
        for slug in entries:
            self.assertIsNotNone(find_atlas(slug), slug)


class AtlasScriptTests(SimpleTestCase):
    """scripts/atlas.py: the manifest, and how a published site is split into viewer and hashed data."""

    def setUp(self) -> None:
        self.script = load_script()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_manifest_rejects_unsafe_slugs_and_missing_fields(self) -> None:
        manifest = self.tmp / "atlases.toml"
        manifest.write_text('[atlas._viewer]\ntitle = "x"\nrepo = "."\natlas = "a.json"\nsource = "s"\n', encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.script.read_manifest(manifest)
        manifest.write_text('[atlas.demo]\ntitle = "x"\n', encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "repo, atlas, source"):
            self.script.read_manifest(manifest)

    def test_unhashed_only_strips_a_content_tag(self) -> None:
        self.assertEqual(self.script.unhashed("codeatlas-0123456789"), "codeatlas")
        self.assertEqual(self.script.unhashed("great-adventure"), "great-adventure")
        self.assertEqual(self.script.unhashed("great-adventure-0123456789"), "great-adventure")

    def test_publish_splits_viewer_and_hashes_data(self) -> None:
        """The viewer goes to _viewer/, the data to <slug>/ with one content tag in every data file name."""
        script = self.script
        work = self.tmp / "work"
        work.mkdir()
        site = work / "site"

        def fake_publish(command: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> str:
            (site / "assets").mkdir(parents=True)
            (site / "atlas").mkdir()
            (site / "index.html").write_text("viewer", encoding="utf-8")
            (site / "assets" / "main.js").write_text("js", encoding="utf-8")
            (site / "gallery.html").write_text("not wanted", encoding="utf-8")
            (site / "atlas" / "demo.atlas.json").write_text("{}", encoding="utf-8")
            (site / "atlas" / "demo.overlay.json").write_text("{}", encoding="utf-8")
            (site / "vocab.json").write_text("{}", encoding="utf-8")
            published = {"atlas": "atlas/demo.atlas.json", "overlay": "atlas/demo.overlay.json", "vocab": "vocab.json"}
            (site / "site.json").write_text(json.dumps(published), encoding="utf-8")
            return ""

        static = self.tmp / "static"
        entry = script.Entry("demo", "Demo", ".", "demo.atlas.json", "demo")
        with mock.patch.object(script, "run", fake_publish), mock.patch.object(script, "STATIC", static), mock.patch.object(script, "VIEWER", static / "_viewer"):
            script.publish(entry, work / "demo.atlas.json", work, ["codeatlas"])

        self.assertEqual(sorted(p.name for p in (static / "_viewer").iterdir()), ["assets", "index.html"])
        written = json.loads((static / "demo" / "site.json").read_text(encoding="utf-8"))
        tag = written["vocab"][len("vocab-") : -len(".json")]
        self.assertEqual(len(tag), script.TAG_LENGTH)
        self.assertEqual(written["atlas"], f"atlas/demo-{tag}.atlas.json")
        self.assertEqual(written["overlay"], f"atlas/demo-{tag}.overlay.json")
        for key in ("atlas", "overlay", "vocab"):
            self.assertTrue((static / "demo" / written[key]).is_file(), key)
