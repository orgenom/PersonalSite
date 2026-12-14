+++
title = "JSON Viewer"
summary = "A dark-mode desktop viewer that pulls JSON out of a URL or file and shows it as a tree."
year = 2026
updated = 2026-03-03
stack = ["Python", "PyQt6", "httpx", "PyInstaller"]
tier = "lab"
featured = false
order = 110
atlas = "json-viewer"
private = true
+++

## problem

Reading a big API response or a JSON blob buried in a web page means squinting at one long line. I wanted to paste a URL or a path and get a tree I could fold and search.

## build

A PyQt6 app in two parts: `core` finds and parses the JSON, `ui` draws the windows. The extractor takes plain JSON, or digs the first JSON object out of an HTML page or a text file. httpx fetches URLs. PyInstaller packs it into one Windows executable.

## features

- Load from any HTTP or HTTPS URL, or a local file
- Pulls embedded JSON out of web pages and text files
- Tree view with expand all and collapse all
- Filter by key or value
- Values coloured by type: string, number, boolean, null, object, array
