+++
title = "PersonalSite"
summary = "This site: a Django app for projects and posts written in Markdown, with moderated comments."
year = 2026
stack = ["Python", "Django", "Gemini", "Docker"]
order = 40
atlas = "personal-site"
status = "live"
draft = true
+++

<!-- Draft: replace the bracketed text, then remove `draft = true` above. -->

## problem

[WHAT WAS HARD OR MISSING, IN ONE OR TWO SENTENCES]

## role

[WHAT YOU OWNED]

## build

Posts and projects are Markdown files with TOML front matter, loaded into typed entries. Comments go through a moderation pipeline (duplicates, local heuristics, then the Gemini Decisions API) that holds a comment rather than publishing it when a check fails. [KEY TECHNICAL DECISIONS AND WHY]

## result

[OUTCOME, WITH A NUMBER IF YOU HAVE ONE]
