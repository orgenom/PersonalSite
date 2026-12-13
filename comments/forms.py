"""The visitor-facing comment form."""

from __future__ import annotations

from django import forms

from .models import Comment


class CommentForm(forms.Form):
    """Message, optional name, and a honeypot field that people never see.

    Bots that fill every field fill ``website`` too; such submissions are accepted silently and dropped.
    """

    body = forms.CharField(max_length=Comment._meta.get_field("body").max_length, strip=True)
    name = forms.CharField(max_length=80, required=False, strip=True)
    website = forms.CharField(required=False)

    def clean_body(self) -> str:
        """Reject messages that are only whitespace or too short to mean anything."""
        body = self.cleaned_data["body"]
        if len(body) < 2:
            raise forms.ValidationError("Write a little more.")
        return body

    @property
    def is_bot(self) -> bool:
        """Whether the honeypot was filled in. Only meaningful after ``is_valid()``."""
        return bool(self.cleaned_data.get("website"))
