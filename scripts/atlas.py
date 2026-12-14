#!/usr/bin/env python3
"""Publish Code Atlas maps into ``static/atlases/`` for the project pages.

Examples:
  python scripts/atlas.py list                       what is published, and how far each map is behind its code
  python scripts/atlas.py refresh code-atlas         publish one atlas again with the current viewer
  python scripts/atlas.py refresh --all --yes        every atlas, no questions (what CI runs)
  python scripts/atlas.py remap personal-site        map the code again with Claude Code, then refresh

``atlases.toml`` (beside this folder) lists the atlases. Each one is published as:

  static/atlases/_viewer/            one copy of the viewer, shared by every atlas
  static/atlases/<slug>/site.json    what ``codeatlas publish`` wrote, pointing at the files below
  static/atlases/<slug>/atlas/       the atlas, its git history overlay and saved layout
  static/atlases/<slug>.jpg          the still shown on the project page until the map is opened
  static/atlases/_sized/<slug>.*     smaller copies of it for phones (scripts/images.py)

The data files carry a content hash in their names, so a cached old copy is never read against a
new site.json. ``site.json`` itself is hashed by Django's static storage (core/storage.py).

Re-mapping is a full run of the exploration skill and is never done by ``refresh``. ``remap`` runs it
with Claude Code on this machine (``claude -p``), signed in with your Claude subscription: the
ANTHROPIC_API_KEY variable is left out of its environment unless ``--api-key`` is passed.

Needs the ``codeatlas`` command (``--codeatlas`` or the CODEATLAS variable to use another, such as
``uv run --project D:/Workspaces/CodeAtlas codeatlas``). The still image needs Playwright for Python
with Chromium (ATLAS_CHROMIUM names another Chromium binary); without it the old still is kept.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import hashlib
import http.server
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import tomllib
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

# region Configuration
ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "atlases.toml"
STATIC = ROOT / "static" / "atlases"
VIEWER = STATIC / "_viewer"
#: What ``codeatlas publish`` writes that is the atlas's own; everything else in its output is the viewer.
DATA_NAMES = {"site.json", "vocab.json", "atlas"}
#: Written by ``codeatlas publish`` but not needed on this site.
SKIP_NAMES = {".nojekyll", "gallery.html"}
#: About the shape of the project page's frame (twice its size), so the still is not cropped much.
POSTER_SIZE = (1100, 1000)
#: Hex digits of the content hash put in published data file names.
TAG_LENGTH = 10
#: Tools ``remap`` lets Claude Code use without asking. It only needs to read the code and run codeatlas.
REMAP_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Task", "Bash(codeatlas:*)", "Bash(uv run:*)", "Bash(git log:*)", "Bash(git show:*)"]
# endregion


# region Manifest
@dataclass(frozen=True, slots=True)
class Entry:
    """One atlas listed in ``atlases.toml``.

    Attributes:
        slug: Folder name under ``static/atlases/``; a project names it with ``atlas = "<slug>"``.
        title: Title written into site.json.
        repo: The mapped repository's folder: ``"."`` for this one, otherwise a folder name under the
            workspaces folder (``--workspaces``).
        atlas: The atlas file, relative to ``repo``.
        source: The source id the atlas gives that repository (for ``--root``).
        also: The other repositories an atlas of several maps, by source id: each a folder name under
            the workspaces folder. The atlas file stays in ``repo``.
    """

    slug: str
    title: str
    repo: str
    atlas: str
    source: str
    also: dict[str, str] = field(default_factory=dict)

    def repo_dir(self, workspaces: Path) -> Path:
        """Where the mapped repository is on this machine (it may not exist, e.g. in CI)."""
        return ROOT if self.repo == "." else workspaces / self.repo

    def roots(self, workspaces: Path) -> dict[str, Path]:
        """Every mapped repository by source id, the one holding the atlas first."""
        return {self.source: self.repo_dir(workspaces), **{source: workspaces / folder for source, folder in self.also.items()}}

    def atlas_path(self, workspaces: Path) -> Path:
        """The atlas file the map is published from."""
        return self.repo_dir(workspaces) / self.atlas


def read_manifest(path: Path = MANIFEST) -> dict[str, Entry]:
    """Read ``atlases.toml`` into entries by slug.

    Raises:
        SystemExit: When an entry is missing a field or its slug is not a plain folder name.
    """
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    entries: dict[str, Entry] = {}
    for slug, fields in data.get("atlas", {}).items():
        if not slug or "/" in slug or "\\" in slug or slug.startswith((".", "_")):
            raise SystemExit(f"{path.name}: '{slug}' is not a plain folder name")
        missing = [key for key in ("title", "repo", "atlas", "source") if not isinstance(fields.get(key), str)]
        if missing:
            raise SystemExit(f"{path.name}: [atlas.{slug}] needs {', '.join(missing)}")
        also = fields.get("also", {})
        if not isinstance(also, dict) or not all(isinstance(folder, str) for folder in also.values()):
            raise SystemExit(f"{path.name}: [atlas.{slug}] also must map source ids to folder names")
        entries[slug] = Entry(slug, fields["title"], fields["repo"], fields["atlas"], fields["source"], also)
    return entries
# endregion


# region Helpers
def run(command: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> str:
    """Run a command, echo it, and return its output; exit with its output when it fails."""
    print("  $", shlex.join(command), flush=True)
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise SystemExit(f"failed ({result.returncode}):\n{result.stdout}{result.stderr}")
    return result.stdout


def git(repo: Path, *args: str) -> str | None:
    """Output of a git command in ``repo``, or ``None`` when it is not a repository or the command fails."""
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def stem(name: str) -> str:
    """``codeatlas.atlas.json`` -> ``codeatlas``: the part overlays and layouts are named after."""
    for suffix in (".atlas.json", ".json"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def unhashed(name: str) -> str:
    """``codeatlas-1a2b3c4d5e`` -> ``codeatlas``: a name without the content tag ``publish`` adds."""
    base, _, tag = name.rpartition("-")
    return base if base and len(tag) == TAG_LENGTH and all(c in "0123456789abcdef" for c in tag) else name


def published_site(slug: str) -> dict | None:
    """The published site.json for ``slug``, or ``None``."""
    path = STATIC / slug / "site.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def confirm(question: str, assume_yes: bool) -> bool:
    """Ask a yes/no question on the terminal; ``assume_yes`` answers yes without asking."""
    if assume_yes:
        return True
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
# endregion


# region Gathering
def gather(entry: Entry, workspaces: Path, work: Path, history: bool, codeatlas: list[str]) -> Path:
    """Copy the atlas and its sidecars into ``work``, refreshing git history when the code is here.

    The atlas comes from the mapped repository when it is on this machine, otherwise from the copy
    already published (so CI can refresh the viewer without the source).

    Returns:
        The atlas file inside ``work``.
    """
    source = entry.atlas_path(workspaces)
    if source.is_file():
        files = {source.name: source}
        for kind in ("overlay", "layout"):
            sidecar = source.with_name(f"{stem(source.name)}.{kind}.json")
            if sidecar.is_file():
                files[sidecar.name] = sidecar
        print(f"  atlas from {source}")
    else:
        site = published_site(entry.slug)
        if not site:
            raise SystemExit(f"{entry.slug}: no atlas at {source} and nothing published yet")
        folder = STATIC / entry.slug
        # Published names carry a hash ("codeatlas-1a2b3c.atlas.json"); take the plain names back.
        published = folder / site["atlas"]
        plain = unhashed(stem(published.name))
        files = {f"{plain}.atlas.json": published}
        for kind in ("overlay", "layout"):
            if site.get(kind):
                files[f"{plain}.{kind}.json"] = folder / site[kind]
        print(f"  atlas from the published copy (no {source})")
    for name, path in files.items():
        shutil.copy2(path, work / name)
    atlas = work / next(iter(files))

    roots = [f"{source}={repo}" for source, repo in entry.roots(workspaces).items() if git(repo, "rev-parse", "--git-dir") is not None]
    if history and roots:
        run([*codeatlas, "history", str(atlas), *(arg for root in roots for arg in ("--root", root)), "--counts-only"])
    return atlas


def summary(atlas: Path) -> str:
    """What is about to go public: counts of parts, flows and notes, the top-level folders and sources."""
    doc = json.loads(atlas.read_text(encoding="utf-8"))
    entities = doc.get("entities", [])
    notes = Counter(note.get("aspect", "?") for entity in entities for note in entity.get("notes", []))
    cited = [ref for entity in entities for ref in entity.get("source", []) if isinstance(ref, dict)]
    paths = sorted({str(ref.get("path", "")).split("/")[0] for ref in cited if ref.get("path")})
    quotes = sum(1 for ref in cited if ref.get("x-quote"))
    sources = ", ".join(f"{s['id']} @ {str(s.get('revision') or '?')[:7]}" for s in doc.get("sources", []))
    lines = [
        f"  {len(entities)} parts, {len(doc.get('relationships', []))} links, {len(doc.get('flows', []))} flows",
        f"  notes: {', '.join(f'{count} {aspect}' for aspect, count in notes.most_common()) or 'none'}",
        f"  sources: {sources or 'none'}; mapped {(doc.get('meta') or {}).get('generated_at') or '?'}",
    ]
    if paths:
        lines.append(f"  top-level paths: {', '.join(paths[:20])}{' ...' if len(paths) > 20 else ''}")
    if quotes:
        lines.append(f"  {quotes} citations quote a line of the code itself")
    return "\n".join(lines)
# endregion


# region Publishing
def publish(entry: Entry, atlas: Path, work: Path, codeatlas: list[str]) -> None:
    """Publish ``atlas`` and put the viewer in ``_viewer/`` and the data, renamed by content hash, in ``<slug>/``."""
    site_dir = work / "site"
    run([*codeatlas, "publish", str(atlas), "--out", str(site_dir), "--title", entry.title])
    site = json.loads((site_dir / "site.json").read_text(encoding="utf-8"))

    # The viewer: everything that is not the atlas's own. One copy serves every atlas.
    viewer_tmp = work / "viewer"
    viewer_tmp.mkdir()
    for item in site_dir.iterdir():
        if item.name in DATA_NAMES or item.name in SKIP_NAMES:
            continue
        (shutil.copytree if item.is_dir() else shutil.copy2)(item, viewer_tmp / item.name)
    replace_dir(viewer_tmp, VIEWER)

    # The data: one hash over every file, put in each name.
    keys = [key for key in ("atlas", "overlay", "layout", "vocab") if site.get(key)]
    digest = hashlib.sha256()
    for key in keys:
        digest.update((site_dir / site[key]).read_bytes())
    tag = digest.hexdigest()[:TAG_LENGTH]
    data_tmp = work / "data"
    (data_tmp / "atlas").mkdir(parents=True)
    base = stem(Path(site["atlas"]).name)
    for key in keys:
        old = Path(site[key])
        new = old.with_name(f"vocab-{tag}.json" if key == "vocab" else old.name.replace(base, f"{base}-{tag}", 1))
        shutil.copy2(site_dir / old, data_tmp / new)
        site[key] = new.as_posix()
    (data_tmp / "site.json").write_text(json.dumps(site, indent=2) + "\n", encoding="utf-8")
    replace_dir(data_tmp, STATIC / entry.slug)
    print(f"  wrote static/atlases/{entry.slug}/ ({tag}) and static/atlases/_viewer/")


def replace_dir(new: Path, target: Path) -> None:
    """Swap ``target`` for the folder ``new``."""
    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(new, target)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """A static file handler that does not log every request."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - the base class's name
        """Say nothing."""


