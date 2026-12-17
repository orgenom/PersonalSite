"""Template tag that hands the background settings (``core.backdrop``) to ``backdrop.html``."""

from __future__ import annotations

from django import template

from .. import backdrop as backdrop_settings

register = template.Library()


@register.simple_tag
def backdrop() -> backdrop_settings.Backdrop:
    """The validated background settings with their CSS, for ``{% backdrop as bd %}``."""

    return backdrop_settings.load()
