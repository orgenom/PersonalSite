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


# Projects and posts come from Markdown files in content/ (see core/content/).
# A hand-written template in templates/core/projects/ or templates/core/blogs/ still gets its own URL,
# and is listed first so it wins over a Markdown entry with the same slug.
urlpatterns = [
    path("", views.HomePageView.as_view(), name="home"),
    path("about/", TemplateView.as_view(template_name="core/about.html"), name="about"),
    path("resume/", views.ResumeView.as_view(), name="resume"),
    path("resume.pdf", views.resume_pdf, name="resume-pdf"),
    # Standalone privacy policy for the Opinonion browser extension (its Chrome Web Store listing links here).
    # Not linked from the site; the page comes from Opinonion's docs/store/PRIVACY.md via `npm run privacy`.
    path("opinonion/privacy/", TemplateView.as_view(template_name="core/opinonion_privacy.html"), name="opinonion-privacy"),
    *_page_paths("projects", "project"),
    *_page_paths("blogs", "blog"),
    path("projects/", views.ProjectListView.as_view(), name="project-list"),
    path("projects/<slug:slug>/", views.ProjectDetailView.as_view(), name="project-detail"),
    path("projects/<slug:slug>/shots/", views.ProjectShotsView.as_view(), name="project-shots"),
    path("posts/", views.PostListView.as_view(), name="post-list"),
    path("posts/<slug:slug>/", views.PostDetailView.as_view(), name="post-detail"),
    path("log/", views.RecentLogView.as_view(), name="log"),
]
