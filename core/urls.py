from pathlib import Path

from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = "core"

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates" / "core"


def _page_paths(subdir: str, name_prefix: str) -> list:
    """Auto-generate a path for every hand-written template in templates/core/<subdir>/."""
    folder = TEMPLATES_DIR / subdir
    if not folder.exists():
        return []
    return [
        path(
            f"{subdir}/{template_file.stem}/",
            TemplateView.as_view(template_name=f"core/{subdir}/{template_file.name}"),
            name=f"{name_prefix}-{template_file.stem}",
        )
        for template_file in sorted(folder.glob("*.html"))
    ]


# To add a new project/blog page: drop a hand-written template into
# templates/core/projects/ or templates/core/blogs/ - its URL is auto-detected below.
urlpatterns = [
    path("", views.HomePageView.as_view(), name="home"),
    path("about/", TemplateView.as_view(template_name="core/about.html"), name="about"),
    path("resume.pdf", views.resume_pdf, name="resume-pdf"),
    *_page_paths("projects", "project"),
    *_page_paths("blogs", "blog"),
]
