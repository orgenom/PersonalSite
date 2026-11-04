"""Tests for the Steam Web API client and widget helpers."""

from __future__ import annotations

import io
import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from core.steam import (
    SteamAPIError,
    SteamClient,
    SteamConfigurationError,
    SteamGame,
    SteamGameWidgets,
    get_steam_game_widgets,
    select_most_played,
    select_recently_played,
)

TEST_API_KEY = "TESTKEY123"
TEST_STEAM_ID = "76561197960287930"


#region Helpers
def _json_response(payload: Any) -> MagicMock:
    """Build a mock ``urlopen`` context manager that yields ``payload`` as JSON."""
    response = MagicMock()
    response.__enter__.return_value = io.BytesIO(json.dumps(payload).encode())
    return response


def _game(app_id: int, minutes: int = 0, last_played: int = 0) -> dict[str, Any]:
    """Build a raw ``GetOwnedGames`` game entry."""
    return {
        "appid": app_id,
        "name": f"Game {app_id}",
        "playtime_forever": minutes,
        "img_icon_url": f"hash{app_id}",
        "rtime_last_played": last_played,
    }
#endregion


#region Data definitions
class SteamGameTests(SimpleTestCase):
    """Parsing and derived fields on ``SteamGame``."""

    def test_from_api_parses_fields_and_urls(self) -> None:
        """Raw API fields map onto the dataclass and derived URLs."""
        game = SteamGame.from_api(
            {
                "appid": 570,
                "name": "Dota 2",
                "playtime_forever": 125,
                "playtime_2weeks": 30,
                "img_icon_url": "abc",
                "rtime_last_played": 1_700_000_000,
            }
        )
        self.assertEqual(game.app_id, 570)
        self.assertEqual(game.name, "Dota 2")
        self.assertEqual(game.playtime_forever_hours, 2.1)
        self.assertEqual(game.playtime_2weeks_hours, 0.5)
        self.assertEqual(game.last_played_at, datetime.fromtimestamp(1_700_000_000, tz=UTC))
        self.assertEqual(
            game.icon_url,
            "https://media.steampowered.com/steamcommunity/public/images/apps/570/abc.jpg",
        )
        self.assertIn("/apps/570/header.jpg", game.header_image_url)
        self.assertEqual(game.store_url, "https://store.steampowered.com/app/570/")

    def test_from_api_handles_missing_optional_fields(self) -> None:
        """Never-played games without icons parse with safe defaults."""
        game = SteamGame.from_api({"appid": 10, "rtime_last_played": 0})
        self.assertEqual(game.name, "App 10")
        self.assertEqual(game.playtime_forever_minutes, 0)
        self.assertIsNone(game.last_played_at)
        self.assertIsNone(game.icon_url)
#endregion


#region Widget selection
class WidgetSelectionTests(SimpleTestCase):
    """Ordering and filtering for the two widget lists."""

    def setUp(self) -> None:
        self.games = [
            SteamGame.from_api(_game(1, minutes=50, last_played=300)),
            SteamGame.from_api(_game(2, minutes=500, last_played=100)),
            SteamGame.from_api(_game(3, minutes=0, last_played=0)),
            SteamGame.from_api(_game(4, minutes=200, last_played=200)),
        ]

    def test_recently_played_orders_by_last_played_and_skips_unplayed(self) -> None:
        """Most recent first; never-played games are excluded."""
        result = select_recently_played(self.games)
        self.assertEqual([game.app_id for game in result], [1, 4, 2])

    def test_most_played_orders_by_playtime_and_skips_zero(self) -> None:
        """Highest playtime first; zero-playtime games are excluded."""
        result = select_most_played(self.games)
        self.assertEqual([game.app_id for game in result], [2, 4, 1])

    def test_limit_is_respected(self) -> None:
        """Lists are truncated to the requested limit."""
        self.assertEqual(len(select_recently_played(self.games, limit=2)), 2)
        self.assertEqual(len(select_most_played(self.games, limit=1)), 1)
#endregion