@contextlib.contextmanager
def serve(folder: Path) -> Iterator[str]:
    """Serve ``folder`` on a free localhost port for the length of the block; yields its base URL."""
    handler = functools.partial(QuietHandler, directory=str(folder))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()


def poster(entry: Entry) -> None:
    """Photograph the published map in embed mode as ``static/atlases/<slug>.jpg``; keep the old one if that fails."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  poster: skipped (pip install playwright && playwright install chromium); the old still stays")
        return
    target = STATIC / f"{entry.slug}.jpg"
    width, height = POSTER_SIZE
    with serve(STATIC) as base, sync_playwright() as playwright:
        # The map is WebGL; SwiftShader draws it where there is no graphics card (CI).
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("ATLAS_CHROMIUM") or None,
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
        )
        try:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(f"{base}/_viewer/index.html?embed=1&full=0&site=../{entry.slug}/site.json")
            page.wait_for_selector("#loading", state="hidden", timeout=120_000)
            page.wait_for_timeout(4000)  # the camera settles and names are placed
            # The still is a picture of the map: the corner controls are left out.
            page.add_style_tag(content=".embed-full, .embed-depth, .embed-layout { display: none !important; }")
            page.screenshot(path=str(target), type="jpeg", quality=82)
        except Exception as error:  # noqa: BLE001 - any browser failure keeps the old still
            print(f"  poster: failed ({error}); the old still stays")
            return
        finally:
            browser.close()
    for ext in (".png", ".webp"):
        (STATIC / f"{entry.slug}{ext}").unlink(missing_ok=True)
    print(f"  poster: static/atlases/{entry.slug}.jpg")
    poster_copies(target)


def poster_copies(target: Path) -> None:
    """Make the still's smaller copies that phones download (scripts/images.py); without Pillow and Django the
    page shows the still itself until ``python scripts/images.py`` is run."""
    try:
        import images  # scripts/images.py, beside this file

        written, removed = images.make_copies(target)
    except ImportError as error:
        print(f"  copies: skipped ({error}); run python scripts/images.py later")
        return
    print(f"  copies: {len(written)} written, {len(removed)} old removed in static/atlases/{images.SIZED_DIR}/")
# endregion


# region Commands
def cmd_list(entries: dict[str, Entry], args: argparse.Namespace) -> None:
    """Print each atlas: when it was mapped and published, and how many commits its code has moved on since."""
    for entry in entries.values():
        site = published_site(entry.slug)
        print(f"{entry.slug}: {entry.title}")
        if not site:
            print("  not published")
            continue
        print(f"  mapped {site.get('generated_at') or '?'}, published {site.get('published_at') or '?'}")
        revisions = {s.get("id"): s.get("atlas") for s in site.get("sources", [])}
        for source, repo in entry.roots(args.workspaces).items():
            revision = revisions.get(source)
            behind = git(repo, "rev-list", "--count", f"{revision}..HEAD") if revision else None
            state = f"{behind} commits since the map" if behind is not None else f"not found at {repo}"
            print(f"  {source} at {str(revision or '?')[:7]}: {state}")


def cmd_refresh(entries: dict[str, Entry], args: argparse.Namespace) -> None:
    """Publish the chosen atlases again: history overlay, viewer, data and still."""
    for entry in pick(entries, args):
        print(f"{entry.slug}:")
        with tempfile.TemporaryDirectory(prefix="atlas-") as tmp:
            work = Path(tmp)
            atlas = gather(entry, args.workspaces, work, history=not args.no_history, codeatlas=args.codeatlas)
            print(summary(atlas))
            if not confirm(f"Publish {entry.slug} to static/atlases/?", args.yes):
                print("  skipped")
                continue
            publish(entry, atlas, work, args.codeatlas)
        if not args.no_poster:
            poster(entry)
    print("Done. Review with `git status static/atlases`, then commit on a branch and open a pull request.")


def cmd_remap(entries: dict[str, Entry], args: argparse.Namespace) -> None:
    """Map the code again with Claude Code and the CodeAtlas skill, then refresh."""
    if shutil.which("claude") is None:
        raise SystemExit("remap needs Claude Code (`claude`) on the PATH")
    for entry in pick(entries, args):
        repo = entry.repo_dir(args.workspaces)
        atlas = entry.atlas_path(args.workspaces)
        missing = [str(folder) for folder in entry.roots(args.workspaces).values() if not folder.is_dir()]
        if missing:
            raise SystemExit(f"{entry.slug}: {', '.join(missing)} not found (pass --workspaces)")
        others = {source: folder for source, folder in entry.roots(args.workspaces).items() if source != entry.source}
        print(f"{entry.slug}: mapping {repo}{''.join(f' and {folder}' for folder in others.values())}")
        if not (repo / ".claude" / "skills" / "codeatlas").is_dir():
            cli = ["--cli", shlex.join(args.codeatlas)] if args.codeatlas != ["codeatlas"] else []
            run([*args.codeatlas, "skill", "install", "--profile", "claude", *cli], cwd=repo)
        earlier = (
            f"An earlier atlas is at {atlas.relative_to(repo).as_posix()}: run it again from that one "
            "(`codeatlas init --from`) so its ids stay the same. "
            if atlas.is_file()
            else ""
        )
        also = "".join(f", and {folder} as `{source}`" for source, folder in others.items())
        prompt = (
            f"Map this repository with CodeAtlas as the source `{entry.source}`{also}{' into one atlas' if others else ''}, titled \"{entry.title}\". {earlier}"
            f"Write the finished atlas to {atlas.relative_to(repo).as_posix()}, replacing any file there. "
            "Keep the work folder outside the repository. Stop when `codeatlas check` passes."
        )
        env = dict(os.environ)
        if not args.api_key:
            env.pop("ANTHROPIC_API_KEY", None)  # so Claude Code uses the signed-in subscription
        command = ["claude", "-p", prompt, "--permission-mode", "acceptEdits", "--allowedTools", *REMAP_TOOLS]
        for folder in others.values():
            command += ["--add-dir", str(folder)]
        if args.model:
            command += ["--model", args.model]
        print("  $", shlex.join(command[:2]) + " ...", flush=True)
        if subprocess.run(command, cwd=repo, env=env).returncode != 0 or not atlas.is_file():
            raise SystemExit(f"{entry.slug}: Claude Code did not finish the atlas at {atlas}")
    cmd_refresh(entries, args)


def pick(entries: dict[str, Entry], args: argparse.Namespace) -> list[Entry]:
    """The entries named on the command line, or all of them with ``--all``."""
    if args.all:
        return list(entries.values())
    if not args.slugs:
        raise SystemExit(f"name an atlas ({', '.join(entries)}) or pass --all")
    unknown = [slug for slug in args.slugs if slug not in entries]
    if unknown:
        raise SystemExit(f"not in {MANIFEST.name}: {', '.join(unknown)}")
    return [entries[slug] for slug in args.slugs]
# endregion


# region CLI
def main(argv: list[str] | None = None) -> None:
    """Parse the command line and run a command."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("\n\n", 1)[1])
    parser.add_argument("--workspaces", type=Path, default=Path(os.environ.get("ATLAS_WORKSPACES", ROOT.parent)), help="folder holding the mapped repositories (default: ATLAS_WORKSPACES, else this repository's parent)")
    parser.add_argument("--codeatlas", type=shlex.split, default=shlex.split(os.environ.get("CODEATLAS", "codeatlas")), help="how to run codeatlas (default: CODEATLAS, else `codeatlas`)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="what is published and how far behind its code each map is")
    for name, text in (("refresh", "publish atlases again with the current viewer"), ("remap", "map the code again with Claude Code, then refresh")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("slugs", nargs="*", help="atlases from atlases.toml")
        sub.add_argument("--all", action="store_true", help="every atlas in atlases.toml")
        sub.add_argument("--yes", "-y", action="store_true", help="publish without asking")
        sub.add_argument("--no-history", action="store_true", help="keep the published git history overlay")
        sub.add_argument("--no-poster", action="store_true", help="keep the published still image")
        if name == "remap":
            sub.add_argument("--model", help="the model Claude Code uses (default: its own)")
            sub.add_argument("--api-key", action="store_true", help="let Claude Code use ANTHROPIC_API_KEY instead of the subscription")
    args = parser.parse_args(argv)
    entries = read_manifest()
    {"list": cmd_list, "refresh": cmd_refresh, "remap": cmd_remap}[args.command](entries, args)


if __name__ == "__main__":
    sys.exit(main())
# endregion
