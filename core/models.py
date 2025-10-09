from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from django.db import models


#region Helpers
def _normalize_sections(section_map: Any) -> list[tuple[str, str]]:
    """Normalize raw JSON data into ordered (title, body) pairs."""

    items: Iterable[tuple[Any, Any]]
    if isinstance(section_map, Mapping):
        items = section_map.items()
    elif isinstance(section_map, str):
        items = (("Overview", section_map),)
    elif isinstance(section_map, Iterable):
        items = tuple(section_map)
    else:
        return []

    normalized: list[tuple[str, str]] = []
    for entry in items:
        if isinstance(entry, Mapping):
            raw_title = entry.get("title", "")
            raw_body = entry.get("body", "")
        elif isinstance(entry, (list, tuple)) and len(entry) == 2:
            raw_title, raw_body = entry
        else:
            raw_title, raw_body = "", entry
        title = str(raw_title).strip()
        body = "" if raw_body is None else str(raw_body).strip()
        if not title and not body:
            continue
        normalized.append((title, body))
    return normalized
#endregion Helpers


#region Project models
class Project(models.Model):
    """Store detailed information for a portfolio project modal."""

    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    summary = models.CharField(max_length=240)
    description = models.JSONField(
        default=dict,
        blank=True,
        help_text="Section dictionary rendered as modal paragraphs.",
    )
    repo_url = models.URLField(blank=True)
    live_url = models.URLField(blank=True)
    tech_stack = models.CharField(
        max_length=240,
        blank=True,
        help_text="Comma-separated technologies displayed in the modal.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("title",)

    def __str__(self) -> str:
        return self.title

    def tech_stack_items(self) -> list[str]:
        """Return the tech stack as a list ready for template iteration."""

        return [chunk.strip() for chunk in self.tech_stack.split(",") if chunk.strip()]

    def description_sections(self) -> list[tuple[str, str]]:
        """Return description sections as ordered (title, body) pairs."""

        return _normalize_sections(self.description)

    @property
    def modal_template_candidates(self) -> list[str]:
        """Return preferred template names for rendering the project modal."""

        return [
            f"core/projects/{self.slug}.html",
            "core/projects/default_modal.html",
        ]


class ProjectListItem(models.Model):
    """Provide compact display information for project list components."""

    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name="list_item",
    )
    heading = models.CharField(max_length=120)
    blurb = models.CharField(max_length=200)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "heading")

    def __str__(self) -> str:
        return self.heading
#endregion Project models


#region Blog models
class Blog(models.Model):
    """Represent a blog article with rich modal-friendly content."""

    title = models.CharField(max_length=140)
    slug = models.SlugField(unique=True)
    summary = models.CharField(max_length=240)
    description = models.JSONField(
        default=dict,
        blank=True,
        help_text="Section dictionary rendered as modal paragraphs.",
    )
    published_at = models.DateField()
    external_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-published_at", "title")

    def __str__(self) -> str:
        return self.title

    def description_sections(self) -> list[tuple[str, str]]:
        """Return description sections as ordered (title, body) pairs."""

        return _normalize_sections(self.description)

    @property
    def modal_template_candidates(self) -> list[str]:
        """Return preferred template names for rendering the blog modal."""

        return [
            f"core/blogs/{self.slug}.html",
            "core/blogs/default_modal.html",
        ]


class BlogListItem(models.Model):
    """Provide list-focused metadata for blog cards on the landing page."""

    blog = models.OneToOneField(
        Blog,
        on_delete=models.CASCADE,
        related_name="list_item",
    )
    heading = models.CharField(max_length=140)
    teaser = models.CharField(max_length=200)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "-blog__published_at", "heading")

    def __str__(self) -> str:
        return self.heading
#endregion Blog models
