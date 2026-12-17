"""Print page view totals by source and by page for the last few days."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.db.models import Sum
from django.utils import timezone

from visits.models import DailyVisit


class Command(BaseCommand):
    """``python manage.py visits [--days 7] [--source x] [--top 10]``"""

    help = "Show page views by source and by page for the last N days (today included)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--days", type=int, default=7, help="How many days back, today included (default 7).")
        parser.add_argument("--source", help="Only count views from this source, e.g. x.")
        parser.add_argument("--top", type=int, default=10, help="How many pages to list (default 10).")

    def handle(self, *args: Any, **options: Any) -> None:
        """Print the total, then a table per grouping."""
        last = timezone.localdate()
        first = last - timedelta(days=max(options["days"], 1) - 1)
        rows = DailyVisit.objects.filter(day__range=(first, last))
        if options["source"]:
            rows = rows.filter(source=options["source"])

        total = rows.aggregate(total=Sum("count"))["total"] or 0
        scope = f" from {options['source']}" if options["source"] else ""
        self.stdout.write(f"Page views{scope}, {first} to {last}: {total}")
        self._table("By source", rows.values("source").annotate(views=Sum("count")).order_by("-views"), "source")
        pages = rows.values("path").annotate(views=Sum("count")).order_by("-views")[: options["top"]]
        self._table("By page", pages, "path")

    def _table(self, title: str, groups: Any, key: str) -> None:
        """One heading and a left-aligned name / right-aligned count line per group."""
        groups = list(groups)
        if not groups:
            return
        width = max(len(group[key]) for group in groups)
        self.stdout.write(f"\n{title}")
        for group in groups:
            self.stdout.write(f"  {group[key]:<{width}}  {group['views']:>6}")
