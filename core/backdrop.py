"""The site background (stars, Earth, aurora...) as one settings file.

``content/backdrop.json`` holds what the background tuner's "Copy settings" button gives:
``{"from": "<preset>", "changes": {...}}``, where ``changes`` lists only the values that differ from
:data:`DEFAULTS`. The defaults are the original Orbit background, so an empty or missing file draws that.

This module turns the settings into the CSS custom properties and classes that ``backdrop.html`` and
``base.css`` use for the parts that never move or that move with CSS alone; ``core/static/core/js/backdrop.js``
reads the same settings for the parts drawn by script (stars, the real map, the aurora, positions that depend on
the window's size). The two must agree on names: a key added here needs its use there.
"""

from __future__ import annotations

import json
import logging
import math
import re
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

# #region Defaults and allowed values
DEFAULTS: dict[str, float | bool | str] = {
    # Sky
    "skyTop": "#07080d", "skyHorizon": "#07080d", "nebula": 0.0, "nebulaColor": "#3b3478", "vignette": 0.0, "scan": 0.0,
    # Stars
    "density": 3.0, "starSize": 1.0, "tint": 0.4, "twinkle": 0.0, "drift": 0.0, "parallax": 0.0, "milky": 0.0, "shooting": 0.0,
    # Earth
    "earthSize": 1.0, "peek": 1.0, "earthX": 65.0, "spin": 240.0, "land": 1.0, "landCover": 0.5, "landColor": "#5e8f36",
    "dots": 0.0, "clouds": 0.6, "cloudCover": 0.5, "cloudSpin": 170.0, "ocean": "#2f6fb5", "oceanDeep": "#0b2553",
    # Earth look (real map)
    "surface": "noise", "limbLat": 50.0, "fore": 0.35, "lonTop": -10.0, "mapSpin": 1500.0, "mapDir": "-1",
    "landPaint": "biome", "terrain": 0.5, "shallows": 0.4, "coast": 0.0, "coastWidth": 1.0, "coastColor": "#e9f3ff",
    "borders": 0.0, "graticule": 0.0, "lineColor": "#cfe3ff",
    # Atmosphere
    "atmo": "#5aa0ff", "glow": 1.0, "rim": 1.0, "haze": 0.0, "sheen": 1.0,
    # Day and night
    "night": 0.0, "term": 0.55, "soft": 240.0, "cycle": 0.0, "lights": 0.0, "nightColor": "#02040b",
    # Sun
    "sun": 0.0, "sunX": 0.62, "sunColor": "#ffb27a",
    # Aurora
    "aurora": 0.0, "auroraMode": "events", "auroraEvery": 2.0, "auroraLength": 40.0, "auroraX": 0.45,
    "auroraWidth": 0.55, "auroraHeight": 170.0, "auroraLift": 14.0, "auroraRays": 0.45, "auroraSpeed": 1.0,
    "auroraColor": "#53ffa8", "auroraTop": "#ff4f8a",
    # Radar grid
    "grid": 0.0, "gridColor": "#ff5a4f", "gridSpin": 0.3,
    # Satellite
    "sat": True, "satPath": "flyby", "satAlt": 70.0, "satSpeed": 70.0,
}

CHOICES: dict[str, tuple[str, ...]] = {
    "surface": ("noise", "map"),
    "mapDir": ("-1", "1"),
    "landPaint": ("biome", "flat"),
    "auroraMode": ("events", "always"),
    "satPath": ("flyby", "orbit"),
}

_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
# #endregion


# #region Loading
@dataclass(frozen=True)
class Backdrop:
    """Validated background settings and what the page needs from them."""

    settings: dict[str, float | bool | str]
    css: str
    classes: str


