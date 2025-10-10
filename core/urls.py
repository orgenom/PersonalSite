from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.HomePageView.as_view(), name="home"),
    path("resume.pdf", views.resume_pdf, name="resume-pdf"),
    path("projects/<slug:slug>/", views.ProjectDetailView.as_view(), name="project-detail"),
]
