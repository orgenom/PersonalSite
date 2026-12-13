"""Endpoints for listing and submitting comments on a post or project."""

from __future__ import annotations

import logging

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from . import ratelimit
from .forms import CommentForm
from .models import Comment, Status
from .services import approved_comments, find_target, submit_comment

logger = logging.getLogger(__name__)

#region Helpers
DETAIL_URL_NAMES = {"posts": "core:post-detail", "projects": "core:project-detail"}


def _wants_json(request: HttpRequest) -> bool:
    """Whether the dock's script sent the request (it asks for JSON); plain form posts get a redirect."""
    return "application/json" in request.headers.get("Accept", "")


def _comment_json(comment: Comment) -> dict[str, object]:
    """Public fields of an approved comment."""
    return {
        "name": comment.display_name,
        "kind": comment.kind,
        "body": comment.body,
        "created_at": comment.created_at.isoformat(),
        "reply": comment.author_reply,
        "replied_at": comment.replied_at.isoformat() if comment.replied_at else None,
    }


def _back_to_page(target_type: str, slug: str, state: str) -> HttpResponseRedirect:
    """Redirect to the page with the dock open and a status flag, for browsers without JavaScript."""
    url = reverse(DETAIL_URL_NAMES[target_type], args=[slug])
    return HttpResponseRedirect(f"{url}?comment={state}#comments")
#endregion


#region Views
@require_http_methods(["GET", "POST"])
def comments(request: HttpRequest, target_type: str, slug: str) -> HttpResponse:
    """``GET`` lists approved comments as JSON; ``POST`` submits one for moderation.

    Responses to the dock's script: 201 with a message when accepted, 400 with field errors, 429 when the
    visitor has posted too often. Plain form posts are redirected back to the page instead.
    """
    target = find_target(target_type, slug)
    if target is None:
        raise Http404("Comments are not open on this page.")

    if request.method == "GET":
        return JsonResponse({"comments": [_comment_json(c) for c in approved_comments(target_type, slug)]})

    limit, window = settings.COMMENT_RATE_LIMIT
    if not ratelimit.allow(request, "comments", limit, window):
        logger.info("comment on %s/%s: DROPPED [rate limit, %d per %ds]", target_type, slug, limit, window)
        if _wants_json(request):
            return JsonResponse({"message": "Too many messages for now. Try again later."}, status=429)
        return _back_to_page(target_type, slug, "slow")

    form = CommentForm(request.POST)
    if not form.is_valid():
        if _wants_json(request):
            return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
        return _back_to_page(target_type, slug, "invalid")

    if form.is_bot:
        logger.info("comment on %s/%s: DROPPED [honeypot filled]", target_type, slug)
        comment_status = Status.PENDING  # Look like success; store nothing.
    else:
        comment_status = submit_comment(
            target_type, target, form.cleaned_data["body"], form.cleaned_data["name"]
        ).status

    message = "Posted." if comment_status == Status.APPROVED else "Thanks. It shows up once approved."
    if _wants_json(request):
        return JsonResponse({"message": message, "published": comment_status == Status.APPROVED}, status=201)
    return _back_to_page(target_type, slug, "posted" if comment_status == Status.APPROVED else "sent")
#endregion
