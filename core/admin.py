from __future__ import annotations

from django.contrib import admin

from . import models


@admin.register(models.Project)
class ProjectAdmin(admin.ModelAdmin):
    """Configure the admin listing for projects."""

    list_display = ("title", "slug", "repo_url", "live_url", "updated_at")
    search_fields = ("title", "summary", "tech_stack", "description")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(models.ProjectListItem)
class ProjectListItemAdmin(admin.ModelAdmin):
    """Configure admin for compact project representations."""

    list_display = ("heading", "project", "published_at", "display_order")
    search_fields = ("heading", "blurb", "project__title")
    raw_id_fields = ("project",)
    list_filter = ("published_at",)
    ordering = ("display_order", "heading")


@admin.register(models.Blog)
class BlogAdmin(admin.ModelAdmin):
    """Manage blog content with modal details."""

    list_display = ("title", "slug", "external_url", "updated_at")
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(models.BlogListItem)
class BlogListItemAdmin(admin.ModelAdmin):
    """Configure compact blog list cards."""

    list_display = ("heading", "blog", "published_at", "display_order")
    search_fields = ("heading", "teaser", "blog__title")
    raw_id_fields = ("blog",)
    list_filter = ("published_at",)
    ordering = ("display_order", "-published_at")