def clean(changes: object) -> dict[str, float | bool | str]:
    """Merge tuner changes over :data:`DEFAULTS`, dropping keys and values the background does not know.

    Args:
        changes: The ``changes`` object from the settings file (anything else counts as no changes).

    Returns:
        A full settings dict with every key of :data:`DEFAULTS`.
    """

    merged = dict(DEFAULTS)
    if not isinstance(changes, dict):
        return merged
    for key, value in changes.items():
        default = DEFAULTS.get(key)
        if default is None:
            logger.warning("backdrop: ignoring unknown setting %r", key)
            continue
        if isinstance(default, bool):
            ok = isinstance(value, bool)
        elif isinstance(default, float):
            ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
            value = float(value) if ok else value
        elif key in CHOICES:
            value = str(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value
            ok = value in CHOICES[key]
        else:
            ok = isinstance(value, str) and bool(_COLOR.match(value))
        if ok:
            merged[key] = value
        else:
            logger.warning("backdrop: ignoring bad value %r for %r", value, key)
    return merged


def settings_path() -> Path:
    """Where the settings file lives: ``BACKDROP_FILE`` if set, else ``content/backdrop.json``."""

    return Path(getattr(settings, "BACKDROP_FILE", Path(settings.CONTENT_DIR) / "backdrop.json"))


_cache: dict[str, tuple[float, Backdrop]] = {}


def load() -> Backdrop:
    """Read, validate and render the settings file, cached until the file changes."""

    path = settings_path()
    try:
        mtime = path.stat().st_mtime
    except OSError:
        mtime = -1.0
    hit = _cache.get(str(path))
    if hit and hit[0] == mtime:
        return hit[1]
    changes: object = {}
    if mtime >= 0:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            changes = data.get("changes", {}) if isinstance(data, dict) else {}
        except (OSError, ValueError) as error:
            logger.warning("backdrop: could not read %s (%s); using the defaults", path, error)
    values = clean(changes)
    backdrop = Backdrop(settings=values, css=css_text(values), classes=" ".join(classes(values)))
    _cache[str(path)] = (mtime, backdrop)
    return backdrop
# #endregion


# #region Colours
def _rgb(hex_color: str) -> tuple[int, int, int]:
    """``#rrggbb`` as three 0-255 ints."""

    n = int(hex_color[1:], 16)
    return n >> 16 & 255, n >> 8 & 255, n & 255


def _mix(a: str, b: str, t: float) -> str:
    """Blend two ``#rrggbb`` colours, ``t`` = 0 gives ``a``."""

    x, y = _rgb(a), _rgb(b)
    return "#" + "".join(f"{round(max(0, min(255, p + (q - p) * t))):02x}" for p, q in zip(x, y))


def _rgba(hex_color: str, alpha: float) -> str:
    """CSS ``rgba()`` for a hex colour and an alpha clamped to 0-1."""

    r, g, b = _rgb(hex_color)
    return f"rgba({r},{g},{b},{max(0.0, min(1.0, alpha)):.3f})"


def _num(value: float) -> str:
    """A short CSS number."""

    return f"{value:.4f}".rstrip("0").rstrip(".") or "0"
# #endregion


# #region CSS
def css_vars(s: dict) -> tuple[dict[str, str], dict[str, str]]:
    """The custom properties for ``:root`` (sizes the page layout also uses) and for ``.backdrop``.

    Mirrors the background tuner's ``apply()``.
    """

    atmo = s["atmo"]
    root = {"--bd-es": _num(s["earthSize"]), "--bd-pk": _num(s["peek"])}
    scene = {
        "--sky-top": s["skyTop"], "--sky-hz": s["skyHorizon"],
        "--neb": _num(s["nebula"]), "--neb-c": _rgba(s["nebulaColor"], 0.5), "--neb-c2": _rgba(_mix(s["nebulaColor"], "#ffffff", 0.2), 0.3),
        "--milky": _num(s["milky"]), "--vig": _num(s["vignette"]), "--scan": _num(s["scan"]),
        "--ex": _num(s["earthX"]), "--spin": f"{_num(s['spin'])}s", "--cspin": f"{_num(s['cloudSpin'])}s",
        "--land": _num(s["land"]), "--clouds": _num(s["clouds"]), "--dot": f"{_num(s['dots'])}px",
        "--ocean": s["ocean"], "--ocean-deep": s["oceanDeep"], "--ocean-mid": _mix(s["ocean"], s["oceanDeep"], 0.55),
        "--glow": _num(s["glow"]), "--glow-c1": _rgba(atmo, 0.28), "--glow-c2": _rgba(_mix(atmo, "#ffffff", 0.4), 0.55),
        "--rim": _num(s["rim"]), "--rim-c1": _rgba(_mix(atmo, "#ffffff", 0.25), 0.45), "--rim-c2": _rgba(_mix(atmo, "#ffffff", 0.55), 0.7),
        "--haze-c": _rgba(atmo, 0.34 * s["haze"]), "--haze-c2": _rgba(atmo, 0.12 * s["haze"]),
        "--sheen-c": f"rgba(255,255,255,{0.1 * s['sheen']:.3f})",
        "--night-c": _rgba(s["nightColor"], s["night"]), "--soft": f"{_num(s['soft'])}px", "--lights": _num(s["lights"]),
        "--cyc-dur": f"{30 + (1 - s['cycle']) * 150:.0f}s",
        "--sun": _num(min(1.0, s["sun"])), "--sun-c1": _rgba(s["sunColor"], 0.95), "--sun-c2": _rgba(s["sunColor"], 0.32),
        "--grid": _num(s["grid"]), "--grid-c": _rgba(s["gridColor"], 0.85), "--gs": "46px",
        "--gspin": f"{60 + (1 - s['gridSpin']) * 600:.0f}s",
        "--sat-dur": f"{_num(s['satSpeed'])}s", "--mspin": f"{_num(s['mapSpin'])}s",
        "--m0": f"{_num(-s['lonTop'])}deg", "--m1": f"{_num(-s['lonTop'] + 360 * float(s['mapDir']))}deg",
    }
    return root, scene


def css_text(s: dict) -> str:
    """The ``<style>`` body for the settings: ``:root{...}.backdrop{...}``."""

    root, scene = css_vars(s)
    block = lambda props: ";".join(f"{k}:{v}" for k, v in props.items())  # noqa: E731
    return f":root{{{block(root)}}}.backdrop{{{block(scene)}}}"


def classes(s: dict) -> list[str]:
    """State classes for ``.backdrop`` that switch parts off or pick a variant (see base.css)."""

    flags = {
        "bd-no-land": s["land"] <= 0, "bd-no-cloud": s["clouds"] <= 0, "bd-no-night": s["night"] <= 0,
        "bd-no-lights": s["lights"] <= 0 or s["night"] <= 0, "bd-no-grid": s["grid"] <= 0, "bd-no-sun": s["sun"] <= 0,
        "bd-no-aur": s["aurora"] <= 0, "bd-no-sat": not s["sat"], "bd-no-haze": s["haze"] <= 0,
        "bd-dots": s["dots"] > 0, "bd-no-cycle": s["cycle"] <= 0, "bd-no-gspin": s["gridSpin"] <= 0,
        "bd-orbit": s["satPath"] == "orbit", "bd-flyby": s["satPath"] != "orbit",
        "bd-is-map": s["surface"] == "map", "bd-is-noise": s["surface"] != "map",
    }
    return [name for name, on in flags.items() if on]
# #endregion
