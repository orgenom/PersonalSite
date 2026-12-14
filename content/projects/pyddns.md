+++
title = "PyDDNS"
summary = "Keeps Cloudflare DNS records pointed at a home connection whose IP keeps changing."
year = 2025
updated = 2025-10-13
stack = ["Python", "Cloudflare API"]
tier = "lab"
featured = false
order = 120
atlas = "pyddns"
repo_url = "https://github.com/orgenom/PyDDNS"
+++

## problem

My home server sits behind a residential IP that changes without warning. When it does, every domain pointing at it breaks until someone notices.

## build

One Python script, run on a schedule. It asks a list of IP services for the public address (falling back to the next if one fails), then checks each configured record through the Cloudflare API and only writes when the address changed. Everything lives in a JSON config: API token, zone, and one entry per record.

## features

- Any number of domains and subdomains, A or AAAA
- Creates a record if it doesn't exist yet
- Per-record proxy and TTL settings, and an on/off switch
- Several IP services with fallback
- Rotating log file, exit code for cron or systemd
