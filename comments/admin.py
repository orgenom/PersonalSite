"""Moderation queue: approve, reject and reply to comments in the Django admin."""

from __future__ import annotations

from django.contrib import admin
from django.db.models import Case, IntegerField, QuerySet, Value, When
from django.http import HttpRequest
from django.utils.html import format_html

from .models import Comment, Status
from .services import recheck


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Pending comments first; the moderation backends' verdict and reasons are shown alongside."""

    list_display = ("short_body", "display_name", "kind", "target", "status", "moderation_verdict", "created_at")
    list_filter = ("status", "kind", "moderation_verdict", "target_type")
    search_fields = ("body", "name", "target_slug", "author_reply")
    date_hierarchy = "created_at"
    actions = ("approve", "reject", "check_again")
    readonly_fields = ("target_type", "target_slug", "created_at", "replied_at", "moderation_verdict",
                       "moderation_reasons", "moderation_scores")
    fieldsets = (
        (None, {"fields": ("target_type", "target_slug", "kind", "name", "body", "status", "created_at")}),
        ("Your reply", {"fields": ("author_reply", "replied_at")}),
        ("Moderation", {"fields": ("moderation_verdict", "moderation_reasons", "moderation_scores")}),
    )

    def get_ordering(self, request: HttpRequest) -> list[object]:
        """Pending first, then newest. Column headers still re-sort the list when clicked."""
        pending_first = Case(When(status=Status.PENDING, then=Value(0)), default=Value(1), output_field=IntegerField())
        return [pending_first.asc(), "-created_at"]

    @admin.display(description="Comment")
    def short_body(self, comment: Comment) -> str:
        """First 80 characters of the comment."""
        return comment.body[:80] + ("…" if len(comment.body) > 80 else "")

    @admin.display(description="Page")
    def target(self, comment: Comment) -> str:
        """``posts/slug`` linking to the live page."""
        return format_html('<a href="/{}/{}/" target="_blank">{}/{}</a>', comment.target_type,
                           comment.target_slug, comment.target_type, comment.target_slug)

    @admin.action(description="Approve selected comments")
    def approve(self, request: HttpRequest, queryset: QuerySet[Comment]) -> None:
        """Publish the selected comments."""
        self.message_user(request, f"Approved {queryset.update(status=Status.APPROVED)} comment(s).")

    @admin.action(description="Reject selected comments")
    def reject(self, request: HttpRequest, queryset: QuerySet[Comment]) -> None:
        """Hide the selected comments."""
        self.message_user(request, f"Rejected {queryset.update(status=Status.REJECTED)} comment(s).")

    @admin.action(description="Check selected pending comments again")
    def check_again(self, request: HttpRequest, queryset: QuerySet[Comment]) -> None:
        """Run pending comments through moderation again, e.g. after the AI check was down."""
        results = [recheck(comment).status for comment in queryset.filter(status=Status.PENDING)]
        published = sum(1 for status in results if status == Status.APPROVED)
        self.message_user(request, f"Checked {len(results)} comment(s): {published} published, "
                                   f"{results.count(Status.REJECTED)} rejected, {results.count(Status.PENDING)} still held.")
