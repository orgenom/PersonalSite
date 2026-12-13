"""A small fixed-window rate limit on Django's cache, keyed on the visitor's address."""

from __future__ import annotations

import hashlib

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest


def client_key(request: HttpRequest) -> str:
    """A hashed key for the visitor: Cloudflare's ``CF-Connecting-IP`` header, else the socket address.

    The address is hashed with the secret key and only kept in the cache for the rate-limit window.
    """
    address = request.headers.get("CF-Connecting-IP") or request.META.get("REMOTE_ADDR", "")
    return hashlib.sha256(f"{settings.SECRET_KEY}:{address}".encode()).hexdigest()[:32]


def allow(request: HttpRequest, scope: str, limit: int, window_seconds: int) -> bool:
    """Count one hit for this visitor in ``scope``; ``False`` once more than ``limit`` hits fall in the window.

    Note: with the default in-memory cache each gunicorn worker counts separately, so the effective limit
    is ``limit`` per worker. Point ``CACHES`` at a shared backend for an exact limit.
    """
    key = f"ratelimit:{scope}:{client_key(request)}"
    if cache.add(key, 1, timeout=window_seconds):
        return True
    try:
        count = cache.incr(key)
    except ValueError:  # Expired between add and incr.
        cache.add(key, 1, timeout=window_seconds)
        return True
    return count <= limit
