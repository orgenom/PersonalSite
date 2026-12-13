"""Saving a submitted comment: find its page, moderate it, store it."""

from __future__ import annotations

from django.conf import settings

from core.content import Entry, get_store

from .models import Comment, Kind, Status
from .moderation import ModerationOutcome, Moderator, Submission, Verdict, get_moderator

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
def status_for(verdict: Verdict) -> str:
    """The stored status for a moderation verdict.

    Rejected comments are saved hidden; allowed ones are published at once only when
    ``COMMENT_MODERATION["AUTO_APPROVE"]`` is on; everything else waits for the admin.
    """
    if verdict is Verdict.REJECT:
        return Status.REJECTED
    if verdict is Verdict.ALLOW and settings.COMMENT_MODERATION.get("AUTO_APPROVE", False):
        return Status.APPROVED
    return Status.PENDING


def moderate(target_type: str, target: Entry, body: str, name: str = "") -> ModerationOutcome:
    """Run one comment through the configured moderation pipeline."""
    return get_moderator().review(Submission(
        body=body,
        name=name,
        target_type=target_type,
        target_slug=target.slug,
        target_title=target.title,
        target_summary=target.summary,
    ))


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
    outcome = moderate(target_type, target, body, name)
    return Comment.objects.create(
        target_type=target_type,
        target_slug=target.slug,
        kind=Kind.QUESTION if "question" in outcome.labels else Kind.COMMENT,
        name=name,
        body=body,
        status=status_for(outcome.verdict),
        moderation_verdict=outcome.verdict.value,
        moderation_reasons=list(outcome.reasons),
        moderation_scores=outcome.scores,
    )
#endregion


#region Re-checking
# Reasons the pipeline gives when a backend could not decide (see ``Moderator``), as opposed to doubts
# about the comment itself.
FAILURE_MARKERS: tuple[str, ...] = ("could not check", "crashed", "not configured")


def was_unchecked(comment: Comment) -> bool:
    """Whether a pending comment was held because a backend failed rather than because of its content."""
    return comment.status == Status.PENDING and any(
        marker in reason for reason in comment.moderation_reasons for marker in FAILURE_MARKERS
    )


def recheck(comment: Comment, *, duplicates: bool = False) -> Comment:
    """Moderate a stored comment again and update its status, e.g. after a provider outage.

    The duplicate check is skipped by default, since the comment would match itself.

    Args:
        comment: The comment to check again.
        duplicates: Keep the duplicate check in the pipeline.

    Returns:
        The updated comment, or the same one unchanged if its page no longer exists.
    """
    target = find_target(comment.target_type, comment.target_slug)
    if target is None:
        return comment
    moderator = get_moderator()
    if not duplicates:
        moderator = Moderator([b for b in moderator.backends if b.name != "duplicates"], moderator.stop_on_reject)
    outcome = moderator.review(Submission(
        body=comment.body,
        name=comment.name,
        target_type=comment.target_type,
        target_slug=target.slug,
        target_title=target.title,
        target_summary=target.summary,
    ))
    comment.status = status_for(outcome.verdict)
    comment.kind = Kind.QUESTION if "question" in outcome.labels else Kind.COMMENT
    comment.moderation_verdict = outcome.verdict.value
    comment.moderation_reasons = list(outcome.reasons)
    comment.moderation_scores = outcome.scores
    comment.save()
    return comment
#endregion
