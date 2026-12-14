"""The ``picture`` template tag: an image with its smaller copies, so each browser downloads the one it needs."""

from __future__ import annotations

from typing import Any

from django import template

from core.images import find_picture

register = template.Library()


#region Tags
@register.inclusion_tag("core/components/picture.html")
def picture(static_path: str, alt: str = "", sizes: str = "100vw", **attributes: Any) -> dict[str, Any]:
    """Render ``static_path`` as a ``<picture>`` listing its copies (core/images.py), or a plain ``<img>`` without.

    Usage::

        {% load pictures %}
        {% picture "atlases/praxis.jpg" alt="..." sizes="(max-width: 980px) 100vw, 900px" class="atlas__poster" fetchpriority="high" %}

    Args:
        static_path: The image's static path, as given to ``{% static %}``.
        alt: Its text alternative (``""`` for a decorative image).
        sizes: How wide it is drawn, as the ``sizes`` attribute; the browser picks a copy from it.
        **attributes: Other ``<img>`` attributes: ``class``, ``loading``, ``fetchpriority``, ``width``, ``height``
            and so on. One whose value is empty or ``None`` is left out.
    """
    return {
        "picture": find_picture(static_path),
        "alt": alt,
        "sizes": sizes,
        "attributes": [(name, value) for name, value in attributes.items() if value not in ("", None)],
    }
#endregion
