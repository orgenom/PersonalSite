from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.HomePageView.as_view(), name="home"),
    path("resume.pdf", views.resume_pdf, name="resume-pdf"),
    path("tech-icons/", views.TechIconsDemoView.as_view(), name="tech-icons-demo"),
    path("weather/", views.WeatherView.as_view(), name="weather"),
    path("projects/<slug:slug>/", views.ProjectDetailView.as_view(), name="project-detail"),
]
