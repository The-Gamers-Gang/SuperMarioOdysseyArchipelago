import os
from math import floor
from typing import Mapping, Any, TextIO
from .Items import item_table, SMOItem, filler_item_table, outfits, shop_items, multi_moons, \
    moon_item_table, moon_types, story_moons, world_list, stickers, souvenirs, capture_items, \
    location_hint_list
from .Locations import locations_table, SMOLocation, locations_list, post_game_locations_list, \
    special_locations_table, full_moon_locations_list, goals_table, LAKE_PAINTING_CHECK, \
    LAKE_PAINTING_ID, LAKE_PAINTING_MOONS
from .Options import SMOOptions
from .KingdomOrder import (EARLY_KINGDOMS, SLOT_KEY, validate_order,
                           SHORT_KINGDOMS, SHORT_KEY, roll_short_route, validate_short_route,
                           PERMIT_IDS, PERMIT_KEY, PERMIT_NAMES, PERMIT_WORLDS, permit_bowser_quota,
                           ALL_MOONS_VERSION, LAKE_PAINTING_SLOT_KEY, has_lake_painting_route)
from .Rules import CaptureRule, capture_location_requirements, set_rules
from .Regions import create_regions
from BaseClasses import Item, ItemClassification
from worlds.AutoWorld import World
from worlds.LauncherComponents import (Component, components, Type as component_type, SuffixIdentifier, launch as launch_component)
from settings import Group, UserFolderPath
from Utils import output_path


def launch_client(*args: str):
    from .Connector.Client import launch
    print(len(args))
    launch_component(launch, name="SMOClient", args=args)

component = Component("Super Mario Odyssey Client", component_type=component_type.CLIENT,
                      game_name="Super Mario Odyssey", func=launch_client)
components.append(component)


