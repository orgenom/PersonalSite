+++
title = "How posts work on this site"
summary = "A sample post showing the front matter and Markdown features posts support."
date = 2026-12-13
tags = ["meta"]
draft = true
+++

Posts are Markdown files in `content/posts/`. The block between the `+++` lines is TOML front matter:
`title` and `date` are required, and `summary`, `tags`, `slug` and `draft` are optional.

```python
def hello(name: str) -> str:
    """Code blocks are highlighted with Pygments."""
    return f"Hello, {name}!"
```

| Feature | Supported |
| --- | --- |
| Tables | yes |
| Fenced code | yes |

This file is a draft, so it only shows when drafts are enabled (local development by default).
