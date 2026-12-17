from __future__ import annotations

from typing import Any, Final

from django.conf import settings
from django.http import FileResponse, Http404, HttpRequest, HttpResponse, JsonResponse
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
from .gallery import find_gallery, find_photos, load_reel_settings
from .resume import DOWNLOAD_NAME, load_resume, pdf_path, shown_slug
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
        ``photos``, ``reel`` (core.gallery.ReelSettings) and ``photo_aspect`` for the reel beside the name (core/gallery.py)."""
        context = super().get_context_data(**kwargs)
        store = get_store()
        projects: list[Project] = store.all("projects")  # type: ignore[assignment]
        context["projects"] = [project for project in projects if project.featured]
        context["posts"] = store.all("posts")[: self.latest_posts]
        context["project_count"] = len(projects)
        context["log"] = recent_log(self.latest_log)
        context["photos"] = find_photos()
        context["reel"] = load_reel_settings()
        context["photo_aspect"] = getattr(settings, "HOME_PHOTOS_ASPECT", "16 / 10")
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


#region Resume
class ResumeView(TemplateView):
    """The resume as a page. The site-wide resume dialog loads this page and shows its sheet."""

    template_name = "core/resume.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``resume`` (core.resume.Resume): the version in content/resumes/ marked ``shown``.

        Raises:
            Http404: If there is no resume file.
        """
        context = super().get_context_data(**kwargs)
        resume = load_resume()
        if resume is None:
            raise Http404("No resume")
        context["resume"] = resume
        return context


def resume_pdf(request: HttpRequest) -> FileResponse:
    """Serve the shown resume's PDF from content/resumes/ (made by scripts/make_resume_pdf.py).

    It opens in the browser by default; with ``?download`` in the URL it is sent as an attachment.

    Raises:
        Http404: If the PDF has not been generated.
    """
    slug = shown_slug()
    path = pdf_path(slug) if slug else None
    if path is None or not path.is_file():
        raise Http404("No resume PDF")
    return FileResponse(
        path.open("rb"),
        as_attachment="download" in request.GET,
        filename=DOWNLOAD_NAME,
        content_type="application/pdf",
    )
#endregion