class SMOWorld(World):
    """Super Mario Odyssey is a 3-D Platformer where Mario sets off across the world with his companion Cappy to save Princess Peach and Cappy's sister Tiara from Bowser's wedding plans."""
    game = "Super Mario Odyssey"

    #settings_key = "smo_settings"
    #settings : SMOSettings

    options_dataclass = SMOOptions
    options: SMOOptions

    topology_present = True  # show path to required location checks in spoiler

    # ID of first item and location, could be hard-coded but code may be easier
    # to read with this as a property.
    # instead of dynamic numbering, IDs could be part of data
    # The following two dicts are required for the generation to know which
    # items exist. They could be generated from json or something else. They can
    # include events, but don't have to since events will be placed manually.
    item_name_to_id = {**item_table, **moon_types, **PERMIT_IDS}

    location_name_to_id = locations_table
    # Number of Power Moons required to leave each kingdom
    moon_counts = {
        "cascade": 5,
        "sand": 16,
        "lake": 8,
        "wooded": 16,
        "lost": 10,
        "metro": 20,
        "snow": 10,
        "seaside": 10,
        "luncheon": 18,
        "ruined": 3,
        "bowser": 8,
        "dark": 250,
        "darker": 500
    }

    # Number of Power Moons required to unlock post game outfits.
    outfit_moon_counts = {
        "Luigi Cap" : 160,
        "Luigi Suit" : 180,
        "Doctor Headwear" : 220,
        "Doctor Outfit" : 240,
        "Waluigi Cap" : 260,
        "Waluigi Suit" : 280,
        "Diddy Kong Hat" : 300,
        "Diddy Kong Suit" : 320,
        "Wario Cap" : 340,
        "Wario Suit" : 360,
        "Hakama" : 380,
        "Bowser's Top Hat" : 420,
        "Bowser's Tuxedo" : 440,
        "Bridal Veil" : 460,
        "Bridal Gown" : 480,
        "Gold Mario Cap" : 500,
        "Gold Mario Suit" : 500,
        "Metal Mario Cap" : 500,
        "Metal Mario Suit" : 500
    }

    # Maximum number of Power Moons for any given kingdom's progression
    max_counts = {
        "cascade": 19,
        "sand": 65,
        "lake": 28,
        "wooded": 53,
        "lost": 20,
        "metro": 57,
        "snow": 35,
        "seaside": 51,
        "luncheon": 53,
        "ruined": 6,
        "bowser": 40,
        "dark": 375,
        "darker": 750
    }
    # Number of Power Moon checks in each kingdom
    max_checks = {
        "cap": 31,
        "cascade": 42,
        "sand": 93,
        "lake": 44,
        "wooded": 80,
        "cloud": 9,
        "lost": 35,
        "metro": 85,
        "snow": 57,
        "seaside": 73,
        "luncheon": 72,
        "ruined": 12,
        "bowser": 64,
        "moon": 38,
        "mushroom": 55,
        "dark": 26,
        "darker": 3
    }

    placed_counts = {
        "cascade": 0,
        "sand": 0,
        "lake": 0,
        "wooded": 0,
        "lost": 0,
        "metro": 0,
        "snow": 0,
        "seaside": 0,
        "luncheon": 0,
        "ruined": 0,
        "bowser": 0,
        "dark": 0,
        "darker": 0
    }

    # Items can be grouped using their names to allow easy checking if any item
    # from that group has been collected. Group names can also be used for !hint
    item_name_groups = {
        "Cap": ["Cap Power Moon"],
        "Cascade": ["Cascade Power Moon","Cascade Story Moon", "Cascade Multi-Moon"],
        "Sand": ["Sand Power Moon","Sand Story Moon", "Sand Multi-Moon"],
        "Lake": ["Lake Power Moon", "Lake Multi-Moon"],
        "Wooded": ["Wooded Power Moon","Wooded Story Moon", "Wooded Multi-Moon"],
        "Cloud": ["Cloud Power Moon"],
        "Lost": ["Lost Power Moon"],
        "Metro": ["Metro Power Moon","Metro Story Moon", "Metro Multi-Moon"],
        "Snow": ["Snow Power Moon","Snow Story Moon", "Snow Multi-Moon"],
        "Seaside": ["Seaside Power Moon","Seaside Story Moon", "Seaside Multi-Moon"],
        "Luncheon": ["Luncheon Power Moon","Luncheon Story Moon", "Luncheon Multi-Moon"],
        "Ruined": ["Ruined Power Moon", "Ruined Multi-Moon"],
        "Bowser": ["Bowser Power Moon","Bowser Story Moon", "Bowser Multi-Moon"],
        "Moon": ["Moon Power Moon"],
        "Mushroom": ["Power Star", "Mushroom Multi-Moon"],
        "Dark": ["Dark Side Power Moon", "Dark Side Multi-Moon"],
        "Darker": ["Darker Side Multi-Moon"]
    }

    shine_items : dict[int, list[str]] = {}
    shine_replace_data = {}
    shine_colors : dict[int, int] = {}
    color_list : list[int] = []
    shop_games : list[str] = []
    shop_players : list[str] = []
    shop_ap_items : list[str] = []
    shop_replace_data = {}
    coin_values = {}

    early_kingdom_order = ()  # Restored only for seeds with the legacy slot key.
    short_route = ()
    kingdom_permits = False
    lake_painting = False
    legacy_shop_locations = False
    # Unversioned slots predate the split between the Cap intro and its revisit.
    reachability_version = 3

    # Change regionals to be dependent on the option
    def fill_slot_data(self) -> Mapping[str, Any]:
        local_shop_items = [self.location_name_to_id[location.name] for location in self.get_locations()
                            if location.is_event and (location.name in outfits or location.name in shop_items)]
        return {**(self.options.as_dict("goal", "colors", "capture_sanity", "death_link", "shop_sanity")),
                "local_shop_items": local_shop_items, "counts" : self.moon_counts,
                "shine_items" : self.shine_items, "shine_replace_data" : self.shine_replace_data, "shine_colors" : self.shine_colors,
                "shop_games" : self.shop_games, "shop_players" : self.shop_players, "shop_ap_items" : self.shop_ap_items,
                "shop_replace_data" : self.shop_replace_data, "coin_values" : self.coin_values,
                "regionals" : False, "moon_reward_version": 2, "reachability_version": self.reachability_version,
                **({SLOT_KEY: list(self.early_kingdom_order)} if self.early_kingdom_order else {}),
                **({SHORT_KEY: list(self.short_route)} if self.short_route else {}),
                **({PERMIT_KEY: True} if self.kingdom_permits else {}),
                **({LAKE_PAINTING_SLOT_KEY: True} if self.lake_painting else {})}

    def create_regions(self):
        self.coin_values = {}
        self.color_list = []
        self.moon_counts = dict(self.moon_counts)
        # Check if this is Universal Tracker generation using existing slot data
        if getattr(self.multiworld, "generation_is_fake", False):
            if hasattr(self.multiworld, "re_gen_passthrough"):
                if "Super Mario Odyssey" in self.multiworld.re_gen_passthrough:
                    passthrough = self.multiworld.re_gen_passthrough["Super Mario Odyssey"]
                    # Use the moon counts from the original generation
                    self.moon_counts = dict(passthrough["MoonCounts"])
                    self.reachability_version = passthrough.get("reachability_version", 1)
                    self.early_kingdom_order = validate_order(passthrough.get("EarlyKingdomOrder", ()))
                    self.short_route = validate_short_route(passthrough.get("ShortKingdomRoute", ()))
                    self.kingdom_permits = passthrough.get(PERMIT_KEY) is True
                    self.lake_painting = (passthrough.get(LAKE_PAINTING_SLOT_KEY) is True
                                          and has_lake_painting_route(self.short_route))
                    self.options.goal.value = (
                        self.options.goal.option_moon if self.short_route
                        else passthrough.get("Goal", self.options.goal.value)
                    )
                    self.options.capture_sanity.value = passthrough.get("CaptureSanity", 0)
                    self.legacy_shop_locations = passthrough.get("ShopSanity") is None
                    if not self.legacy_shop_locations:
                        self.options.shop_sanity.value = passthrough["ShopSanity"]
        else:
            self.lake_painting = has_lake_painting_route(self.short_route)
            if self.options.counts > 0:
                self.randomize_moon_amounts()
        create_regions(self, self.multiworld, self.player)
        if not self.legacy_shop_locations:
            self.create_local_shop_events()

    def create_local_shop_events(self):
        shop_sanity = self.options.shop_sanity
        for location in self.get_locations():
            name = location.name
            local_outfit = name in outfits and shop_sanity.value in (shop_sanity.option_off, shop_sanity.option_non_outfits)
            local_merchandise = name in shop_items and shop_sanity.value in (
                shop_sanity.option_off, shop_sanity.option_shuffle, shop_sanity.option_outfits
            )
            if local_outfit or local_merchandise:
                # Keep outfit purchases in reachability logic without publishing them as AP checks.
                location.address = None
                item = self.create_item(name)
                item.code = None
                location.place_locked_item(item)

    @staticmethod
    def validate_generation_options(options):
        """Validate resolved settings without rolling a route or mutating inventory."""
        permits = options.kingdom_permits.value
        count = options.kingdoms_before_bowser.value
        inventory = options.start_inventory.value
        starting_permits = {PERMIT_WORLDS[item_id] for name, item_id in PERMIT_IDS.items()
                            if inventory.get(name)}
        if permits and not count:
            raise ValueError("Kingdom Permits requires Kingdoms Before Bowser to be at least 1.")
        if starting_permits and not permits:
            raise ValueError("Starting kingdom permits require Kingdom Permits to be enabled.")
        if count:
            if options.goal.value != options.goal.option_moon:
                raise ValueError("Kingdoms Before Bowser currently requires the Moon goal.")
            if options.counts.value:
                raise ValueError("Short routes require default moon quotas.")
        if len(starting_permits) > count:
            raise ValueError("Starting permits exceed the number of selected kingdoms.")
        for name, amount in inventory.items():
            if amount < 0:
                raise ValueError(f"start_inventory cannot request a negative count for {name}.")
            if not amount:
                continue
            if name in capture_items and not options.capture_sanity.value:
                raise ValueError(f"Starting {name} requires Capture Sanity to be enabled.")
            if amount > 1 and (name in PERMIT_IDS or name in capture_items):
                raise ValueError(f"start_inventory supports one {name}, got {amount}")
        return starting_permits

    def generate_early(self):
        if getattr(self.multiworld, "generation_is_fake", False):
            return
        starting_permits = self.validate_generation_options(self.options)
        self.kingdom_permits = bool(self.options.kingdom_permits.value)
        inventory = self.options.start_inventory.value
        if self.options.kingdoms_before_bowser.value:
            self.short_route = roll_short_route(self.random, self.options.kingdoms_before_bowser.value,
                                                starting_permits)
        if self.kingdom_permits:
            self.reachability_version = ALL_MOONS_VERSION
            first_permit = PERMIT_NAMES[self.short_route[0]]
            inventory[first_permit] = max(1, inventory.get(first_permit, 0))
        if self.options.capture_sanity.value:
            # Frog is needed in Cap before Mario can take the first wire.
            if not inventory.get("Frog"):
                inventory["Frog"] = 1
            # Linear starts can exhaust all initial checks on quota moons
            # before unlocking the rest of Lake or Luncheon. Ask AP to place
            # one copy early, allowing another player's world to host it.
            if self.short_route and not self.kingdom_permits:
                first = SHORT_KINGDOMS[self.short_route[0]]
                unlock = {"Lake": "Zipper", "Luncheon": "Lava Bubble"}.get(first)
                if unlock and not inventory.get(unlock):
                    self.multiworld.early_items[self.player][unlock] = 1

    def generate_basic(self) -> None:
        pass

    def set_rules(self):
        set_rules(self, self.options)
        if not self.short_route:
            # A different Multi-Moon of the same type must not satisfy this goal.
            target = goals_table[self.options.goal.value]
            self.multiworld.completion_condition[self.player] = (
                lambda state: state.can_reach_location(target, self.player)
            )

    def create_item(self, name: str) -> Item:
        item_id = self.item_name_to_id[name]
        classification: ItemClassification = ItemClassification.filler
        if name in filler_item_table.keys():
            classification = ItemClassification.filler
        else:
            if name == "Beat the Game" and self.options.goal == "moon":
                classification = ItemClassification.progression_skip_balancing
            elif name in outfits:
                if outfits.index(name) <= 33 or name in ("Metal Mario Cap", "Metal Mario Suit"):
                    classification = ItemClassification.progression_skip_balancing
            elif name in shop_items:
                # Until achievements implemented if possible
                # some outfits for dark and darker goals not handled correctly
                classification = ItemClassification.filler
            elif name in capture_items or name in PERMIT_IDS:
                classification = ItemClassification.progression
            elif name in moon_types:
                classification = ItemClassification.progression

        item: SMOItem

        # if classification == ItemClassification.progression_skip_balancing and name in self.item_name_groups["Cascade"]:
        #     print(name)
        item = SMOItem(name, classification, self.player, item_id)
        return item

    def create_items(self):
        pool : list = []
        # Reserve the addressed reward before sizing the pool. Regular Moon
        # keeps its ordinary AP placement at 2499. Short Moon is already locked.
        goal = goals_table[self.options.goal.value]
        if self.options.goal != self.options.goal.option_moon:
            kingdom = next(k for k, targets in multi_moons.items() if goal in targets)
            prefix = f"{kingdom} Side" if kingdom in ("Dark", "Darker") else kingdom
            self.get_location(goal).place_locked_item(self.create_item(f"{prefix} Multi-Moon"))

        # Beat the Game
        if self.options.goal > self.options.goal.option_moon:
            pool.append("Coins")

        # Beat Bowser in Cloud
        if not self.short_route and self.options.goal >= self.options.goal.option_metro:
            pool.append("Coins")

        # Additively build pool
        # moons


        locations: list = []
        for location in self.get_locations():
            if location.name == LAKE_PAINTING_CHECK or (self.short_route and location.name == "Beat the Game"):
                continue
            if location.name in outfits or location.name in shop_items:
                continue
            else:
                locations += [location.name]
        #print(locations)

        placement_counts = [
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
        ]

        revised_counts = [
            0,
            min(floor(self.moon_counts["cascade"] * self.options.extra_moons.multiplier), self.max_counts["cascade"]),
            min(floor(self.moon_counts["sand"] * self.options.extra_moons.multiplier), self.max_counts["sand"]),
            min(floor(self.moon_counts["wooded"] * self.options.extra_moons.multiplier), self.max_counts["wooded"]),
            min(floor(self.moon_counts["lake"] * self.options.extra_moons.multiplier), self.max_counts["lake"]),
            0,
            min(floor(self.moon_counts["lost"] * self.options.extra_moons.multiplier), self.max_counts["lost"]),
            min(floor(self.moon_counts["metro"] * self.options.extra_moons.multiplier), self.max_counts["metro"]),
            min(floor(self.moon_counts["seaside"] * self.options.extra_moons.multiplier), self.max_counts["seaside"]),
            min(floor(self.moon_counts["snow"] * self.options.extra_moons.multiplier), self.max_counts["snow"]),
            min(floor(self.moon_counts["luncheon"] * self.options.extra_moons.multiplier), self.max_counts["luncheon"]),
            min(floor(self.moon_counts["ruined"] * self.options.extra_moons.multiplier), self.max_counts["ruined"]),
            min(floor(self.moon_counts["bowser"] * self.options.extra_moons.multiplier), self.max_counts["bowser"]),
            0,
            0,
            0,
            0,
        ]
        if self.options.goal == self.options.goal.option_dark:
            kingdoms : list = list(range(15))
            while sum(revised_counts[0:15]) < self.moon_counts["dark"]:
                index = self.random.choice(kingdoms)
                revised_counts[index] += 1
                if revised_counts[index] == self.max_checks[world_list[index].lower()]:
                    kingdoms.remove(index)
        elif self.options.goal == self.options.goal.option_darker:
            kingdoms: list = list(range(16))
            while sum(revised_counts[0:16]) < self.moon_counts["darker"]:
                index = self.random.choice(kingdoms)
                revised_counts[index] += 1
                if revised_counts[index] == self.max_checks[world_list[index].lower()]:
                    kingdoms.remove(index)

        for location in locations:
            # found : bool = False
            for index in range(len(world_list)):
                if location in full_moon_locations_list[index]:
                    if (placement_counts[index] < revised_counts[index]
                        or (world_list[index] in story_moons and location in story_moons[world_list[index]])
                        or (index < 14 and world_list[index] in multi_moons and location in multi_moons[world_list[index]])):
                        # found = True
                        item: str = world_list[index]
                        place : bool = False

                        if "Dark" in item:
                            item += " Side"
                        # Multi
                        if world_list[index] in multi_moons and location in multi_moons[world_list[index]]:
                            item += " Multi-Moon"
                            # Prevent placement of duplicate goal Multi-Moon
                            if location == goals_table[self.options.goal.value]:
                                break
                            place = not self.options.story >= 2
                        elif world_list[index] in story_moons and location in story_moons[world_list[index]]:
                            item += " Story Moon"
                            place = not (self.options.story == 1 or self.options.story == 3)
                        else:
                            if world_list[index] == "Mushroom":
                                item = "Power Star"
                            else:
                                item += " Power Moon"

                        placement_counts[index] += 3 if "Multi" in item else 1

                        if place:
                            self.get_location(location).place_locked_item(self.create_item(item))
                            break
                    else:
                        item: str = "Coins"
                        #print(location)

                    pool.append(item)
                    break
            # if not found:
            #     print(location)
        for index in range(len(world_list)):
            while placement_counts[index] > revised_counts[index]:
                if world_list[index] + " Power Moon" in pool:
                    pool.remove(world_list[index] + " Power Moon")
                    placement_counts[index] -= 1
                    pool.append("Coins")
                else:
                    break

        locations : list = []

        for location in self.get_locations():
            if not location.is_event and (location.name in outfits or location.name in shop_items):
                locations += [location.name]

        # shops
        item_names : list = []
        # Outfits
        for location in outfits:
            if location in locations:
                if self.options.shop_sanity == "outfits" or self.options.shop_sanity == "all":
                    pool.append(location)
                elif self.options.shop_sanity == "shuffle":
                    item_names.append(location)
                else:
                    self.get_location(location).place_locked_item(self.create_item(location))

        # Souvenirs and stickers
        for location in shop_items:
            if location in locations:
                if self.options.shop_sanity == "non_outfits" or self.options.shop_sanity == "all":
                    pool.append(location)
                else:
                    self.get_location(location).place_locked_item(self.create_item(location))

        # Shuffle destinations and rewards independently. Only active outfit
        # locations participate. Access to these shops depends on regions and
        # moons, not on the outfit placed in the slot.
        if self.options.shop_sanity == "shuffle":
            rewards = item_names.copy()
            self.random.shuffle(rewards)
            for name, reward in zip(item_names, rewards):
                self.get_location(name).place_locked_item(self.create_item(reward))

        if self.options.capture_sanity.value:
            active = {location.name for location in self.get_locations()}
            captures = active.intersection(capture_items)
            # An active check can need an unlock from an omitted kingdom or a later goal.
            for name, requirements in capture_location_requirements(self.options, self.reachability_version):
                if name in active:
                    captures.update(CaptureRule(self.player, *requirements).item_names())
            if self.short_route:
                for region in self.multiworld.get_regions(self.player):
                    for entrance in region.exits:
                        if isinstance(entrance.access_rule, CaptureRule):
                            captures.update(entrance.access_rule.item_names())
            inventory = self.options.start_inventory.value
            # AP draws early placements from this pool. Only a precollected
            # unlock replaces its shuffled copy.
            pool.extend(name for name in capture_items
                        if name in captures and not inventory.get(name))

        if self.kingdom_permits:
            inventory = self.options.start_inventory.value
            pool.extend(PERMIT_NAMES[world_id] for world_id in self.short_route
                        if not inventory.get(PERMIT_NAMES[world_id]))

        # Remove start_inventory items from pool
        for start_item, count in self.options.start_inventory.value.items():
            if start_item in PERMIT_IDS or (self.options.capture_sanity.value and start_item in capture_items):
                continue
            available = pool.count(start_item)
            if count > available:
                raise ValueError(f"start_inventory requests {count} x {start_item}, but only {available} "
                                 "can be removed with these kingdom, story and shop settings")
            for _ in range(count):
                pool.remove(start_item)

        #print(len(pool), len(list(self.multiworld.get_unfilled_locations(self.player))))
        if len(pool) < len(list(self.multiworld.get_unfilled_locations(self.player))):
            while len(pool) < len(list(self.multiworld.get_unfilled_locations(self.player))):
                pool.append("Coins")
        else:
            while len(pool) > len(list(self.multiworld.get_unfilled_locations(self.player))):
                pool.remove("Coins")


        for i in pool:
            self.multiworld.itempool += [self.create_item(i)]
        # Check the generated plus precollected inventory against the same native
        # tables used by the connector, before AP starts placement.
        from .Connector.Player import SMOPlayer
        replay = SMOPlayer()
        grants = set()
        locked = [loc.item for loc in self.get_locations() if loc.item]
        starts = self.multiworld.precollected_items[self.player]
        for name in pool + [item.name for item in (*locked, *starts)]:
            if name in moon_types:
                native_id = replay.get_next_moon(moon_types[name])
                if native_id < 0 or native_id in grants:
                    raise ValueError(f"Invalid or duplicate native grant for {name}")
                grants.add(native_id)

        # Reset placed counts so multi worlds support more than one SMO instance
        for key in self.placed_counts.keys():
            self.placed_counts[key] = 0


    def randomize_moon_amounts(self):
        """ Randomizes the moon requirements for progressing to each kingdom."""
        if self.options.counts == 1:
            for key in self.moon_counts.keys():
                if key != "dark" and key != "darker":
                    self.moon_counts[key] = 1
            kingdoms = list(self.moon_counts.keys())
            kingdoms.remove("dark")
            kingdoms.remove("darker")
            count = 0
            for kingdom in kingdoms:
                count += self.moon_counts[kingdom]
            while count != 124 and len(kingdoms) > 0:
                selected = self.random.choice(kingdoms)
                self.moon_counts[selected] += 1
                count += 1
                if self.moon_counts[selected] == self.max_counts[selected]:
                    kingdoms.remove(selected)
        elif self.options.counts == 2:
            for key in self.moon_counts.keys():
                if key != "dark" and key != "darker":
                    self.moon_counts[key] = 1
            self.moon_counts["ruined"] = 3
            kingdoms = list(self.moon_counts.keys())
            kingdoms.remove("dark")
            kingdoms.remove("darker")
            kingdoms.remove("ruined")
            count = 3
            for kingdom in kingdoms:
                count += self.moon_counts[kingdom]
            while count != 124:
                selected = self.random.choice(kingdoms)
                self.moon_counts[selected] += 1
                count += 1
                if self.moon_counts[selected] == self.max_counts[selected]:
                    kingdoms.remove(selected)
        elif self.options.counts == 3:
            for key in self.moon_counts.keys():
                self.moon_counts[key] = self.random.randint(int(self.moon_counts[key] * 0.8), int(self.moon_counts[key] * 1.25))

        elif self.options.counts == 4:
            for key in self.moon_counts.keys():
                self.moon_counts[key] = self.random.randint(int(self.moon_counts[key] * 1.0), int(self.moon_counts[key] * 2.0))
        if self.moon_counts["dark"] > self.moon_counts["darker"]:
            temp = self.moon_counts["darker"]
            self.moon_counts["darker"] = self.moon_counts["dark"]
            self.moon_counts["dark"] = temp
        for key in self.moon_counts.keys():
            if self.moon_counts[key] > self.max_counts[key]:
                self.moon_counts[key] = self.max_counts[key]
        if self.options.counts == 1 or self.options.counts == 2:
            kingdoms = list(self.moon_counts.keys())
            kingdoms.remove("dark")
            kingdoms.remove("darker")
            count = 0
            for kingdom in kingdoms:
                count += self.moon_counts[kingdom]
            if count != 124:
                raise Exception("Moon count exception! Moons required to beat the game is not 124, was " + str(count))
        # Change all outfit moon requirements to a proportion based on random Dark Side count
        # for key in self.outfit_moon_counts.keys():
        #     self.outfit_moon_counts[key] = int(self.outfit_moon_counts[key] * (self.moon_counts["dark"]/250))
            # if self.outfit_moon_counts[key] > self.moon_counts["dark"]:
            #     self.outfit_moon_counts[key] = self.moon_counts["dark"] - 1

    def post_fill(self) -> None:
        # Balancing moves item objects between hosts after this hook. Preserve
        # the amount on the item without mutating the canonical AP name.
        for location in self.multiworld.get_locations():
            item = location.item
            if item and item.player == self.player and item.name == "Coins":
                roll = self.random.randrange(100)
                for upper, lo, hi in ((44, 50, 100), (74, 101, 250), (89, 251, 500),
                                      (96, 501, 750), (100, 751, 1000)):
                    if roll < upper:
                        item.coin_amount = self.random.randint(lo, hi)
                        break

    def finalize_multiworld(self) -> None:
        # AP 0.6.8 calls this after progression balancing, before generating slot data.
        self.coin_values = {host: {} for host in self.multiworld.player_ids}
        for location in self.multiworld.get_locations():
            item = location.item
            if item and item.player == self.player and item.name == "Coins":
                self.coin_values[location.player][location.address] = item.coin_amount

        def display_name(item):
            if item.game == self.game and item.name == "Coins":
                return f"{item.coin_amount} Coins"
            return item.name.replace("_", " ")

        self.shine_replace_data = {world_id: {} for world_id in range(len(location_hint_list))}
        self.shine_items = {world_id: [] for world_id in range(len(location_hint_list))}
        self.shine_colors = {}

        for location in self.multiworld.get_locations(self.player):
            ap_id = self.location_name_to_id[location.name]
            native_ids = LAKE_PAINTING_MOONS if ap_id == LAKE_PAINTING_ID else (ap_id,)
            item_name = display_name(location.item)
            for world_id in range(len(location_hint_list)):
                if any(native_id in location_hint_list[world_id] for native_id in native_ids):
                    if item_name not in self.shine_items[world_id]:
                        self.shine_items[world_id].append(item_name)

        # Sort shine item lists
        for world_id in range(len(location_hint_list)):
            self.shine_items[world_id] = sorted(self.shine_items[world_id])

        for world_id, hints in enumerate(location_hint_list):
            # Entries at 98/99 are intentionally sparse. Older readers use len()
            # to determine the highest index, so also transmit each empty slot.
            table = self.shine_replace_data[world_id]
            for hint_id in range(max(hints.values(), default=-1) + 1):
                table[hint_id] = [-1, 255]
            for key, hint_id in hints.items():
                loc_name = (LAKE_PAINTING_CHECK if self.lake_painting and key in LAKE_PAINTING_MOONS
                            else self.location_id_to_name[key])
                if loc_name in self.multiworld.regions.location_cache[self.player]:
                    location = self.get_location(loc_name)
                    table[hint_id] = [-1, self.shine_items[world_id].index(display_name(location.item))]

        match self.options.colors.value:
            case self.options.colors.option_off:
                self.color_list = [0, 0, 5, 7, 2, 0, 0, 1, 4, 8, 6, 0, 3, 9, -1, 9, 9, 27]
                for location in self.get_locations():
                    for kingdom in range(17):
                        if location.name in full_moon_locations_list[kingdom]:
                            self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[kingdom]

            case self.options.colors.option_kingdom_random:
                colors = list(range(30))
                for i in range(17):
                    self.color_list.append(colors.pop(self.random.randint(0, len(colors) - 1)))
                for location in self.get_locations():
                    for kingdom in range(17):
                        if location.name in full_moon_locations_list[kingdom]:
                            self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[kingdom]

            case self.options.colors.option_item:
                self.color_list = [0, 15, 5, 2, 7, 11, 14, 1, 8, 4, 6, 13, 17, 9, -1, 9, 9, 10, 12, 16, 18, 19]
                for location in self.get_locations():
                    for kingdom in range(17):
                        if self.location_name_to_id[location.name] < 1168:
                            if location.item.game == self.game:
                                if location.item.name in capture_items:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[18]
                                elif location.item.name in stickers or location.item.name in souvenirs:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[19]
                                elif location.item.name in outfits:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[20]
                                elif world_list[kingdom] in location.item.name:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[kingdom]
                                    break

                            else:
                                self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[21]
                                break

            case self.options.colors.option_classification:
                pass

            case self.options.colors.option_item_random:
                colors = list(range(30))
                for i in range(22):
                    self.color_list.append(colors.pop(self.random.randint(0, len(colors) - 1)))
                for location in self.get_locations():
                    for kingdom in range(17):
                        if self.location_name_to_id[location.name] < 1168:
                            if location.item.game == self.game:
                                if location.item.name in capture_items:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[18]
                                elif location.item.name in stickers or location.item.name in souvenirs:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[19]
                                elif location.item.name in outfits:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[20]
                                elif world_list[kingdom] in location.item.name:
                                    self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[
                                        kingdom]
                                    break

                            else:
                                self.shine_colors[self.location_name_to_id[location.name]] = self.color_list[21]
                                break

            case self.options.colors.option_classification_random:
                pass

            case self.options.colors.option_chaos:
                for location in self.get_locations():
                    if self.location_name_to_id[location.name] < 1168:
                        self.shine_colors[self.location_name_to_id[location.name]] = self.random.randint(0,30)

        self.shop_replace_data = {category: {} for category in ("caps", "clothes", "stickers", "souvenirs", "moons")}
        self.shop_games = []
        self.shop_players = []
        self.shop_ap_items = []
        for location in self.multiworld.get_locations(self.player):
            if location.name in shop_items or location.name in outfits or "Shopping" in location.name:
                if not self.multiworld.get_player_name(location.item.player) in self.shop_players:
                    self.shop_players.append(self.multiworld.get_player_name(location.item.player))
                if display_name(location.item) not in self.shop_ap_items:
                    self.shop_ap_items.append(display_name(location.item))
                if not location.item.game in self.shop_games:
                    self.shop_games.append(location.item.game.replace("_", " "))
        self.shop_games = sorted(self.shop_games)
        self.shop_players = sorted(self.shop_players)
        self.shop_ap_items = sorted(self.shop_ap_items)
        for location in self.multiworld.get_locations(self.player):
                if self.location_name_to_id[location.name] < 2582 :
                    if "Shopping" in location.name:
                        self.shop_replace_data["moons"][self.location_name_to_id[location.name]] = [self.shop_games.index(location.item.game.replace("_", " ")),
                        self.shop_players.index(self.multiworld.get_player_name(location.item.player)),
                        self.shop_ap_items.index(display_name(location.item)), location.item.classification.value]
                    else:
                        if 2539 > self.location_name_to_id[location.name] > 2500 or 2582 > self.location_name_to_id[location.name] > 2576:
                            self.shop_replace_data["caps"][self.location_name_to_id[location.name]] = [self.shop_games.index(location.item.game.replace("_", " ")),
                            self.shop_players.index(self.multiworld.get_player_name(location.item.player)),
                            self.shop_ap_items.index( display_name(location.item)), location.item.classification.value]
                        if self.location_name_to_id[location.name] > 2538:
                            self.shop_replace_data["clothes"][self.location_name_to_id[location.name]] = [self.shop_games.index(location.item.game.replace("_", " ")),
                            self.shop_players.index(self.multiworld.get_player_name(location.item.player)),
                            self.shop_ap_items.index(display_name(location.item)), location.item.classification.value]
                if location.name in stickers:
                    self.shop_replace_data["stickers"][self.location_name_to_id[location.name]] = [self.shop_games.index(location.item.game.replace("_", " ")),
                    self.shop_players.index(self.multiworld.get_player_name(location.item.player)),
                    self.shop_ap_items.index(display_name(location.item)), location.item.classification.value]
                if location.name in souvenirs:
                    self.shop_replace_data["souvenirs"][self.location_name_to_id[location.name]] = [self.shop_games.index(location.item.game.replace("_", " ")),
                    self.shop_players.index(self.multiworld.get_player_name(location.item.player)),
                    self.shop_ap_items.index(display_name(location.item)), location.item.classification.value]

    def write_spoiler_header(self, spoiler_handle: TextIO) -> None:
        if self.kingdom_permits:
            names = [SHORT_KINGDOMS[world_id] for world_id in self.short_route]
            spoiler_handle.write(f"{'First Kingdom Permit:':33}{names[0]}\n")
            spoiler_handle.write(f"{'Selected Kingdoms:':33}{', '.join(names)}\n")
            spoiler_handle.write(f"{'Pooled Moons to Bowser:':33}{permit_bowser_quota(self.short_route, self.moon_counts)}\n")
        elif self.short_route:
            names = ["Cap", *(SHORT_KINGDOMS[i] for i in self.short_route), "Bowser", "Moon"]
            spoiler_handle.write(f"{'Short Kingdom Path:':33}{' -> '.join(names)}\n")
        if self.early_kingdom_order:
            names = ["Cap", *(EARLY_KINGDOMS[i] for i in self.early_kingdom_order), "Wooded"]
            spoiler_handle.write(f"{'Early Kingdom Path:':33}{' -> '.join(names)}\n")
        if self.options.counts > 0:
            text = f"{'Moon Requirements:':33}"
            for key in self.moon_counts.keys():
                if world_list.index(key.capitalize()) <= self.options.goal:
                    text += f"\n{'':33}{(key.capitalize() + (' Kingdom: ' if world_list.index(key.capitalize()) < self.options.goal.option_dark else ' Side: '))}{str(self.moon_counts[key])}"
            spoiler_handle.write(text)

    def generate_output(self, output_directory: str):
        pass
        # if self.options.colors.value or self.options.counts.value > 0 or self.options.shop_sanity.value > 0:
        #     out_base = output_path(output_directory, self.multiworld.get_out_file_name_base(self.player))
        #     patch = SMOProcedurePatch(player=self.player, player_name=self.multiworld.get_player_name(self.player))
        #     write_patch(self, patch)
        #     patch.write(os.path.join(output_directory, f"{out_base}{patch.patch_file_ending}"))

    def interpret_slot_data(self, slot_data: dict[str, any]) -> dict[str, any]:
        """Parse slot data for Universal Tracker to properly validate logic and track progression."""
        relevant_data = {}
        
        # Parse moon count requirements for each kingdom
        relevant_data["MoonCounts"] = slot_data["counts"]
        version = slot_data.get("reachability_version", 1)
        if type(version) is not int or version not in (1, 2, 3, ALL_MOONS_VERSION):
            raise ValueError(f"Unsupported Odyssey reachability version: {version!r}")
        relevant_data["reachability_version"] = version
        relevant_data["EarlyKingdomOrder"] = validate_order(slot_data.get(SLOT_KEY, ()))
        relevant_data["ShortKingdomRoute"] = validate_short_route(slot_data.get(SHORT_KEY, ()))
        relevant_data[PERMIT_KEY] = slot_data.get(PERMIT_KEY) is True
        relevant_data[LAKE_PAINTING_SLOT_KEY] = slot_data.get(LAKE_PAINTING_SLOT_KEY) is True
        if relevant_data[PERMIT_KEY] and not relevant_data["ShortKingdomRoute"]:
            raise ValueError("Kingdom Permits has no selected kingdoms in slot data.")
        if relevant_data["ShortKingdomRoute"] and relevant_data["EarlyKingdomOrder"]:
            raise ValueError("Conflicting kingdom routes in slot data.")
        
        # Parse game options
        relevant_data["Goal"] = slot_data["goal"]
        relevant_data["Colors"] = slot_data["colors"]
        relevant_data["CaptureSanity"] = slot_data["capture_sanity"]
        relevant_data["ShopSanity"] = slot_data.get("shop_sanity")
        
        # Parse shine data structures (for hint system)
        relevant_data["ShineItems"] = slot_data["shine_items"]
        relevant_data["ShineReplaceData"] = slot_data["shine_replace_data"]
        relevant_data["ShineColors"] = slot_data["shine_colors"]
        
        # Parse shop data structures
        relevant_data["ShopGames"] = slot_data["shop_games"]
        relevant_data["ShopPlayers"] = slot_data["shop_players"]
        relevant_data["ShopAPItems"] = slot_data["shop_ap_items"]
        relevant_data["ShopReplaceData"] = slot_data["shop_replace_data"]
        
        # Parse coin values
        relevant_data["CoinValues"] = slot_data["coin_values"]
        
        return relevant_data


