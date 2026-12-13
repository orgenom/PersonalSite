"""Errors raised while loading site content."""


class ContentError(ValueError):
    """Raised when a content file is malformed: bad front matter, a missing field, or a duplicate slug."""