#region Client
@patch("core.steam.urlopen")
class SteamClientTests(SimpleTestCase):
    """HTTP behavior of ``SteamClient``."""

    def setUp(self) -> None:
        self.client_ = SteamClient(TEST_API_KEY, TEST_STEAM_ID)

    def test_get_owned_games_sends_expected_query(self, mock_urlopen: MagicMock) -> None:
        """The request targets GetOwnedGames with app info and free games enabled."""
        mock_urlopen.return_value = _json_response(
            {"response": {"game_count": 1, "games": [_game(570, minutes=60, last_played=1)]}}
        )
        games = self.client_.get_owned_games()

        self.assertEqual([game.app_id for game in games], [570])
        url = urlparse(mock_urlopen.call_args.args[0])
        query = parse_qs(url.query)
        self.assertEqual(url.netloc, "api.steampowered.com")
        self.assertEqual(url.path, "/IPlayerService/GetOwnedGames/v1/")
        self.assertEqual(query["key"], [TEST_API_KEY])
        self.assertEqual(query["steamid"], [TEST_STEAM_ID])
        self.assertEqual(query["include_appinfo"], ["1"])
        self.assertEqual(query["include_played_free_games"], ["1"])

    def test_private_profile_returns_empty_list(self, mock_urlopen: MagicMock) -> None:
        """Steam returns an empty ``response`` object when game details are private."""
        mock_urlopen.return_value = _json_response({"response": {}})
        with self.assertLogs("core.steam", level="WARNING"):
            self.assertEqual(self.client_.get_owned_games(), [])

    def test_http_error_raises_without_leaking_key(self, mock_urlopen: MagicMock) -> None:
        """Auth failures raise ``SteamAPIError`` and never expose the API key."""
        mock_urlopen.side_effect = HTTPError("https://example.invalid", 403, "Forbidden", None, None)
        with self.assertRaises(SteamAPIError) as ctx:
            self.client_.get_owned_games()
        self.assertIn("403", str(ctx.exception))
        self.assertNotIn(TEST_API_KEY, str(ctx.exception))

    def test_invalid_json_raises(self, mock_urlopen: MagicMock) -> None:
        """Non-JSON bodies raise ``SteamAPIError``."""
        response = MagicMock()
        response.__enter__.return_value = io.BytesIO(b"<html>oops</html>")
        mock_urlopen.return_value = response
        with self.assertRaises(SteamAPIError):
            self.client_.get_owned_games()


class SteamClientConfigurationTests(SimpleTestCase):
    """Validation of client credentials."""

    def test_missing_key_raises(self) -> None:
        """An empty API key is rejected."""
        with self.assertRaises(SteamConfigurationError):
            SteamClient("", TEST_STEAM_ID)

    def test_vanity_name_instead_of_steam_id_raises(self) -> None:
        """A custom profile URL name is rejected in favor of the numeric SteamID64."""
        with self.assertRaises(SteamConfigurationError):
            SteamClient(TEST_API_KEY, "my-vanity-name")
#endregion


#region Widget service
@override_settings(STEAM_API_KEY=TEST_API_KEY, STEAM_ID=TEST_STEAM_ID, STEAM_CACHE_SECONDS=60)
class GetSteamGameWidgetsTests(SimpleTestCase):
    """Caching and failure handling of ``get_steam_game_widgets``."""

    def setUp(self) -> None:
        cache.clear()
        self.addCleanup(cache.clear)

    @patch("core.steam.urlopen")
    def test_builds_both_lists_from_one_request_and_caches(self, mock_urlopen: MagicMock) -> None:
        """One API call feeds both lists, and repeat calls hit the cache."""
        mock_urlopen.return_value = _json_response(
            {"response": {"games": [_game(1, 10, 200), _game(2, 90, 100)]}}
        )
        widgets = get_steam_game_widgets()
        again = get_steam_game_widgets()

        self.assertEqual([game.app_id for game in widgets.recently_played], [1, 2])
        self.assertEqual([game.app_id for game in widgets.most_played], [2, 1])
        self.assertEqual(widgets, again)
        mock_urlopen.assert_called_once()

    @override_settings(STEAM_API_KEY="", STEAM_ID="")
    @patch("core.steam.urlopen")
    def test_unconfigured_returns_empty_without_request(self, mock_urlopen: MagicMock) -> None:
        """Missing credentials disable the widgets without calling Steam."""
        self.assertTrue(get_steam_game_widgets().is_empty)
        mock_urlopen.assert_not_called()

    @patch("core.steam.urlopen")
    def test_api_failure_returns_empty_widgets(self, mock_urlopen: MagicMock) -> None:
        """API errors are swallowed so the About page still renders."""
        mock_urlopen.side_effect = HTTPError("https://example.invalid", 500, "Error", None, None)
        with self.assertLogs("core.steam", level="WARNING"):
            self.assertEqual(get_steam_game_widgets(), SteamGameWidgets())
#endregion
