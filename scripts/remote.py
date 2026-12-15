#!/usr/bin/env python3
"""Deploy and manage PersonalSite on the dev host (flubber) over SSH.

Examples:
  python scripts/remote.py                    deploy the current branch
  python scripts/remote.py --push --env       push, upload .env, then deploy
  python scripts/remote.py clean              rebuild the image without cache
  python scripts/remote.py logs               follow container logs
"""

from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path

# region Configuration
PROJECT = "PersonalSite"
REPO_URL = "https://github.com/orgenom/PersonalSite.git"
SERVICE = "web"
PORT = 9000
ROOT = Path(__file__).resolve().parent.parent
REMOTE_DIR = f"Workspaces/{PROJECT}"

STEPS: dict[str, str] = {
    "sync": "git fetch --prune origin && git checkout {branch} && git pull --ff-only origin {branch}",
    "check-env": "(test -f .env || (echo 'missing .env on remote; rerun with --env' >&2; exit 1))",
    # The container has no git, so the Recent Log is written on the host before the image is built.
    "changelog": "(python3 scripts/changelog.py || echo 'changelog: skipped, the Recent Log keeps its last copy' >&2)",
    "up": "docker compose up -d --build",
    # Applies database migrations (comments) inside the running container.
    "migrate": f"docker compose exec -T {SERVICE} python manage.py migrate --noinput",
    "build-nocache": "docker compose build --no-cache --pull",
    "recreate": "docker compose up -d --force-recreate",
    "prune": "docker image prune -f",
    "down": "docker compose down",
    "restart": f"docker compose restart {SERVICE}",
    "ps": "docker compose ps",
    "git-status": "git status -sb && git log --oneline -3",
    "logs": f"docker compose logs -f --tail=200 {SERVICE}",
    "shell": f"docker compose exec {SERVICE} sh",
    "visits": f"docker compose exec -T {SERVICE} python manage.py visits --days 7",
}

PRESETS: dict[str, tuple[list[str], str]] = {
    "deploy": (
        ["sync", "check-env", "changelog", "up", "migrate", "ps"],
        "pull branch, write the Recent Log, rebuild, start, migrate",
    ),
    "clean": (
        ["sync", "check-env", "changelog", "build-nocache", "recreate", "migrate", "prune", "ps"],
        "pull branch, rebuild without cache, force-recreate, prune old images",
    ),
    "restart": (["restart", "ps"], "restart the container without rebuilding"),
    "stop": (["down"], "stop and remove the container"),
    "status": (["git-status", "ps"], "show remote git state and container"),
    "logs": (["logs"], "follow container logs"),
    "shell": (["shell"], "open a shell in the running container"),
    "visits": (["visits"], "page views by source and page, last 7 days"),
}

INTERACTIVE = {"logs", "shell"}
# endregion


# region Helpers
def local_git(*args: str) -> str:
    """Run a git command in the local repo and return its stripped stdout."""
    cmd = ["git", "-C", str(ROOT), *args]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


def run(cmd: list[str], dry_run: bool) -> None:
    """Echo and run a local command, exiting with its code on failure (skipped when dry_run)."""
    print(f"$ {' '.join(cmd)}", flush=True)
    if dry_run:
        return
    code = subprocess.run(cmd).returncode
    if code != 0:
        sys.exit(code)


def ssh(host: str, script: str, dry_run: bool, tty: bool = False) -> None:
    """Run a shell script on the remote host, allocating a TTY for interactive steps."""
    flags = ["-t"] if tty and sys.stdin.isatty() else []
    run(["ssh", *flags, host, script], dry_run)
# endregion


# region CLI
def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for the remote management CLI."""
    presets = "\n".join(f"  {name:<9} {desc}" for name, (_, desc) in PRESETS.items())
    parser = argparse.ArgumentParser(
        description=f"Manage {PROJECT} on the dev host (~/{REMOTE_DIR}, port {PORT}).",
        epilog=f"presets:\n{presets}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("preset", nargs="?", default="deploy", choices=PRESETS)
    parser.add_argument("--host", default=os.environ.get("PERSONALSITE_HOST", "orgenom@flubber.local"))
    parser.add_argument("-b", "--branch", help="branch to deploy (default: current local branch)")
    parser.add_argument("--push", action="store_true", help="git push the branch before deploying")
    parser.add_argument("--env", action="store_true", help="upload the local .env first")
    parser.add_argument("-f", "--follow", action="store_true", help="follow logs afterwards")
    parser.add_argument("-n", "--dry-run", action="store_true", help="print commands only")
    return parser.parse_args()


def main() -> None:
    """Build the remote command chain for the chosen preset and run it over SSH."""
    args = parse_args()
    steps = list(PRESETS[args.preset][0])
    branch = args.branch or local_git("rev-parse", "--abbrev-ref", "HEAD")

    if "sync" in steps:
        if local_git("status", "--porcelain"):
            print("note: uncommitted local changes are not deployed")
        if args.push:
            run(["git", "-C", str(ROOT), "push", "origin", branch], args.dry_run)

    if "sync" in steps or args.env:
        clone = f"git clone {REPO_URL} ~/{REMOTE_DIR}"
        ssh(
            args.host,
            f"mkdir -p ~/Workspaces && (test -d ~/{REMOTE_DIR}/.git || {clone})",
            args.dry_run,
        )
    if args.env:
        run(["scp", str(ROOT / ".env"), f"{args.host}:{REMOTE_DIR}/.env"], args.dry_run)
        steps.insert(0, "chmod")
    if args.follow and "logs" not in steps:
        steps.append("logs")

    values = {"branch": shlex.quote(branch)}
    commands = ["chmod 600 .env" if s == "chmod" else STEPS[s].format(**values) for s in steps]
    script = " && ".join([f"cd ~/{REMOTE_DIR}", *commands])
    ssh(args.host, script, args.dry_run, tty=bool(INTERACTIVE & set(steps)))
# endregion


if __name__ == "__main__":
    main()
