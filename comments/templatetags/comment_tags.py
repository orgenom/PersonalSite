"""Template tags that put the comment dock and comment counts on core pages."""

from __future__ import annotations

from typing import Any

from django import template
from django.conf import settings
from django.urls import reverse

from core.content import Entry

from ..models import Comment, Kind, Status
from ..services import approved_comments

register = template.Library()


@register.inclusion_tag("comments/dock.html", takes_context=True)
def comment_dock(context: template.Context, target_type: str, entry: Entry) -> dict[str, Any]:
    """Render the floating comment dock for a post or project.

    Usage: ``{% load comment_tags %}{% comment_dock "posts" entry %}``

    Args:
        context: The page's template context (for the request and CSRF token).
        target_type: ``"posts"`` or ``"projects"``.
        entry: The post or project being commented on.
    """
    request = context.get("request")
    comments = approved_comments(target_type, entry.slug)
    questions = sum(1 for comment in comments if comment.kind == Kind.QUESTION)
    state = request.GET.get("comment", "") if request else ""
    return {
        "request": request,
        "csrf_token": context.get("csrf_token"),
        "comments": comments,
        "comment_total": len(comments) - questions,
        "question_total": questions,
        "slug": entry.slug,
        "action": reverse("comments:thread", args=[target_type, entry.slug]),
        "state": state,
        "open": bool(state),
        "auto_approve": settings.COMMENT_MODERATION.get("AUTO_APPROVE", False),
    }


@register.simple_tag
def comment_count(target_type: str, slug: str) -> int:
    """Number of approved comments and questions on one page."""
    return Comment.objects.filter(target_type=target_type, target_slug=slug, status=Status.APPROVED).count()
