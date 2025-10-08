from __future__ import annotations

from django.db import models


class Project(models.Model):
    """Store detailed information for a portfolio project modal."""

    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    summary = models.CharField(max_length=240)
    description = models.TextField()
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


class Blog(models.Model):
    """Represent a blog article with rich modal-friendly content."""

    title = models.CharField(max_length=140)
    slug = models.SlugField(unique=True)
    summary = models.CharField(max_length=240)
    content = models.TextField()
    published_at = models.DateField()
    external_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-published_at", "title")

    def __str__(self) -> str:
        return self.title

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
