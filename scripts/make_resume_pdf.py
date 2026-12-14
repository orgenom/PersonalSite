#!/usr/bin/env python3
"""Print content/resume.toml to content/resume.pdf, the file the site's download button serves.

The PDF is the same sheet the site shows (components/resume_sheet.html styled by core/css/resume.css),
printed by headless Chromium on US Letter. Run it after editing the resume, its template or its CSS:

    pip install playwright        # only this script needs it, not the site
    python -m playwright install chromium
    python scripts/make_resume_pdf.py
    python scripts/make_resume_pdf.py --check       just say whether the PDF is up to date

Beside the PDF it writes resume.pdf.source, a fingerprint of everything the PDF was made from; the test
suite compares it with the sources, so a resume edit without a new PDF fails the tests instead of shipping
a stale download.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# region Django
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "personal_site.settings")

import django  # noqa: E402

django.setup()

from django.template.loader import render_to_string  # noqa: E402

from core.resume import PDF_SOURCE_FILE, content_dir, load_resume, pdf_path, source_fingerprint  # noqa: E402
# endregion

CSS_PATH = ROOT / "core" / "static" / "core" / "css" / "resume.css"


# region Printing
def render_html() -> str:
    """The print page as HTML, pointing at resume.css on disk.

    Raises:
        SystemExit: If content/resume.toml does not exist.
    """
    resume = load_resume()
    if resume is None:
        raise SystemExit(f"No resume at {content_dir() / 'resume.toml'}")
    return render_to_string("core/resume_print.html", {"resume": resume, "css_href": CSS_PATH.as_uri()})


def print_pdf(html: str, out: Path, chromium: str | None) -> int:
    """Print the HTML to a PDF with headless Chromium.

    Args:
        html: The page from ``render_html``.
        out: Where to write the PDF.
        chromium: Optional path to a Chromium binary (Playwright's own is used otherwise).

    Returns:
        The number of pages printed.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise SystemExit("Needs Playwright: pip install playwright && python -m playwright install chromium") from error

    # The page is loaded from a file next to nothing in particular; resume.css and its fonts load by file:// URL.
    with tempfile.TemporaryDirectory() as folder:
        page_file = Path(folder) / "resume.html"
        page_file.write_text(html, encoding="utf-8")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=chromium) if chromium else playwright.chromium.launch()
            page = browser.new_page()
            page.goto(page_file.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.emulate_media(media="print")
            pdf = page.pdf(format="Letter", prefer_css_page_size=True, print_background=True)
            browser.close()
    out.write_bytes(pdf)
    return pdf.count(b"/Type /Page") - pdf.count(b"/Type /Pages")
# endregion


# region Command line
def main() -> int:
    """Print the PDF, or with --check report whether it is current. Returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only check that the PDF matches its sources")
    parser.add_argument("--chromium", help="path to a Chromium binary to print with")
    args = parser.parse_args()

    source_file = content_dir() / PDF_SOURCE_FILE
    fingerprint = source_fingerprint()
    if args.check:
        current = source_file.is_file() and source_file.read_text().strip() == fingerprint and pdf_path().is_file()
        print("resume.pdf is up to date" if current else "resume.pdf is stale: run python scripts/make_resume_pdf.py")
        return 0 if current else 1

    pages = print_pdf(render_html(), pdf_path(), args.chromium)
    source_file.write_text(fingerprint + "\n", encoding="utf-8")
    print(f"Wrote {pdf_path().relative_to(ROOT)} ({pages} page{'s' if pages != 1 else ''})")
    if pages > 1:
        print("Note: the resume runs past one page.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
# endregion
