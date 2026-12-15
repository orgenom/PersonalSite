"""Read-only list of daily visit counts in the Django admin."""

from __future__ import annotations

from django.contrib import admin
from django.http import HttpRequest

from .models import DailyVisit


@admin.register(DailyVisit)
class DailyVisitAdmin(admin.ModelAdmin):
    """Counts by day, page and source; filter by source to see one channel such as ``x``."""

    list_display = ("day", "path", "source", "count")
    list_filter = ("source",)
    search_fields = ("path",)
    date_hierarchy = "day"

    def has_add_permission(self, request: HttpRequest) -> bool:
        """Counts only come from the middleware."""
        return False

    def has_change_permission(self, request: HttpRequest, obj: DailyVisit | None = None) -> bool:
        """Counts are not edited by hand."""
        return False
