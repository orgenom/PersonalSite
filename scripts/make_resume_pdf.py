#!/usr/bin/env python3
"""Print each resume version in content/resumes/ to its own PDF beside it (developer.toml -> developer.pdf).

The PDFs are the same sheet the site shows (components/resume_sheet.html styled by core/css/resume.css),
printed by headless Chromium on US Letter. The site's download button serves the version marked shown; the
others are for applications. Run it after editing a resume, its template or its CSS:

    pip install playwright        # only this script needs it, not the site
    python -m playwright install chromium
    python scripts/make_resume_pdf.py                  every version whose PDF is out of date
    python scripts/make_resume_pdf.py ai developer     just these, whether or not they are out of date
    python scripts/make_resume_pdf.py --check          just say which PDFs are out of date

Beside each PDF it writes <slug>.pdf.source, a fingerprint of everything that PDF was made from; the test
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

from core.resume import content_dir, load_resume, pdf_path, resume_slugs, source_fingerprint, source_path  # noqa: E402
# endregion

CSS_PATH = ROOT / "core" / "static" / "core" / "css" / "resume.css"


# region Printing
def render_html(slug: str) -> str:
    """One version's print page as HTML, pointing at resume.css on disk.

    Raises:
        SystemExit: If there is no such version.
    """
    resume = load_resume(slug)
    if resume is None:
        raise SystemExit(f"No resume version {slug!r} in {content_dir()}")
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
def is_current(slug: str) -> bool:
    """Whether a version's PDF exists and was made from its current sources."""
    stored = source_path(slug)
    return pdf_path(slug).is_file() and stored.is_file() and stored.read_text().strip() == source_fingerprint(slug)


def main() -> int:
    """Print the PDFs, or with --check report which are stale. Returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("slugs", nargs="*", help="versions to print (default: every out-of-date one)")
    parser.add_argument("--check", action="store_true", help="only check that every PDF matches its sources")
    parser.add_argument("--chromium", help="path to a Chromium binary to print with")
    args = parser.parse_args()

    known = resume_slugs()
    unknown = [slug for slug in args.slugs if slug not in known]
    if unknown:
        raise SystemExit(f"Unknown version(s) {unknown}; there are {known}")
    if args.check:
        stale = [slug for slug in known if not is_current(slug)]
        for slug in known:
            print(f"{slug}.pdf {'is stale' if slug in stale else 'is up to date'}")
        return 1 if stale else 0

    todo = args.slugs or [slug for slug in known if not is_current(slug)]
    if not todo:
        print("Every resume PDF is up to date.")
    long_ones = []
    for slug in todo:
        pages = print_pdf(render_html(slug), pdf_path(slug), args.chromium)
        source_path(slug).write_text(source_fingerprint(slug) + "\n", encoding="utf-8")
        print(f"Wrote {pdf_path(slug).relative_to(ROOT)} ({pages} page{'s' if pages != 1 else ''})")
        if pages > 1:
            long_ones.append(slug)
    if long_ones:
        print(f"Note: these run past one page: {', '.join(long_ones)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
# endregion
