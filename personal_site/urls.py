"""URL configuration for personal_site project."""

from django.urls import include, path

urlpatterns = [
    path("", include("core.urls", namespace="core")),
]

