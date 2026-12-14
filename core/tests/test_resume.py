"""The resume: its data file, the /resume/ page, the site-wide dialog and the generated PDF."""

from __future__ import annotations

from django.test import SimpleTestCase
from django.urls import reverse

from core.content import ContentError
from core.resume import PDF_SOURCE_FILE, content_dir, load_resume, parse_resume, pdf_path, source_fingerprint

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

    def test_the_real_resume_loads(self) -> None:
        resume = load_resume()
        assert resume is not None
        self.assertEqual(resume.name, "Christian Monegro")
        self.assertTrue(resume.sections)
    # endregion

    # region PDF
    def test_pdf_matches_its_sources(self) -> None:
        """content/resume.pdf was made from the current resume, template and stylesheet."""
        self.assertTrue(pdf_path().is_file(), "content/resume.pdf is missing: run python scripts/make_resume_pdf.py")
        stored = (content_dir() / PDF_SOURCE_FILE).read_text().strip()
        self.assertEqual(stored, source_fingerprint(), "resume.pdf is stale: run python scripts/make_resume_pdf.py")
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
