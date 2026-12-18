"""The resume versions: their data files, the /resume/ page, the site-wide dialog and the generated PDFs."""

from __future__ import annotations

from django.test import SimpleTestCase
from django.urls import reverse

from core.content import ContentError
from core.resume import load_resume, parse_resume, pdf_path, resume_slugs, shown_slug, source_fingerprint, source_path

from .content_helpers import TemporaryContent


class ResumeDataTests(SimpleTestCase):
    # region Parsing
    def test_parses_sections_entries_rows_and_inline_markdown(self) -> None:
        resume = parse_resume(
            {
                "name": "Ada",
                "summary": "Wrote **the** first program",
                "links": [{"label": "ada.dev", "url": "https://ada.dev"}],
                "sections": [
                    {"title": "Work", "entries": [{"title": "Analyst", "org": "Engine Co", "bullets": ["Used *cards*"]}]},
                    {"title": "Skills", "rows": [{"label": "Math", "text": "All of it"}]},
                ],
            }
        )
        self.assertEqual(resume.summary, "Wrote <strong>the</strong> first program")
        self.assertEqual(resume.sections[0].entries[0].bullets, ("Used <em>cards</em>",))
        self.assertEqual(resume.sections[1].rows[0].label, "Math")

    def test_rejects_missing_and_mistyped_fields(self) -> None:
        with self.assertRaisesMessage(ContentError, "'name' is required"):
            parse_resume({})
        with self.assertRaisesMessage(ContentError, "'bullets' must be a list of strings"):
            parse_resume({"name": "Ada", "sections": [{"title": "Work", "entries": [{"title": "A", "bullets": "x"}]}]})

    def test_every_real_version_loads_and_one_is_shown(self) -> None:
        slugs = resume_slugs()
        self.assertIn(shown_slug(), slugs)
        for slug in slugs:
            resume = load_resume(slug)
            assert resume is not None
            self.assertEqual(resume.name, "Christian Monegro", slug)  # from _common.toml
            self.assertTrue(resume.links, slug)
            self.assertTrue(resume.sections, slug)
    # endregion

    # region Versions
    def _write(self, content: TemporaryContent, name: str, text: str) -> None:
        folder = content.root / "resumes"
        folder.mkdir(exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")

    def test_a_version_overrides_common_keys_and_the_shown_one_is_default(self) -> None:
        with TemporaryContent() as content:
            self._write(content, "_common.toml", 'name = "Ada"\nlocation = "London"')
            self._write(content, "dev.toml", 'label = "Developer"\nlocation = "Paris"')
            self._write(content, "ops.toml", "shown = true")
            self.assertEqual(resume_slugs(), ["dev", "ops"])
            self.assertEqual(load_resume().slug, "ops")
            self.assertEqual((load_resume("dev").location, load_resume("ops").location), ("Paris", "London"))
            self.assertEqual((load_resume("dev").label, load_resume("ops").label), ("Developer", "Ops"))
            self.assertIsNone(load_resume("_common"))
            self.assertIsNone(load_resume("missing"))

    def test_exactly_one_version_is_shown(self) -> None:
        with TemporaryContent() as content:
            self._write(content, "_common.toml", 'name = "Ada"')
            self._write(content, "a.toml", "")
            with self.assertRaisesMessage(ContentError, "exactly one version needs shown = true (found 0"):
                load_resume()
            self._write(content, "b.toml", "shown = true")
            self._write(content, "c.toml", "shown = true")
            with self.assertRaisesMessage(ContentError, "(found 2"):
                load_resume()

    def test_picking_another_shown_version_keeps_pdfs_current(self) -> None:
        with TemporaryContent() as content:
            self._write(content, "a.toml", 'name = "Ada"\nshown = true')
            before = source_fingerprint("a")
            self._write(content, "a.toml", 'name = "Ada"\nshown = false')
            self.assertEqual(source_fingerprint("a"), before)
            self._write(content, "a.toml", 'name = "Ada Lovelace"\nshown = false')
            self.assertNotEqual(source_fingerprint("a"), before)
    # endregion

    # region PDF
    def test_every_pdf_matches_its_sources(self) -> None:
        """Each version's PDF was made from its current TOML, _common.toml, template and stylesheet."""
        for slug in resume_slugs():
            hint = f"{slug}.pdf is stale or missing: run python scripts/make_resume_pdf.py"
            self.assertTrue(pdf_path(slug).is_file(), hint)
            self.assertTrue(source_path(slug).is_file(), hint)
            self.assertEqual(source_path(slug).read_text().strip(), source_fingerprint(slug), hint)
    # endregion


class ResumeViewTests(SimpleTestCase):
    # region Page and dialog
    def test_resume_page_shows_the_sheet_and_a_download_button(self) -> None:
        response = self.client.get(reverse("core:resume"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-resume-sheet")
        self.assertContains(response, "data-resume-page")
        self.assertContains(response, 'class="resume__name">Christian Monegro</h1>', html=False)
        self.assertContains(response, f'href="{reverse("core:resume-pdf")}?download" download')
        self.assertContains(response, "core/css/resume.css")
        self.assertContains(response, 'data-resume-open aria-current="page"')

    def test_resume_page_keeps_cloudflare_email_obfuscation_off_the_sheet(self) -> None:
        # The dialog lifts the sheet out of this page, where Cloudflare's decoder never runs, so the address must stay plain.
        html = self.client.get(reverse("core:resume")).content.decode()
        start, end = html.index("<!--email_off-->"), html.index("<!--/email_off-->")
        self.assertLess(start, html.index("data-resume-sheet"))
        self.assertLess(html.index('href="mailto:'), end)

    def test_every_page_has_the_dialog_and_the_button_opens_it(self) -> None:
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "data-resume-dialog")
        self.assertContains(response, f'href="{reverse("core:resume")}" data-hotkey="r" data-resume-open')
        self.assertContains(response, "core/js/resume.js")
        # The sheet itself is only fetched when the dialog opens, and its stylesheet with it.
        self.assertNotContains(response, "data-resume-sheet")
        self.assertNotContains(response, 'rel="stylesheet" href="/static/core/css/resume.css"')

    def test_no_resume_file_means_404(self) -> None:
        with TemporaryContent():
            self.assertEqual(self.client.get(reverse("core:resume")).status_code, 404)
            self.assertEqual(self.client.get(reverse("core:resume-pdf")).status_code, 404)
    # endregion

    # region PDF
    def test_pdf_opens_inline_or_downloads(self) -> None:
        response = self.client.get(reverse("core:resume-pdf"))
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response["Content-Disposition"].startswith("inline"))
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))
        download = self.client.get(reverse("core:resume-pdf") + "?download")
        self.assertEqual(download["Content-Disposition"], 'attachment; filename="Christian-Monegro-Resume.pdf"')
    # endregion
