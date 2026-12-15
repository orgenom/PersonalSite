+++
title = "This site"
summary = "ChristianMonegro.com -- Portfolio website for Christian Monegro."
year = 2026
updated = 2026-12-13
stack = ["Python", "Django", "Markdown", "SQLite"]
status = "live"
order = 30
atlas = "personal-site"
links = [
    { label = "source", url = "https://github.com/orgenom/PersonalSite" },
    { label = "recent log", url = "/log/" },
]
parts = [
    { name = "content", about = "posts and projects as Markdown files" },
    { name = "core", about = "Django views, Orbit templates, the Earth" },
    { name = "comments", about = "SQLite, AI check, then my approval" },
    { name = "log", about = "Recent Log from git commits" },
    { name = "scripts", about = "deploy over SSH, banner, atlases" },
]
+++

## problem

Rebuilt my website to get a cleaner visual design, show some of my projects, and share some thoughts.

## contribution

Design and build, start to finish.

## build

Django serving Markdown files with TOML front matter, so a post is a commit. The Recent Log reads the site's own git history. Visitor comments go through a pluggable AI check, then wait for my approval. Static files are hashed, so a deploy never serves a stale stylesheet.

## features

- Posts, projects and a Recent Log of site changes
- Comments with an AI check and admin approval
- One-command deploy over SSH
- Open source: MIT code, content all rights reserved
