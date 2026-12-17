"""One row per day, page and source: a running count, with nothing about the visitor."""

from __future__ import annotations

from django.db import models


class DailyVisit(models.Model):
    """How many page views ``path`` got on ``day`` from ``source`` (e.g. ``x``, ``direct``, ``internal``).

    No IP address, user agent or cookie is stored, so a row can't be traced back to a person.
    """

    day = models.DateField()
    path = models.CharField(max_length=255)
    source = models.CharField(max_length=64)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["day", "path", "source"], name="visits_unique_day_path_source")]
        indexes = [models.Index(fields=["day", "source"])]
        ordering = ["-day", "-count"]

    def __str__(self) -> str:
        return f"{self.day} {self.path} from {self.source}: {self.count}"
