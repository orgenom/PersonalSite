"""Steam Web API client and data definitions for the About page game widgets."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final, Self
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


#region Constants
STEAM_API_BASE_URL: Final[str] = "https://api.steampowered.com"
STEAM_ICON_URL_TEMPLATE: Final[str] = (
    "https://media.steampowered.com/steamcommunity/public/images/apps/{app_id}/{icon_hash}.jpg"
)
STEAM_HEADER_URL_TEMPLATE: Final[str] = (
    "https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{app_id}/header.jpg"
)
STEAM_STORE_URL_TEMPLATE: Final[str] = "https://store.steampowered.com/app/{app_id}/"

DEFAULT_WIDGET_LIMIT: Final[int] = 10
DEFAULT_TIMEOUT_SECONDS: Final[float] = 5.0
DEFAULT_CACHE_SECONDS: Final[int] = 15 * 60
ERROR_CACHE_SECONDS: Final[int] = 60
WIDGETS_CACHE_KEY: Final[str] = "core:steam:game-widgets:{limit}"
#endregion


#region Exceptions
class SteamAPIError(Exception):
    """Raised when the Steam Web API is unreachable or returns an unusable response."""


class SteamConfigurationError(SteamAPIError):
    """Raised when the Steam API key or SteamID64 is missing or malformed."""
#endregion


#region Data definitions
@dataclass(frozen=True, slots=True)
class SteamGame:
    """A single game from the player's Steam library.

    Attributes:
        app_id: Steam application ID.
        name: Display name of the game.
        playtime_forever_minutes: Total recorded playtime across all platforms.
        playtime_2weeks_minutes: Playtime in the last two weeks (0 if not played recently).
        icon_hash: Hash Steam uses to build the small icon URL (may be empty).
        last_played_at: When the game was last played, or ``None`` if never played.
    """

    app_id: int
    name: str
    playtime_forever_minutes: int = 0
    playtime_2weeks_minutes: int = 0
    icon_hash: str = ""
    last_played_at: datetime | None = None

    @classmethod
    def from_api(cls, payload: Mapping[str, Any]) -> Self:
        """Build a game from one entry of the ``GetOwnedGames`` ``games`` array.

        Args:
            payload: Raw game object returned by the Steam Web API.

        Returns:
            The parsed game.
        """
        last_played = int(payload.get("rtime_last_played") or 0)
        return cls(
            app_id=int(payload["appid"]),
            name=str(payload.get("name") or f"App {payload['appid']}"),
            playtime_forever_minutes=int(payload.get("playtime_forever") or 0),
            playtime_2weeks_minutes=int(payload.get("playtime_2weeks") or 0),
            icon_hash=str(payload.get("img_icon_url") or ""),
            last_played_at=datetime.fromtimestamp(last_played, tz=UTC) if last_played else None,
        )

    @property
    def playtime_forever_hours(self) -> float:
        """Total playtime in hours, rounded to one decimal place."""
        return round(self.playtime_forever_minutes / 60, 1)

    @property
    def playtime_2weeks_hours(self) -> float:
        """Last-two-weeks playtime in hours, rounded to one decimal place."""
        return round(self.playtime_2weeks_minutes / 60, 1)

    @property
    def icon_url(self) -> str | None:
        """Small square icon URL, or ``None`` if Steam did not provide one."""
        if not self.icon_hash:
            return None
        return STEAM_ICON_URL_TEMPLATE.format(app_id=self.app_id, icon_hash=self.icon_hash)

    @property
    def header_image_url(self) -> str:
        """Wide store header image URL (460x215)."""
        return STEAM_HEADER_URL_TEMPLATE.format(app_id=self.app_id)

    @property
    def store_url(self) -> str:
        """Steam store page URL for the game."""
        return STEAM_STORE_URL_TEMPLATE.format(app_id=self.app_id)


@dataclass(frozen=True, slots=True)
class SteamGameWidgets:
    """The game lists rendered by the About page widgets.

    Attributes:
        recently_played: Games ordered by most recent play session.
        most_played: Games ordered by total playtime.
    """

    recently_played: tuple[SteamGame, ...] = ()
    most_played: tuple[SteamGame, ...] = ()

    @property
    def is_empty(self) -> bool:
        """Whether there is nothing to display (unconfigured, private, or API failure)."""
        return not self.recently_played and not self.most_played
#endregion


#region Client
class SteamClient:
    """Minimal read-only client for the public Steam Web API."""

    def __init__(
        self,
        api_key: str,
        steam_id: str,
        *,
        base_url: str = STEAM_API_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        """Create a client for a single Steam account.

        Args:
            api_key: Steam Web API key from https://steamcommunity.com/dev/apikey.
            steam_id: The 17-digit SteamID64 of the account to read.
            base_url: API root, overridable for testing.
            timeout: Per-request timeout in seconds.

        Raises:
            SteamConfigurationError: If the key is missing or the SteamID64 is not numeric.
        """
        api_key = api_key.strip()
        steam_id = steam_id.strip()
        if not api_key:
            raise SteamConfigurationError("STEAM_API_KEY is not set.")
        if not steam_id.isdigit():
            raise SteamConfigurationError(
                "STEAM_ID must be your numeric 17-digit SteamID64, not a custom profile URL name."
            )
        self._api_key = api_key
        self.steam_id = steam_id
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @classmethod
    def from_settings(cls) -> Self:
        """Build a client from ``settings.STEAM_API_KEY`` and ``settings.STEAM_ID``.

        Raises:
            SteamConfigurationError: If either setting is missing or malformed.
        """
        return cls(
            api_key=getattr(settings, "STEAM_API_KEY", ""),
            steam_id=getattr(settings, "STEAM_ID", ""),
        )

    def get_owned_games(self) -> list[SteamGame]:
        """Fetch every game in the player's library, including played free-to-play games.

        Returns:
            Parsed games in the order Steam returns them. Empty if the library is empty
            or the profile's "Game details" privacy setting is not Public.

        Raises:
            SteamAPIError: If the request fails or the response is malformed.
        """
        payload = self._get(
            "IPlayerService/GetOwnedGames/v1/",
            {"include_appinfo": 1, "include_played_free_games": 1},
        )
        response = payload.get("response")
        if not isinstance(response, dict):
            raise SteamAPIError("Steam GetOwnedGames response is missing the 'response' object.")
        if not response:
            logger.warning(
                "Steam returned no library data for %s; make sure the profile's "
                "'Game details' privacy setting is Public.",
                self.steam_id,
            )
            return []
        return [SteamGame.from_api(game) for game in response.get("games", [])]

    def _get(self, endpoint: str, params: Mapping[str, Any]) -> dict[str, Any]:
        """Perform a GET request and decode the JSON body.

        Args:
            endpoint: Path below the API root, e.g. ``IPlayerService/GetOwnedGames/v1/``.
            params: Extra query parameters; the key and SteamID are added automatically.

        Returns:
            The decoded JSON object.

        Raises:
            SteamAPIError: On network errors, non-2xx responses, or invalid JSON.
                Messages never include the API key.
        """
        query = urlencode({"key": self._api_key, "steamid": self.steam_id, "format": "json", **params})
        url = f"{self.base_url}/{endpoint}?{query}"
        try:
            with urlopen(url, timeout=self.timeout) as response:
                payload = json.load(response)
        except HTTPError as exc:
            hint = " (check STEAM_API_KEY)" if exc.code in (401, 403) else ""
            raise SteamAPIError(f"Steam {endpoint} returned HTTP {exc.code}{hint}.") from exc
        except (URLError, TimeoutError) as exc:
            raise SteamAPIError(f"Could not reach Steam {endpoint}.") from exc
        except ValueError as exc:
            raise SteamAPIError(f"Steam {endpoint} returned invalid JSON.") from exc
        if not isinstance(payload, dict):
            raise SteamAPIError(f"Steam {endpoint} returned an unexpected payload.")
        return payload
#endregion


#region Widget helpers
def select_recently_played(
    games: Iterable[SteamGame], limit: int = DEFAULT_WIDGET_LIMIT
) -> tuple[SteamGame, ...]:
    """Return up to ``limit`` games ordered by most recent play session.

    Games that have never been played are excluded.
    """
    played = [game for game in games if game.last_played_at is not None]
    played.sort(key=lambda game: game.last_played_at or datetime.min.replace(tzinfo=UTC), reverse=True)
    return tuple(played[:limit])


def select_most_played(
    games: Iterable[SteamGame], limit: int = DEFAULT_WIDGET_LIMIT
) -> tuple[SteamGame, ...]:
    """Return up to ``limit`` games ordered by total playtime.

    Games with no recorded playtime are excluded.
    """
    played = [game for game in games if game.playtime_forever_minutes > 0]
    played.sort(key=lambda game: game.playtime_forever_minutes, reverse=True)
    return tuple(played[:limit])


def get_steam_game_widgets(limit: int = DEFAULT_WIDGET_LIMIT) -> SteamGameWidgets:
    """Load the About page game lists, cached and safe to call from a view.

    A single ``GetOwnedGames`` call feeds both lists. Results are cached for
    ``settings.STEAM_CACHE_SECONDS``; failures are cached briefly so a Steam outage
    does not slow down every page load. This never raises: when Steam is
    unconfigured, private, or unreachable it returns empty widgets.

    Args:
        limit: Maximum number of games in each list.

    Returns:
        The recently played and most played game lists.
    """
    cache_key = WIDGETS_CACHE_KEY.format(limit=limit)
    cached = cache.get(cache_key)
    if isinstance(cached, SteamGameWidgets):
        return cached

    try:
        games = SteamClient.from_settings().get_owned_games()
    except SteamConfigurationError as exc:
        logger.info("Steam widgets disabled: %s", exc)
        return SteamGameWidgets()
    except SteamAPIError as exc:
        logger.warning("Steam widgets unavailable: %s", exc)
        cache.set(cache_key, SteamGameWidgets(), ERROR_CACHE_SECONDS)
        return SteamGameWidgets()

    widgets = SteamGameWidgets(
        recently_played=select_recently_played(games, limit),
        most_played=select_most_played(games, limit),
    )
    cache.set(cache_key, widgets, getattr(settings, "STEAM_CACHE_SECONDS", DEFAULT_CACHE_SECONDS))
    return widgets
#endregion
