from __future__ import annotations

from django import template
from django.utils import timezone
from django.utils.formats import date_format

register = template.Library()


@register.filter
def friendly_time(value):
    """Format datetimes in a readable, locale-aware way."""

    if value is None:
        return ""

    if timezone.is_aware(value):
        value = timezone.localtime(value)

    return date_format(value, format="DATETIME_FORMAT")

