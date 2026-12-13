"""Saving a submitted comment: find its page, moderate it, store it."""

from __future__ import annotations

from django.conf import settings

from core.content import Entry, get_store

from .models import Comment, Kind, Status
from .moderation import Submission, Verdict, get_moderator

#region Targets
COMMENTABLE_TYPES: tuple[str, ...] = ("posts", "projects")


def find_target(target_type: str, slug: str) -> Entry | None:
    """The visible post or project a comment is for, or ``None`` if comments are not allowed there."""
    if target_type not in COMMENTABLE_TYPES:
        return None
    return get_store().get(target_type, slug)


def approved_comments(target_type: str, slug: str) -> list[Comment]:
    """Approved comments on one page, oldest first."""
    return list(Comment.objects.filter(target_type=target_type, target_slug=slug, status=Status.APPROVED))
#endregion


#region Submitting
def submit_comment(target_type: str, target: Entry, body: str, name: str = "") -> Comment:
    """Moderate and save a comment.

    Rejected comments are saved too (hidden), so false positives can be found in the admin. A comment the
    moderators allow is published straight away only when ``COMMENT_MODERATION["AUTO_APPROVE"]`` is on.

    Args:
        target_type: ``"posts"`` or ``"projects"``.
        target: The post or project.
        body: Cleaned comment text.
        name: Cleaned name, possibly empty.

    Returns:
        The saved comment.
    """
    outcome = get_moderator().review(Submission(
        body=body,
        name=name,
        target_type=target_type,
        target_slug=target.slug,
        target_title=target.title,
        target_summary=target.summary,
    ))
    if outcome.verdict is Verdict.REJECT:
        status = Status.REJECTED
    elif outcome.verdict is Verdict.ALLOW and settings.COMMENT_MODERATION.get("AUTO_APPROVE", False):
        status = Status.APPROVED
    else:
        status = Status.PENDING
    return Comment.objects.create(
        target_type=target_type,
        target_slug=target.slug,
        kind=Kind.QUESTION if "question" in outcome.labels else Kind.COMMENT,
        name=name,
        body=body,
        status=status,
        moderation_verdict=outcome.verdict.value,
        moderation_reasons=list(outcome.reasons),
        moderation_scores=outcome.scores,
    )
#endregion
