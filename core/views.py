from __future__ import annotations

from typing import Any, Final

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import select_template
from django.views.generic import TemplateView

from .models import BlogListItem, Project, ProjectListItem


class HomePageView(TemplateView):
    """Render the landing page with a friendly greeting."""

    template_name = "core/home.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["greeting"] = "Hello world!"
        context["project_list_items"] = ProjectListItem.objects.select_related(
            "project"
        )
        context["blog_list_items"] = BlogListItem.objects.select_related("blog")
        return context


class ProjectDetailView(TemplateView):
    """Render a detailed project page, using custom templates when available."""

    def get_template_names(self) -> list[str]:
        """Return template names, prioritizing custom project templates."""
        project = get_object_or_404(Project, slug=self.kwargs['slug'])
        return project.template_candidates

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        project = get_object_or_404(Project, slug=kwargs['slug'])
        context["project"] = project
        
        
        template = select_template(self.get_template_names())
        context["is_custom_template"] = template.origin.name in project.template_candidates
        
        return context


class TechIconsDemoView(TemplateView):
    """Render the tech icons demo page."""

    template_name = "core/tech_icons_demo.html"


class WeatherView(TemplateView):
    """Render the weather map page with user geolocation."""

    template_name = "core/weather.html"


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
