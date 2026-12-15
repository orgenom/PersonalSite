"""Tests for the background settings file (core.backdrop) and the backdrop markup it feeds."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from django.template.loader import render_to_string
from django.test import SimpleTestCase, override_settings

from core import backdrop


#region Settings
class CleanTests(SimpleTestCase):
    def test_no_changes_gives_the_defaults(self) -> None:
        self.assertEqual(backdrop.clean({}), backdrop.DEFAULTS)
        self.assertEqual(backdrop.clean(None), backdrop.DEFAULTS)

    def test_keeps_valid_values_and_turns_ints_into_floats(self) -> None:
        values = backdrop.clean({"density": 20, "atmo": "#ff5a4f", "sat": False, "surface": "map", "mapDir": 1})
        self.assertEqual(values["density"], 20.0)
        self.assertIsInstance(values["density"], float)
        self.assertEqual(values["atmo"], "#ff5a4f")
        self.assertIs(values["sat"], False)
        self.assertEqual(values["surface"], "map")
        self.assertEqual(values["mapDir"], "1")

    def test_drops_unknown_keys_and_bad_values(self) -> None:
        with self.assertLogs("core.backdrop", "WARNING"):
            values = backdrop.clean({"nope": 1, "atmo": "red;}", "density": "lots", "surface": "cube", "sat": 1, "glow": float("nan")})
        self.assertNotIn("nope", values)
        for key in ("atmo", "density", "surface", "sat", "glow"):
            self.assertEqual(values[key], backdrop.DEFAULTS[key])


class LoadTests(SimpleTestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "backdrop.json"
        self.override = override_settings(BACKDROP_FILE=self.path)
        self.override.enable()

    def tearDown(self) -> None:
        self.override.disable()
        self.dir.cleanup()

    def test_missing_file_draws_the_original_background(self) -> None:
        loaded = backdrop.load()
        self.assertEqual(loaded.settings, backdrop.DEFAULTS)
        self.assertIn("bd-is-noise", loaded.classes)
        self.assertIn("bd-flyby", loaded.classes)

    def test_reads_the_tuner_export(self) -> None:
        self.path.write_text(json.dumps({"from": "dot-matrix", "changes": {"surface": "map", "dots": 4, "peek": 2.15}}))
        loaded = backdrop.load()
        self.assertEqual(loaded.settings["dots"], 4.0)
        self.assertIn("bd-is-map", loaded.classes)
        self.assertIn("bd-dots", loaded.classes)
        self.assertIn("--bd-pk:2.15", loaded.css)

    def test_broken_json_falls_back_to_the_defaults(self) -> None:
        self.path.write_text("{not json")
        with self.assertLogs("core.backdrop", "WARNING"):
            loaded = backdrop.load()
        self.assertEqual(loaded.settings, backdrop.DEFAULTS)
#endregion


#region CSS and markup
class CssTests(SimpleTestCase):
    def test_css_scopes_scene_properties_to_the_backdrop(self) -> None:
        text = backdrop.css_text(backdrop.DEFAULTS)
        self.assertTrue(text.startswith(":root{--bd-es:1;--bd-pk:1}.backdrop{"))
        self.assertIn("--glow-c1:rgba(90,160,255,0.280)", text)
        self.assertNotIn("<", text)

    def test_parts_set_to_zero_are_switched_off(self) -> None:
        names = backdrop.classes(backdrop.clean({"land": 0, "aurora": 0, "sat": False}))
        for name in ("bd-no-land", "bd-no-aur", "bd-no-sat", "bd-no-night", "bd-no-lights"):
            self.assertIn(name, names)

    def test_backdrop_template_carries_settings_and_script(self) -> None:
        html = render_to_string("core/components/backdrop.html")
        self.assertIn('id="backdrop-settings"', html)
        self.assertIn("core/js/backdrop.js", html)
        self.assertIn("world-50m", html)
        self.assertIn(".backdrop{--sky-top:", html)
#endregion
