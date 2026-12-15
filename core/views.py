from __future__ import annotations

from typing import Any, Final

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template import TemplateDoesNotExist
from django.template.loader import get_template
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.cache import cache_control
from django.views.generic import TemplateView

from .atlas import find_atlas
from .changelog import recent_log
from .content import Entry, Project, get_store
from .gallery import find_gallery, find_photos
from .seo import absolute_url, sitemap_entries

TITLE_TEMPLATE = "core/components/titles/{slug}.svg"


def title_template(slug: str) -> str:
    """The drawn ASCII title for a project (made by ``scripts/make_banner.py --one-line``), or ``""``."""
    name = TITLE_TEMPLATE.format(slug=slug)
    try:
        get_template(name)
    except TemplateDoesNotExist:
        return ""
    return name


class HomePageView(TemplateView):
    """Render the landing page: the photo reel, featured projects and the latest posts from ``content/``."""

    template_name = "core/home.html"
    latest_posts = 3
    latest_log = 3

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``projects`` (featured, in list order), ``posts`` and ``log`` (the newest few of each), and
        ``photos`` with ``photo_seconds``, ``photo_aspect`` and ``photo_style`` for the reel beside the name (core/gallery.py)."""
        context = super().get_context_data(**kwargs)
        store = get_store()
        projects: list[Project] = store.all("projects")  # type: ignore[assignment]
        context["projects"] = [project for project in projects if project.featured]
        context["posts"] = store.all("posts")[: self.latest_posts]
        context["project_count"] = len(projects)
        context["log"] = recent_log(self.latest_log)
        context["photos"] = find_photos()
        context["photo_seconds"] = getattr(settings, "HOME_PHOTOS_SECONDS", 6)
        context["photo_aspect"] = getattr(settings, "HOME_PHOTOS_ASPECT", "4 / 3")
        context["photo_style"] = getattr(settings, "HOME_PHOTOS_STYLE", "frame")
        return context


class RecentLogView(TemplateView):
    """The full Recent Log: every site change kept by ``scripts/changelog.py``."""

    template_name = "core/log.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``log``, every entry newest first."""
        context = super().get_context_data(**kwargs)
        context["log"] = recent_log()
        return context


#region Content pages
class ContentListView(TemplateView):
    """List every visible entry of one content type.

    Subclasses set ``entry_type`` (a name registered in ``core.content``) and ``template_name``.
    A ``?tag=`` query narrows the list to entries carrying that tag.
    """

    entry_type: str = ""

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``entries``, ``tags`` (all tags of the type) and ``active_tag``."""
        context = super().get_context_data(**kwargs)
        store = get_store()
        entries: list[Entry] = store.all(self.entry_type)
        active_tag = self.request.GET.get("tag", "").strip().lower()
        if active_tag:
            entries = [entry for entry in entries if active_tag in entry.tags]
        context.update(entries=entries, tags=store.tags(self.entry_type), active_tag=active_tag)
        return context


class ContentDetailView(TemplateView):
    """Show one entry of a content type, looked up by the ``slug`` URL argument.

    Subclasses set ``entry_type`` and ``template_name``. Unknown slugs and hidden drafts are 404s.
    """

    entry_type: str = ""

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``entry`` plus ``newer`` and ``older``, its neighbours in list order."""
        context = super().get_context_data(**kwargs)
        store = get_store()
        entry = store.get(self.entry_type, kwargs["slug"])
        if entry is None:
            raise Http404(f"No {self.entry_type} entry '{kwargs['slug']}'")
        newer, older = store.neighbours(self.entry_type, entry.slug)
        context.update(entry=entry, newer=newer, older=older)
        return context


class ProjectListView(ContentListView):
    """All projects, featured or not: the pinned one large, then the rest as rows, then the lab."""

    entry_type = "projects"
    template_name = "core/project_list.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``pinned`` (the first pinned project, or ``None``), ``pinned_atlas``, ``features`` and ``lab``."""
        context = super().get_context_data(**kwargs)
        entries: list[Project] = context["entries"]
        pinned = next((project for project in entries if project.pinned and not project.is_lab), None)
        context.update(
            pinned=pinned,
            pinned_atlas=find_atlas(pinned.atlas) if pinned and pinned.banner_is_atlas else None,
            features=[project for project in entries if not project.is_lab and project is not pinned],
            lab=[project for project in entries if project.is_lab],
        )
        return context


class ProjectDetailView(ContentDetailView):
    """A project's case-study page: banner, title, write-up, parts, screenshots and its Code Atlas."""

    entry_type = "projects"
    template_name = "core/project_detail.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``atlas`` (the published atlas the project names, or ``None``), ``gallery`` and ``title_svg``."""
        context = super().get_context_data(**kwargs)
        entry: Project = context["entry"]
        context.update(
            atlas=find_atlas(entry.atlas),
            gallery=find_gallery(entry.slug),
            title_svg=title_template(entry.slug),
        )
        return context


