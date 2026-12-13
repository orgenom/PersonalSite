#!/usr/bin/env python3
"""Write the site's Recent Log from git history.

Keeps only commits whose subject starts with one of the given conventional-commit types
(``feat:``, ``fix:``, ``style:`` by default, scopes like ``feat(home):`` included) and writes them,
newest first, to ``core/data/changelog.json``. The deploy script runs this on the host before the
Docker image is built, because the container has no git.

Examples:
  python scripts/changelog.py
  python scripts/changelog.py --types feat,fix --limit 50
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# region Configuration
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "core" / "data" / "changelog.json"
DEFAULT_TYPES = ("feat", "fix", "style")
FIELD = "\x1f"
RECORD = "\x1e"
# endregion


# region Parsing
def subject_pattern(types: "list[str] | tuple[str, ...]") -> "re.Pattern[str]":
    """Regex matching ``type(scope)!: text`` for the allowed types, capturing type, scope and text."""
    alternatives = "|".join(re.escape(t) for t in types)
    return re.compile(rf"^(?P<type>{alternatives})(?:\((?P<scope>[^)]*)\))?!?:\s*(?P<text>.+)$", re.IGNORECASE)


def read_commits(repo: Path, max_count: int) -> "list[tuple[str, str, str]]":
    """Return ``(short hash, ISO committer date, subject)`` for recent non-merge commits."""
    out = subprocess.run(
        ["git", "-C", str(repo), "log", f"--max-count={max_count}", "--no-merges",
         f"--format=%h{FIELD}%cI{FIELD}%s{RECORD}"],
        check=True, capture_output=True, text=True,
    ).stdout
    commits = []
    for record in out.split(RECORD):
        parts = record.strip("\n").split(FIELD)
        if len(parts) == 3:
            commits.append((parts[0], parts[1], parts[2]))
    return commits


def build_entries(commits: "list[tuple[str, str, str]]", types: "list[str]", limit: int) -> "list[dict[str, str]]":
    """Keep commits whose subject matches the allowed types, newest first, at most ``limit``."""
    pattern = subject_pattern(types)
    entries = []
    for short_hash, date, subject in commits:
        match = pattern.match(subject)
        if not match:
            continue
        text = match["text"].strip()
        entries.append({
            "hash": short_hash,
            "date": date,
            "type": match["type"].lower(),
            "scope": match["scope"] or "",
            "subject": text[:1].upper() + text[1:],
        })
        if len(entries) >= limit:
            break
    return entries
# endregion


# region CLI
def main(argv: "list[str] | None" = None) -> int:
    """Generate the changelog file and print how many entries it holds."""
    parser = argparse.ArgumentParser(description="Write the Recent Log JSON from git history.")
    parser.add_argument("--types", default=",".join(DEFAULT_TYPES), help="comma-separated commit types to keep")
    parser.add_argument("--limit", type=int, default=200, help="most entries to keep")
    parser.add_argument("--scan", type=int, default=2000, help="most commits to read")
    parser.add_argument("--repo", type=Path, default=ROOT, help="git repository to read")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="JSON file to write")
    args = parser.parse_args(argv)

    types = [t.strip().lower() for t in args.types.split(",") if t.strip()]
    try:
        commits = read_commits(args.repo, args.scan)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"changelog: could not read git history ({exc})", file=sys.stderr)
        return 1
    entries = build_entries(commits, types, args.limit)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "types": types,
        "entries": entries,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"changelog: wrote {len(entries)} entries to {args.out}")
    return 0
# endregion


if __name__ == "__main__":
    sys.exit(main())
