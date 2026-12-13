from __future__ import annotations

from typing import Any, Final

from django.http import Http404, HttpRequest, HttpResponse
from django.views.generic import TemplateView

from .atlas import find_atlas
from .changelog import recent_log
from .content import Entry, Project, get_store


class HomePageView(TemplateView):
    """Render the landing page: featured projects and the latest posts from ``content/``."""

    template_name = "core/home.html"
    latest_posts = 3
    latest_log = 3

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``projects`` (featured, in list order), ``posts`` and ``log`` (the newest few of each)."""
        context = super().get_context_data(**kwargs)
        store = get_store()
        projects: list[Project] = store.all("projects")  # type: ignore[assignment]
        context["projects"] = [project for project in projects if project.featured]
        context["posts"] = store.all("posts")[: self.latest_posts]
        context["project_count"] = len(projects)
        context["log"] = recent_log(self.latest_log)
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
    """All projects, featured or not."""

    entry_type = "projects"
    template_name = "core/project_list.html"


class ProjectDetailView(ContentDetailView):
    """A project's README-style page, with its Code Atlas beside it when one is published."""

    entry_type = "projects"
    template_name = "core/project_detail.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add ``atlas``: the published atlas named by the project's ``atlas`` field, or ``None``."""
        context = super().get_context_data(**kwargs)
        context["atlas"] = find_atlas(context["entry"].atlas)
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
