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

    def test_seaside_lighthouse_seal_accepts_either_capture_route(self):
        options = SimpleNamespace(
            goal=self.options.Goal.from_any("moon"),
            capture_sanity=self.options.CaptureSanity.from_any(True),
        )
        rules = dict(self.world_module.capture_location_requirements(options))
        rule = self.world_module.CaptureRule(1, *rules["Seaside Kingdom - The Lighthouse Seal"])

        for inventory, reachable in (
            (set(), False),
            ({"Cheep Cheep (Snow Kingdom)"}, False),
            ({"Cheep Cheep"}, True),
            ({"Gushen"}, True),
        ):
            with self.subTest(inventory=inventory):
                state = SimpleNamespace(has_any=lambda items, player: bool(inventory.intersection(items)))
                self.assertEqual(rule(state), reachable)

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

    def test_moon_puzzles_and_mushroom_rematches_gate_the_used_capture(self):
        options = SimpleNamespace(
            goal=self.options.Goal.from_any("darker"),
            capture_sanity=self.options.CaptureSanity.from_any(True),
        )
        rules = dict(self.world_module.capture_location_requirements(options))
        expectations = {
            "Sand Kingdom - The Invisible Maze": ("Moe-Eye",),
            "Sand Kingdom - An invisible Gleam": ("Moe-Eye",),
            "Sand Kingdom - Where the Transparent Platforms End": ("Moe-Eye",),
            "Sand Kingdom - Jump Onto the Transparent Lift": ("Moe-Eye",),
            "Wooded Kingdom - Elevator Escalation": ("Sherm",),
            "Wooded Kingdom - High Up in the Cave": (("Uproot", "Fire Bro"),),
            "Luncheon Kingdom - Lurking in the Pillar's Shadow": ("Lava Bubble",),
            "Bowser Kingdom - Invader in Bowser's Castle": ("Goomba",),
            "Mushroom Kingdom - Toad Defender": ("Goomba",),
            "Mushroom Kingdom - Tussle in Tostarena: Rematch": ("Knucklotec's Fist",),
            "Mushroom Kingdom - Struggle in Steam Gardens: Rematch": ("Uproot",),
            "Mushroom Kingdom - Dust-Up in New Donk City: Rematch": ("Sherm",),
            "Mushroom Kingdom - Battle in Bubblaine: Rematch": ("Gushen",),
            "Mushroom Kingdom - Blowup at Mount Volbono: Rematch": ("Lava Bubble",),
            "Mushroom Kingdom - Rumble in Crumbleden: Rematch": ("Yoshi",),
        }
        for location, captures in expectations.items():
            with self.subTest(location=location):
                self.assertEqual(rules[location], captures)
