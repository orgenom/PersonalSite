"""Posts and projects stored as Markdown files with TOML front matter.

A file looks like::

    +++
    title = "First post"
    date = 2026-12-20
    tags = ["django"]
    +++

    Markdown body...

Add a new kind of content by subclassing ``Entry`` and calling ``register(ContentType(...))``.
"""

from .errors import ContentError
from .render import Section, render_markdown
from .store import CONTENT_TYPES, ContentStore, ContentType, clear_cache, get_store, register
from .types import Entry, Link, Part, Post, Project

__all__ = [
    "CONTENT_TYPES",
    "ContentError",
    "ContentStore",
    "ContentType",
    "Entry",
    "Link",
    "Part",
    "Post",
    "Project",
    "Section",
    "clear_cache",
    "get_store",
    "register",
    "render_markdown",
]
