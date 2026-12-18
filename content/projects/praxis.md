+++
title = "Praxis"
tagline = "Practice Makes Perfect."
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

## desktop

- Records any game, screen or window, up to 1440p at 240 fps, as plain .mp4
- Lightweight: capture, scaling and clip cuts run on the GPU, so it records smoothly even on low-end PCs
- Low memory use at all times: about 250 MB while recording, where Outplayed uses around 600 MB just sitting idle
- Finds your games across Steam, Epic, Battle.net, EA, Ubisoft and GOG and records them automatically
- Recording library that captures each match's stats
- Social network for sharing clips, stats and messages with friends and squads
- Self-updating Windows installer

## web

- thepraxisapp.com, with the download and the Discord invite
- Download link that always points at the newest installer

## discord bot

Where a Praxis squad lives in Discord.

- In-house matches: lobby cards with join, draft and result buttons, Elo ratings, leaderboard and history
- League stats cards with graphs, death maps and match-by-match breakdowns
- League server status alerts
- Squads linked to a server channel, where clips sent from the app land as cards; reactions there count in the app too (planned)
- Install it to yourself to post your clips or last match in any server or DM (planned)
- Opt-in DM notifications for friend requests, squad invites and comments (planned)
- Stats for every game Praxis records, starting with Deadlock, plus session recaps in the squad channel (planned)

## api

- One FastAPI and PostgreSQL backend that owns all the data; the app and bot are clients generated from the same pinned contract
- Releases only ship when the live API serves that contract, so app and server never drift
- Pulls match history and stats for League (Riot API) and Deadlock (deadlock-api), within their rate limits
- Clip uploads, share links and an activity feed between friends
- Email-code and Discord sign-in
