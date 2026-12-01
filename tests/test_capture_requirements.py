import unittest
from importlib import import_module
from types import SimpleNamespace

from test_tracker_regen import _load_world


class CaptureRequirementsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world_module = _load_world()
        cls.options = import_module(f"{cls.world_module.__name__}.Options")

    def test_luncheon_lava_and_fork_requirements(self):
        options = SimpleNamespace(
            goal=self.options.Goal.from_any("moon"),
            capture_sanity=self.options.CaptureSanity.from_any(True),
        )
        rules = dict(self.world_module.capture_location_requirements(options))
        self.assertEqual(rules["Luncheon Kingdom - Atop the Jutting Crag"], ("Lava Bubble",))
        self.assertEqual(rules["Luncheon Kingdom - Golden Turnip Recipe 2"], ("Lava Bubble",))
        for name in ("Fork Flickin' to the Summit", "Fork Flickin' Detour"):
            self.assertEqual(rules[f"Luncheon Kingdom - {name}"], ("Lava Bubble", "Volbonan"))

    def test_capture_rules_reference_registered_locations_and_unlocks(self):
        options = SimpleNamespace(
            goal=self.options.Goal.from_any("darker"),
            capture_sanity=self.options.CaptureSanity.from_any(True),
        )
        rules = list(self.world_module.capture_location_requirements(options))
        known_captures = set(self.world_module.capture_items)
        self.assertEqual(len(rules), len(dict(rules)))
        for name, requirements in rules:
            self.assertIn(name, self.world_module.SMOWorld.location_name_to_id)
            captures = self.world_module.CaptureRule(1, *requirements).item_names()
            self.assertLessEqual(captures, known_captures, name)
