# Claude Code notes

Project rules for agents are in AGENTS.md.

## Deployment

- The live site is reachable at https://christianmonegro.com.
- Deploy with `python scripts/remote.py` (deploys the current branch over SSH; `--push` pushes first, `--env` uploads `.env`). Run `python scripts/remote.py --help` for the other presets (clean, restart, stop, status, logs, shell).
