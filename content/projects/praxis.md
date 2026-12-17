+++
title = "Praxis"
summary = "App ecosystem that records your games, calculates statistics, and provides a rich network through Discord and a desktop app."
year = 2026
updated = 2026-12-11
stack = ["C#", "Python", "FastAPI", "Astro"]
status = "building"
pinned = true
order = 10
atlas = "praxis"
private = true
links = [
    { label = "thepraxisapp.com", url = "https://thepraxisapp.com" },
]
parts = [
    { name = "app", about = "Windows app, C# on .NET 10, Velopack updates" },
    { name = "bot", about = "Discord bot, Python, discord.py" },
    { name = "api", about = "FastAPI, PostgreSQL, SQLAlchemy, Alembic" },
    { name = "web", about = "Astro, served by nginx" },
]
+++

## problem

Popular match recorders like Medal and Outplayed serve ads too aggressively and didn't give a good enough experience, so I made my own to share with my friends.

## contribution

Everything: desktop app, API, bot, website and release pipeline.

## build

Four parts behind one contract. The API owns all durable state; the app and bot are clients generated from the same pinned contract. A release only ships when the live API answers with that contract's SHA-256, so app and server never drift.

## features

- Records any game, screen or window, up to 1440p at 240 fps, as plain .mp4
- Recording library that captures any game's stats
- Social network for sharing clips, stats and messages
- In-house matches and ratings in Discord
- Self-updating Windows installer
