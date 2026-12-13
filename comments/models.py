"""The stored comment and its moderation state."""

from __future__ import annotations

from django.db import models
from django.utils import timezone

#region Choices
class Status(models.TextChoices):
    """Where a comment is in moderation. Only approved comments are shown."""

    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class Kind(models.TextChoices):
    """A question expects a reply from the author; a comment does not."""

    COMMENT = "comment", "Comment"
    QUESTION = "question", "Question"
#endregion


#region Comment
class Comment(models.Model):
    """A visitor's comment or question on one post or project.

    The target is stored as the content type name and slug (``"posts"``, ``"my-post"``) rather than a
    foreign key, because posts and projects are Markdown files, not database rows. No email address or IP
    address is stored.
    """

    target_type = models.CharField(max_length=32)
    target_slug = models.SlugField(max_length=200)
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.COMMENT)
    name = models.CharField(max_length=80, blank=True)
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)

    author_reply = models.TextField(blank=True, help_text="Shown under the comment once it is approved.")
    replied_at = models.DateTimeField(null=True, blank=True)

    moderation_verdict = models.CharField(max_length=16, blank=True, help_text="allow, hold or reject")
    moderation_reasons = models.JSONField(default=list, blank=True)
    moderation_scores = models.JSONField(default=dict, blank=True, help_text="Raw scores per moderation backend.")

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["target_type", "target_slug", "status"])]

    def __str__(self) -> str:
        """Short label for the admin: who and the start of the text."""
        who = self.name or "anonymous"
        return f"{who}: {self.body[:60]}"

    def save(self, *args: object, **kwargs: object) -> None:
        """Stamp ``replied_at`` the first time a reply is written, and clear it if the reply is removed."""
        if self.author_reply and self.replied_at is None:
            self.replied_at = timezone.now()
        elif not self.author_reply:
            self.replied_at = None
        super().save(*args, **kwargs)

    @property
    def display_name(self) -> str:
        """The name to show, ``anonymous`` when none was given."""
        return self.name or "anonymous"
#endregion
