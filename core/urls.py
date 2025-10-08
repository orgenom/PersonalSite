from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.HomePageView.as_view(), name="home"),
    path("api/current-time/", views.current_time_api, name="current-time"),
    path("resume.pdf", views.resume_pdf, name="resume-pdf"),
]