class ProjectShotsView(ContentDetailView):
    """Every screenshot of a project, which the "+N more" tile opens. A project without any is a 404."""

    entry_type = "projects"
    template_name = "core/project_shots.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``gallery``."""
        context = super().get_context_data(**kwargs)
        gallery = find_gallery(context["entry"].slug)
        if not gallery.shots:
            raise Http404("This project has no screenshots")
        context["gallery"] = gallery
        return context


class PostListView(ContentListView):
    """All posts, newest first, filterable by tag."""

    entry_type = "posts"
    template_name = "core/post_list.html"


class PostDetailView(ContentDetailView):
    """One post."""

    entry_type = "posts"
    template_name = "core/post_detail.html"
#endregion


#region Search and sharing
# Paths crawlers have no reason to visit. The admin path is left out on purpose: listing it would publish it.
ROBOTS_DISALLOW: Final[tuple[str, ...]] = ("/comments/",)
ICON_SIZES: Final[tuple[int, ...]] = (192, 512)


@cache_control(max_age=86400, public=True)
def robots_txt(request: HttpRequest) -> HttpResponse:
    """robots.txt: everything may be crawled except ``ROBOTS_DISALLOW``, and where the sitemap is."""
    lines = ["User-agent: *", *(f"Disallow: {path}" for path in ROBOTS_DISALLOW), ""]
    lines.append(f"Sitemap: {absolute_url(reverse('core:sitemap'))}")
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@cache_control(max_age=3600, public=True)
def sitemap_xml(request: HttpRequest) -> HttpResponse:
    """sitemap.xml: every public page, from the sections in ``core.seo.SITEMAP_SECTIONS``."""
    return render(request, "core/sitemap.xml", {"entries": sitemap_entries()}, content_type="application/xml")


@cache_control(max_age=86400, public=True)
def web_manifest(request: HttpRequest) -> JsonResponse:
    """The web app manifest: name, colours and icons for "add to home screen".

    It is a view rather than a static file so the icon URLs carry their content hashes.
    """
    icons = [
        {"src": static(f"core/icons/icon-{size}.png"), "sizes": f"{size}x{size}", "type": "image/png"}
        for size in ICON_SIZES
    ]
    icons.append(
        {"src": static("core/icons/icon-maskable-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
    )
    manifest = {
        "name": settings.SITE_NAME,
        "short_name": settings.SITE_SHORT_NAME,
        "description": settings.SITE_DESCRIPTION,
        "start_url": "/",
        "display": "browser",
        "background_color": "#07080d",
        "theme_color": "#07080d",
        "icons": icons,
    }
    response = JsonResponse(manifest)
    response["Content-Type"] = "application/manifest+json"
    return response


def favicon_ico(request: HttpRequest) -> HttpResponse:
    """``/favicon.ico``, which browsers and crawlers ask for whatever the page links: sent to the hashed icon."""
    return redirect(static("core/icons/favicon.ico"))


def apple_touch_icon(request: HttpRequest) -> HttpResponse:
    """``/apple-touch-icon.png``, which iOS and some link previewers ask for directly."""
    return redirect(static("core/icons/apple-touch-icon.png"))
#endregion


def _build_resume_pdf() -> bytes:
    """Generate a minimal single-page PDF for download."""

    content_stream = (
        b"BT\n"
        b"/F1 18 Tf\n"
        b"72 712 Td\n"
        b"(PersonalSite Resume Placeholder) Tj\n"
        b"ET\n"
    )
    pdf_objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n"
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] " 
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\n"
            b"endobj\n"
        ),
        (
            b"4 0 obj\n"
            + f"<< /Length {len(content_stream)} >>\n".encode("ascii")
            + b"stream\n"
            + content_stream
            + b"endstream\n"
            + b"endobj\n"
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    buffer = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in pdf_objects:
        offsets.append(len(buffer))
        buffer.extend(obj)
    xref_offset = len(buffer)
    buffer.extend(b"xref\n")
    buffer.extend(f"0 {len(offsets)}\n".encode("ascii"))
    buffer.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        buffer.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    buffer.extend(b"trailer\n")
    buffer.extend(b"<< /Root 1 0 R /Size ")
    buffer.extend(str(len(offsets)).encode("ascii"))
    buffer.extend(b" >>\n")
    buffer.extend(b"startxref\n")
    buffer.extend(str(xref_offset).encode("ascii"))
    buffer.extend(b"\n%%EOF\n")
    return bytes(buffer)


RESUME_PDF_BYTES: Final[bytes] = _build_resume_pdf()


def resume_pdf(request: HttpRequest) -> HttpResponse:
    """Serve the placeholder resume PDF."""

    response = HttpResponse(RESUME_PDF_BYTES, content_type="application/pdf")
    response["Content-Disposition"] = 'inline; filename=\"personal-site-resume.pdf\"'
    return response
