from worlds.generic.Rules import add_rule, set_rule as apply_rule
from .Options import SMOOptions
from .Logic import total_moons, count_moons


class CaptureRule:
    """A gate and the capture unlocks it can use."""

    def __init__(self, player, *groups):
        self.player = player
        self.groups = tuple((group,) if isinstance(group, str) else group for group in groups)

    def __call__(self, state):
        return all(state.has_any(group, self.player) for group in self.groups)

    def item_names(self):
        return {name for group in self.groups for name in group}


# The standard cavern route uses Sherm to open the pylon's cage, then
# Hammer Bro and Tropical Wiggler to cross the moving platforms.
MOON_TO_BANZAI_BILL = ("Parabones", "Sherm", "Spark Pylon", "Hammer Bro", "Tropical Wiggler")
MOON_CAVERN_TRAVEL = (*MOON_TO_BANZAI_BILL, "Banzai Bill")
MOON_WEDDING_ACCESS = (*MOON_CAVERN_TRAVEL, "Chargin' Chuck", "Broode's Chain Chomp")
LUNCHEON_VOLCANO_ACCESS = ("Lava Bubble", "Volbonan", "Meat")


def set_rules(self, options : SMOOptions) -> None:
    """ Sets the placement rules for Super Mario Odyssey.
        Args:
            self: SMOWorld object for this player's world.
            options: The options from this player's yaml.
    """

    active = {loc.name: loc for loc in self.get_locations()} if self.short_route else None

    def set_location_rule(name, rule):
        if active is None:
            apply_rule(self.multiworld.get_location(name, self.player), rule)
        elif name in active:
            apply_rule(active[name], rule)

    # Prevents a softlock in Bowser from not having this moon in the moon list
    #self.multiworld.get_location("Big Broodal Battle" , self.player).place_locked_item(self.create_item("Bowser's Story Moon"))


    # Cascade Story Progress
    # set_rule(self.multiworld.get_location("Multi Moon Atop the Falls", self.player), lambda state: state.has("Cascade Story Moon", self.player))

    # if options.goal >= 4:
    #     # Sand Story Progress
    #     set_rule(self.multiworld.get_location("Moon Shards in the Sand", self.player), lambda state: state.has("Sand Story Moon", self.player))
    #     set_rule(self.multiworld.get_location("Showdown on the Inverted Pyramid", self.player), lambda state: state.has("Sand Story Moon", self.player))
    #
    # if options.goal > 5:
    #     # Wooded Story Progress
    #     set_rule(self.multiworld.get_location("Flower Thieves of Sky Garden", self.player), lambda state: state.has("Wooded Story Moon", self.player))
    #     set_rule(self.multiworld.get_location("Path to the Secret Flower Field", self.player), lambda state: state.count("Wooded Story Moon", self.player) >= 1)
    #     set_rule(self.multiworld.get_location("Defend the Secret Flower Field!", self.player), lambda state: state.count("Wooded Story Moon", self.player) >= 2)
    #
    # if options.goal >= 9:
    #     # Metro Story Progress
    #     set_rule(self.multiworld.get_location("Powering Up the Station", self.player), lambda state: state.count("Metro Story Moon", self.player) >= 4)
    #     set_rule(self.multiworld.get_location("A Traditional Festival!", self.player), lambda state: state.count("Metro Story Moon", self.player) >= 5)
    #
    # if options.goal >= 12:
    #     # Seaside Story Progress
    #     # set_rule(self.multiworld.get_location("The Glass Is Half Full!", self.player), lambda state: state.has("Seaside Story Moon", self.player) and
    #     #     state.has("Seaside Story Moon", self.player) and state.has("Seaside Story Moon", self.player) and state.has("Seaside Story Moon", self.player))
    #     #
    #     # # Snow Story Progress
    #     # set_rule(self.multiworld.get_location("The Bound Bowl Grand Prix", self.player), lambda state: state.has("Snow Story Moon", self.player) and
    #     #     state.has("Snow Story Moon", self.player) and state.has("Snow Story Moon", self.player) and state.has("Snow Story Moon", self.player))
    #
    #     # Luncheon Story Progress
    #     set_rule(self.multiworld.get_location("Under the Cheese Rocks", self.player), lambda state: state.has("Luncheon Story Moon", self.player))
    #     set_rule(self.multiworld.get_location("Big Pot on the Volcano: Dive In!", self.player), lambda state: state.count("Luncheon Story Moon", self.player) >= 2)
    #     set_rule(self.multiworld.get_location("Cookatiel Showdown!", self.player), lambda state: state.count("Luncheon Story Moon", self.player) >= 3)
    #
    # if options.goal >= 15:
    #     # Bowser Story Progress
    #     set_rule(self.multiworld.get_location("Smart Bombing", self.player), lambda state: state.has("Bowser Story Moon", self.player))
    #     set_rule(self.multiworld.get_location("Big Broodal Battle", self.player), lambda state: state.count("Bowser Story Moon", self.player) >= 2)
    #     set_rule(self.multiworld.get_location("Showdown at Bowser's Castle", self.player), lambda state: state.count("Bowser Story Moon", self.player) >= 3)


    # Outfit Moons
    if self.options.goal > self.options.goal.option_lake:
        set_location_rule("Mechanic Cap",
                 lambda state: state.has("Mechanic Cap", self.player) or
                (count_moons(self, state, "Lake", self.player) >= self.moon_counts["lake"] and
                count_moons(self, state, "Wooded", self.player) >= self.moon_counts["wooded"]))
        set_location_rule("Mechanic Outfit",
                 lambda state: state.has("Mechanic Outfit", self.player) or
                (count_moons(self, state, "Lake", self.player) >= self.moon_counts["lake"] and
                count_moons(self, state, "Wooded", self.player) >= self.moon_counts["wooded"]))
        set_location_rule("Fashionable Cap",
                 lambda state: state.has("Fashionable Cap", self.player) or
                (count_moons(self, state, "Lake", self.player) >= self.moon_counts["lake"] and
                count_moons(self, state, "Wooded", self.player) >= self.moon_counts["wooded"]))
        set_location_rule("Fashionable Outfit",
                 lambda state: state.has("Fashionable Outfit", self.player) or
                (count_moons(self, state, "Lake", self.player) >= self.moon_counts["lake"] and
                count_moons(self, state, "Wooded", self.player) >= self.moon_counts["wooded"]))

    if self.options.goal > self.options.goal.option_metro:
        set_location_rule("Pirate Hat",
             lambda state: state.has("Pirate Hat", self.player) or
            (count_moons(self, state, "Seaside", self.player) >= self.moon_counts["seaside"] and
            count_moons(self, state, "Snow", self.player) >= self.moon_counts["snow"]))
        set_location_rule("Pirate Outfit",
                 lambda state: state.has("Pirate Outfit", self.player) or
                (count_moons(self, state, "Seaside", self.player) >= self.moon_counts["seaside"] and
                count_moons(self, state, "Snow", self.player) >= self.moon_counts["snow"]))
        # set_rule(self.multiworld.get_location("Clown Hat", self.player),
        #          lambda state: state.has("Clown Hat", self.player) or
        #         (count_moons(self, state, "Snow", self.player) and
        #         count_moons(self, state, "", self.player)))
        # set_rule(self.multiworld.get_location("Clown Suit", self.player),
        #          lambda state: state.has("Clown Suit", self.player) or
        #         (count_moons(self, state, "", self.player) and
        #         count_moons(self, state, "", self.player)))
        # set_rule(self.multiworld.get_location("", self.player),
        #          lambda state: state.has("", self.player) or
        #         (count_moons(self, state, "", self.player) and
        #         count_moons(self, state, "", self.player)))


    if self.options.goal > self.options.goal.option_moon:
        set_location_rule("Cascade Kingdom - Caveman Cave-Fan",
                 lambda state: state.has("Caveman Headwear", self.player) and state.has("Caveman Outfit", self.player))
        set_location_rule("Lake Kingdom - That Trendy “Pirate” Look",
                 lambda state: state.has("Pirate Hat", self.player) and state.has("Pirate Outfit", self.player))
        set_location_rule("Lake Kingdom - Space Is “In” Right Now",
                 lambda state: state.has("Space Helmet", self.player) and state.has("Space Suit", self.player))
        set_location_rule("Lake Kingdom - That “Old West” Style",
                 lambda state: state.has("Cowboy Hat", self.player) and state.has("Cowboy Outfit", self.player))
        set_location_rule("Luncheon Kingdom - Mechanic: Repairs Complete!",
                 lambda state: state.has("Mechanic Cap", self.player) and state.has("Mechanic Outfit", self.player))
        set_location_rule("Moon Kingdom - Doctor in the House",
                 lambda state: state.has("Doctor Headwear", self.player) and state.has("Doctor Outfit", self.player))
        set_location_rule("Mushroom Kingdom - Totally Classic",
                 lambda state: (state.has("Mario 64 Cap", self.player) and state.has("Mario 64 Suit", self.player)) or (
                             state.has("Metal Mario Cap", self.player) and state.has("Metal Mario Clothes", self.player)))
        set_location_rule("Mushroom Kingdom - Courtyard Chest Trap",
                 lambda state: (state.has("Mario 64 Cap", self.player) and state.has("Mario 64 Suit", self.player)) or (
                             state.has("Metal Mario Cap", self.player) and state.has("Metal Mario Clothes", self.player)))
        set_location_rule("Metro Kingdom - Surprise Clown!",
                 lambda state: state.has("Clown Hat", self.player) and state.has("Clown Suit", self.player))

    # if options.goal > 15 or (options.shops != 0 and options.shops != 3):
    set_location_rule("Sand Kingdom - Dancing with New Friends", lambda state: (state.has("Sombrero", self.player) and state.has("Poncho", self.player)) or state.has("Skeleton Suit", self.player))
    if self.options.goal > self.options.goal.option_lake:
        set_location_rule("Lake Kingdom - I Feel Underdressed", lambda state: (state.has(
            "Swim Goggles", self.player) and state.has("Swimwear", self.player)) or state.has("Boxer Shorts",
                                                                                                      self.player))
        set_location_rule("Wooded Kingdom - Exploring for Treasure",
                 lambda state: state.has("Explorer Hat", self.player) and state.has("Explorer Outfit", self.player))


    if self.options.goal > self.options.goal.option_metro:
        set_location_rule("Metro Kingdom - Rewiring the Neighborhood",
                 lambda state: state.has("Builder Helmet", self.player) and state.has("Builder Outfit", self.player))
        set_location_rule("Seaside Kingdom - A Relaxing Dance",
                 lambda state: state.has("Resort Hat", self.player) and state.has("Resort Outfit", self.player))
        set_location_rule("Snow Kingdom - Moon Shards in the Cold Room",
                 lambda state: state.has("Snow Hood", self.player) and state.has("Snow Suit", self.player))
        set_location_rule("Snow Kingdom - Slip Behind the Ice",
                 lambda state: state.has("Snow Hood", self.player) and state.has("Snow Suit", self.player))
        set_location_rule("Snow Kingdom - I'm Not Cold!",
                 lambda state: state.has("Boxer Shorts", self.player))

    if self.options.goal > self.options.goal.option_metro:
        set_location_rule("Luncheon Kingdom - A Strong Simmer",
                 lambda state: state.has("Chef Hat", self.player) and state.has("Chef Suit", self.player))
        set_location_rule("Luncheon Kingdom - An Extreme Simmer",
                 lambda state: state.has("Chef Hat", self.player) and state.has("Chef Suit", self.player))

    if self.options.goal > self.options.goal.option_luncheon:
        set_location_rule("Bowser Kingdom - Scene of Crossing the Poison Swamp",
                 lambda state: state.has("Samurai Helmet", self.player) and state.has("Samurai Armor", self.player))
        set_location_rule("Bowser Kingdom - Taking Notes: In the Folding Screen",
                 lambda state: state.has("Samurai Helmet", self.player) and state.has("Samurai Armor", self.player))

    # Post Game Outfits
    if self.options.goal > self.options.goal.option_moon:
        for outfit in self.outfit_moon_counts.keys():
            if self.options.goal > self.options.goal.option_dark:
                if self.outfit_moon_counts[outfit] < self.moon_counts["dark"]:
                    set_location_rule(outfit,
                         lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
                             outfit] or state.has(outfit, self.player))
            elif self.options.goal > self.options.goal.option_darker:
                if self.outfit_moon_counts[outfit] < self.moon_counts["darker"]:
                    set_location_rule(outfit,
                             lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
                                 outfit] or state.has(outfit, self.player))

        # set_rule(self.multiworld.get_location("Luigi Cap", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Luigi Cap"] or state.has("Luigi Cap", self.player))
        # set_rule(self.multiworld.get_location("Luigi Suit", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Luigi Suit"] or state.has("Luigi Suit", self.player))
        # set_rule(self.multiworld.get_location("Doctor Headwear", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Doctor Headwear"] or state.has("Doctor Headwear", self.player))
        # set_rule(self.multiworld.get_location("Doctor Outfit", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Doctor Outfit"] or state.has("Doctor Outfit", self.player))
        # set_rule(self.multiworld.get_location("Waluigi Cap", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Waluigi Cap"] or state.has("Waluigi Cap", self.player))
        # set_rule(self.multiworld.get_location("Waluigi Suit", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Waluigi Suit"] or state.has("Waluigi Suit", self.player))
        # set_rule(self.multiworld.get_location("Diddy Kong Hat", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Diddy Kong Hat"] or state.has("Diddy Kong Hat", self.player))
        # set_rule(self.multiworld.get_location("Diddy Kong Suit", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Diddy Kong Suit"] or state.has("Diddy Kong Suit", self.player))
        # set_rule(self.multiworld.get_location("Wario Cap", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Wario Cap"] or state.has("Wario Cap", self.player))
        # set_rule(self.multiworld.get_location("Wario Suit", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Wario Suit"] or state.has("Wario Suit", self.player))
        # set_rule(self.multiworld.get_location("Hakama", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Hakama"] or state.has("Hakama", self.player))
        # set_rule(self.multiworld.get_location("Bowser's Top Hat", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Bowser's Top Hat"] or state.has("Bowser's Top Hat", self.player))
        # set_rule(self.multiworld.get_location("Bowser's Tuxedo", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Bowser's Tuxedo"] or state.has("Bowser's Tuxedo", self.player))
        # set_rule(self.multiworld.get_location("Bridal Veil", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Bridal Veil"] or state.has("Bridal Veil", self.player))
        # set_rule(self.multiworld.get_location("Bridal Gown", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Bridal Gown"] or state.has("Bridal Gown", self.player))
        # set_rule(self.multiworld.get_location("Gold Mario Cap", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Gold Mario Cap"] or state.has("Gold Mario Cap", self.player))
        # set_rule(self.multiworld.get_location("Gold Mario Suit", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Gold Mario Suit"] or state.has("Gold Mario Suit", self.player))
        # set_rule(self.multiworld.get_location("Metal Mario Cap", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Metal Mario Cap"] or state.has("Metal Mario Cap", self.player))
        # set_rule(self.multiworld.get_location("Metal Mario Suit", self.player),
        #          lambda state: total_moons(self, state, self.player) >= self.outfit_moon_counts[
        #              "Metal Mario Suit"] or state.has("Metal Mario Suit", self.player))

    # # Completion State
    # if options.goal == "sand":
    #     self.multiworld.completion_condition[self.player] = lambda state: state.count("Sand Multi-Moon", self.player) >= 2
    # if options.goal == "lake":
    #     self.multiworld.completion_condition[self.player] = lambda state: state.has("Lake Multi-Moon", self.player)
    # if options.goal == "metro":
    #     self.multiworld.completion_condition[self.player] = lambda state: state.count("Metro Multi-Moon", self.player) >= 2
    # if options.goal == "luncheon":
    #     self.multiworld.completion_condition[self.player] = lambda state: state.count("Luncheon Multi-Moon", self.player) >= 2
    # if options.goal == "moon":
    #     self.multiworld.completion_condition[self.player] = lambda state: state.has("Beat the Game", self.player)
    #     self.multiworld.get_location("Beat the Game", self.player).place_locked_item(self.create_item("Beat the Game"))
    # if options.goal == "dark":
    #     self.multiworld.completion_condition[self.player] = lambda state: state.has("Dark Side Multi-Moon", self.player)
    # if options.goal == "darker":
    #     self.multiworld.completion_condition[self.player] = lambda state: state.has("Darker Side Multi-Moon", self.player)

    # Place Goal moon at location
    if options.goal == "sand":
        self.multiworld.get_location("Sand Kingdom - The Hole in the Desert", self.player).place_locked_item(
            self.create_item("Sand Multi-Moon"))
    if options.goal == "lake":
        self.multiworld.get_location("Lake Kingdom - Broodals Over the Lake", self.player).place_locked_item(
            self.create_item("Lake Multi-Moon"))
    if options.goal == "metro":
        self.multiworld.get_location("Metro Kingdom - A Traditional Festival!", self.player).place_locked_item(
            self.create_item("Metro Multi-Moon"))
    if options.goal == "luncheon":
        self.multiworld.get_location("Luncheon Kingdom - Cookatiel Showdown!", self.player).place_locked_item(
            self.create_item("Luncheon Multi-Moon"))
    if options.goal == "dark":
        self.multiworld.get_location("Dark Side - Arrival at Rabbit Ridge!", self.player).place_locked_item(
            self.create_item("Dark Side Multi-Moon"))
    if options.goal == "darker":
        self.multiworld.get_location("Darker Side - A Long Journey's End!", self.player).place_locked_item(self.create_item("Darker Side Multi-Moon"))


    if options.capture_sanity.value:
        locations = active if active is not None else {loc.name: loc for loc in self.get_locations()}
        for name, captures in capture_location_requirements(options):
            if name in locations:
                add_rule(locations[name], CaptureRule(self.player, *captures))


def capture_location_requirements(options: SMOOptions):
    if not options.capture_sanity.value:
        return

    # Cascade Story
    yield "Cascade Kingdom - Our First Power Moon", ("Chain Chomp",)
    yield "Cascade Kingdom - Multi Moon Atop the Falls", (("Big Chain Chomp", "T-Rex"), "Broode's Chain Chomp")
    yield "Broode's Chain Chomp", (("Big Chain Chomp", "T-Rex"),)

    # Sand Story
    yield "Sand Kingdom - The Hole in the Desert", ("Bullet Bill", "Knucklotec's Fist")
    yield "Knucklotec's Fist", ("Bullet Bill",)

    if options.goal > options.goal.option_lake:

        # Wooded Story
        yield "Wooded Kingdom - Road to Sky Garden", ("Uproot",)
        yield "Wooded Kingdom - Path to the Secret Flower Field", ("Sherm",)
        yield "Wooded Kingdom - Defend the Secret Flower Field!", ("Uproot", "Sherm")

    if options.goal > options.goal.option_lake:

        # Metro Story
        yield "Metro Kingdom - New Donk City's Pest Problem", ("Spark Pylon", "Sherm")
        yield "Metro Kingdom - Powering Up the Station", ("Manhole",)

    if options.goal > options.goal.option_metro:

        # Seaside Story
        yield "Seaside Kingdom - The Hot Spring Seal", ("Gushen",)
        yield "Seaside Kingdom - The Glass Is Half Full!", ("Gushen",)

        # Snow Story
        yield "Snow Kingdom - The Bound Bowl Grand Prix", ("Ty-foo", "Shiverian Racer")

        # Luncheon Story
        yield "Luncheon Kingdom - The Broodals Are After Some Cookin'", ("Lava Bubble",)
        yield "Luncheon Kingdom - Under the Cheese Rocks", ("Hammer Bro",)
        yield "Luncheon Kingdom - Climb Up the Cascading Magma", LUNCHEON_VOLCANO_ACCESS
        yield "Luncheon Kingdom - Big Pot on the Volcano: Dive In!", ("Volbonan", "Meat")
        yield "Meat", ("Volbonan",)
        yield "Luncheon Kingdom - Cookatiel Showdown!", ("Lava Bubble",)

    if options.goal > options.goal.option_luncheon:

        # Ruined Story
        yield "Ruined Kingdom - Battle with the Lord of Lightning!", ("Spark Pylon",)

        # Bowser Story
        yield "Pokio", ("Spark Pylon",)
        yield "Bowser Kingdom - Infiltrate Bowser's Castle!", ("Spark Pylon",)
        yield "Bowser Kingdom - Smart Bombing", ("Pokio",)

        # Moon Story
        yield "Banzai Bill", MOON_TO_BANZAI_BILL
        yield "Chargin' Chuck", MOON_CAVERN_TRAVEL
        yield "Bowser", MOON_WEDDING_ACCESS
        yield "Beat the Game", ("Bowser",)

    # Cap
    yield "Cap Kingdom - Frog-jumping above the Fog", ("Frog",)
    yield "Cap Kingdom - Frog-jumping from the Top Deck", ("Frog",)
    yield "Cap Kingdom - Skimming the Poison Tide", ("Paragoomba",)
    yield "Cap Kingdom - Slipping through the Poison Tide", ("Paragoomba",)
    yield "Cap Kingdom - Searching the Frog Pond", ("Frog",)
    yield "Cap Kingdom - Secrets of the Frog Pond", ("Frog",)
    yield "Cap Kingdom - Push-Block Peril", ("Spark Pylon",)
    yield "Cap Kingdom - Hidden Among the Push-Blocks", ("Spark Pylon",)
    yield "Cap Kingdom - Bonnetter Blockade", ("Paragoomba",)
    yield "Cap Kingdom - Taxi Flying Through Bonneton", ("Binoculars",)
    yield "Cap Kingdom - Danger Sign", ("Paragoomba",)
    yield "Cap Kingdom - Fly to the Edge of the Fog", ("Paragoomba",)
    yield "Cap Kingdom - Hidden in a Sunken Hat", ("Paragoomba",)
    yield "Cap Kingdom - Bird Traveling in the Fog", ("Paragoomba",)
    yield "Cap Kingdom - Taking Notes: In the Fog", ("Paragoomba",)
    yield "Bonneton Tower Model", ("Spark Pylon", "Paragoomba")

    # Cascade
    yield "Cascade Kingdom - Chomp Through the Rocks", (("Chain Chomp", "T-Rex"),)
    yield "Cascade Kingdom - Dinosaur Nest: Running Wild!", ("T-Rex",)
    yield "Cascade Kingdom - Dinosaur Nest: Big Cleanup!", ("T-Rex",)
    yield "Cascade Kingdom - Nice Shot with the Chain Chomp!", ("Chain Chomp",)
    yield "Cascade Kingdom - Very Nice Shot with the Chain Chomp!", ("Chain Chomp",)
    yield "Cascade Kingdom - Behind the Waterfall", (("Big Chain Chomp", "T-Rex"),)
    yield "Cascade Kingdom - Above a High Cliff", (("Chain Chomp", "T-Rex"),)
    yield "Cascade Kingdom - Sphynx Traveling to the Waterfall", ("Binoculars",)
    yield "Cascade Kingdom - Under the Old Electrical Pole", ("T-Rex",)
    yield "Cascade Kingdom - Under the Ground", ("T-Rex",)
    yield "Cascade Kingdom - Inside the Busted Fossil", ("Chain Chomp",)

    # Sand
    yield "Sand Kingdom - Wandering Cactus", ("Cactus",)
    yield "Sand Kingdom - The Invisible Maze", ("Moe-Eye",)
    yield "Sand Kingdom - An invisible Gleam", ("Moe-Eye",)
    yield "Sand Kingdom - Where the Transparent Platforms End", ("Moe-Eye",)
    yield "Sand Kingdom - Jump Onto the Transparent Lift", ("Moe-Eye",)
    yield "Sand Kingdom - Underground Treasure Chest", ("Bullet Bill",)
    yield "Sand Kingdom - Fishing in the Oasis", ("Lakitu",)
    yield "Sand Kingdom - Love in the Heart of the Desert", ("Goomba",)
    yield "Sand Kingdom - You're Quite a Catch, Captain Toad!", ("Lakitu",)
    yield "Sand Kingdom - On the Lone Pillar", ("Bullet Bill",)
    yield "Sand Kingdom - On the Leaning Pillar", ("Bullet Bill",)
    yield "Sand Kingdom - Bullet Bill Breakthrough", ("Bullet Bill",)
    yield "Sand Kingdom - Inside a Block Is a Hard Place", ("Bullet Bill",)
    yield "Sand Kingdom - Goomba Tower Assembly", ("Goomba",)
    yield "Sand Kingdom - The Bullet Bill Maze: Break Through!", ("Bullet Bill",)
    yield "Sand Kingdom - The Bullet Bill Maze: Side Path", ("Bullet Bill",)
    yield "Sand Kingdom - On Top of Stone Archway", ("Bullet Bill",)
    yield "Sand Kingdom - On the North Pillar", ("Spark Pylon",)
    yield "Sand Kingdom - On the Eastern Pillar", ("Bullet Bill",)
    yield "Sand Kingdom - Love at the Edge of the Desert", ("Goomba",)
    yield "Sand Kingdom - Colossal Ruins: Dash Jump!", ("Spark Pylon",)
    yield "Sand Kingdom - Sinking Colossal Ruins: Hurry!", ("Spark Pylon",)
    yield "Sand Kingdom - Through the Freezing Waterway", ("Gushen",)
    yield "Sand Kingdom - Freezing Waterway: Hidden Room", ("Gushen",)

    # Change when entrance rando implemented
    yield "Sand Kingdom - Strange Neighborhood", ("Mini Rocket",)
    yield "Sand Kingdom - Above a Strange Neighborhood", ("Mini Rocket",)
    yield "Inverted Pyramid Model", ("Mini Rocket", "Bullet Bill", "Knucklotec's Fist")

    if options.goal > options.goal.option_lake:

        # Wooded
        yield "Wooded Kingdom - By the Babbling Brook in the Deep Woods", (("Coin Coffer", "T-Rex"),)
        yield "Wooded Kingdom - The Hard Rock in Deep Woods", (("Coin Coffer", "T-Rex"),)
        yield "Wooded Kingdom - A Treasure Made of Coins", ("Coin Coffer",)
        yield "Wooded Kingdom - Beneath the Roots of a Moving Tree", ("Tree",)
        yield "Wooded Kingdom - Love in the Forest Ruins", ("Goomba",)
        yield "Wooded Kingdom - Elevator Blind Spot", ("Sherm",)
        yield "Wooded Kingdom - Elevator Escalation", ("Sherm",)
        yield "Wooded Kingdom - High Up in the Cave", (("Uproot", "Fire Bro"),)
        yield "Wooded Kingdom - Inside the Rock in the Forest", (("Coin Coffer", "Sherm"),)
        yield "Wooded Kingdom - Stretching Your Legs", ("Uproot",)
        yield "Wooded Kingdom - Behind the Rock Wall", ("Sherm",)
        yield "Wooded Kingdom - Back Way Up the Mountain", ("Uproot",)
        yield "Wooded Kingdom - Climb the Cliff to Get the Nut", ("Uproot",)
        yield "Wooded Kingdom - Atop a Tall Tree", ("Uproot",)
        yield "Wooded Kingdom - Tucked Away Inside a Tunnel", ("Uproot",)
        yield "Wooded Kingdom - Hey Out There, Captain Toad!", ("Glydon",)
        yield "Wooded Kingdom - Flower Road Reach", ("Goomba",)
        yield "Wooded Kingdom - Above the Clouds", ("Uproot",)
        yield "Wooded Kingdom - Lost in the Tall Trees", (("Glydon", "Sherm"),)
        yield "Wooded Kingdom - Looking Down on the Goombas", ("Glydon",)
        yield "Wooded Kingdom - High Up on a Rock Wall", ("Uproot",)
        yield "Wooded Kingdom - The Nut in the Robot Storeroom", ("Uproot",)
        yield "Wooded Kingdom - The Nut Under the Observation Deck", ("Uproot",)
        yield "Wooded Kingdom - Hot, Hot, Hot from the Campfire", ("Fire Bro",)
        yield "Wooded Kingdom - I Met an Uproot!", ("Uproot",)
        yield "Wooded Kingdom - Below Breakdown Road", ("Banzai Bill",)

        # Add vine sub area uproot req if trick jump not possible
        # Change when entrance rando implemented
        yield "Wooded Kingdom - Wandering in the Fog", ("Paragoomba", "Mini Rocket")
        yield "Wooded Kingdom - Nut Hidden in the Fog", ("Mini Rocket",)
        yield "Steam Gardener Watering Can", ("Boulder",)

        # Lake
        yield "Lake Kingdom - End of the Hidden Passage", ("Zipper",)
        yield "Lake Kingdom - Lake Fishing", ("Lakitu",)
        yield "Lake Kingdom - I Met a Lake Cheep Cheep!", ("Cheep Cheep",)
        yield "Lake Kingdom - A Successful Repair Job", ("Puzzle Part (Lake Kingdom)",)
        yield "Lake Kingdom - Taxi Flying Through Lake Lamode", ("Binoculars",)
        yield "Lake Kingdom - Love by the Lake", ("Goomba",)
        yield "Lake Kingdom - Waves of Poison: Hoppin' Over", ("Frog",)
        yield "Lake Kingdom - Waves of Poison: Hop to It!", ("Frog",)

        # Change when entrance rando implemented
        yield "Lake Kingdom - Unzip the Chasm", ("Zipper",)
        yield "Lake Kingdom - Super-Secret Zipper", ("Zipper",)
        yield "Underwater Dome", ("Zipper",)

    if options.goal > options.goal.option_lake:

        # Cloud
        yield "Cloud Kingdom - Picture Match: Basically a Goomba", ("Picture Match Part (Goomba)",)
        yield "Cloud Kingdom - Picture Match: A Stellar Goomba!", ("Picture Match Part (Goomba)",)

        # Lost
        yield "Lost Kingdom - Soaring Over the Forgotten Isle!", ("Glydon",)
        yield "Lost Kingdom - Twist ‘n' Turn-Up Treasure", ("Tropical Wiggler",)
        yield "Lost Kingdom - On a Tree in the Swamp", ("Tropical Wiggler",)
        yield "Lost Kingdom - Over the Fuzzies, Above the Swamp", ("Tropical Wiggler",)
        yield "Lost Kingdom - Moon Shards in the Jungle", ("Tropical Wiggler",)
        yield "Lost Kingdom - Peeking Out from Under the Bridge", ("Tropical Wiggler",)
        yield "Lost Kingdom - Get Some Rest, Captain Toad", ("Tropical Wiggler",)
        yield "Lost Kingdom - Taxi Flying Through Forgotten Isle", ("Binoculars",)
        yield "Lost Kingdom - I met a Tropical Wiggler!", ("Tropical Wiggler",)
        yield "Lost Kingdom - Taking Notes: Stretch and Shrink", ("Tropical Wiggler",)
        yield "Lost Kingdom - Stretch and Traverse the Jungle", ("Tropical Wiggler",)
        yield "Lost Kingdom - Extremely Hot Bath", ("Lava Bubble",)

        # Metro
        yield "Metro Kingdom - Bassist on Board!", ("Spark Pylon",)
        yield "Metro Kingdom - Trumpeter on Board!", (("Pole", "Spark Pylon"),)
        yield "Metro Kingdom - Remotely Captured Car", ("RC Car",)
        yield "Metro Kingdom - RC Car Pro!", ("RC Car",)
        yield "Metro Kingdom - RC Car Champ!", ("RC Car",)
        yield "Metro Kingdom - Rewiring the Neighborhood", ("Spark Pylon",)
        yield "Metro Kingdom - Off the Beaten Wire", ("Spark Pylon",)
        yield "Metro Kingdom - Crossing Lines", ("Spark Pylon",)
        yield "Metro Kingdom - One Man's Trash…", ("Bullet Bill",)
        yield "Metro Kingdom - Mario Signs His Name", ("Letter",)
        yield "Metro Kingdom - Sphynx in the City", ("Binoculars",)
        yield "Metro Kingdom - Powering Up the Power Plant", ("Manhole", "Puzzle Part (Metro Kingdom)")
        yield "Puzzle Part (Metro Kingdom)", ("Manhole",)
        yield "Metro Kingdom - Swinging Scaffolding: Break!", ("Hammer Bro",)

        # Change when entrance rando implemented
        yield "Metro Kingdom - Moon Shards Under Siege", ("Taxi", "Sherm")
        yield "Metro Kingdom - Sharpshooting Under Siege", ("Taxi", "Sherm")
        yield "Metro Kingdom - Inside the Rotating Maze", ("Manhole",)
        yield "Metro Kingdom - Outside the Rotating Maze", ("Manhole",)
        yield "Metro Kingdom - Vaulting Up a High-Rise", ("Mini Rocket",)
        yield "Metro Kingdom - Hanging from a High-Rise", ("Mini Rocket",)
        yield "Metro Kingdom - Sewer Treasure", ("Manhole",)
        yield "Pauline Statue", ("Manhole", "Mini Rocket")

    if options.goal > options.goal.option_metro:

        # Seaside
        yield "Seaside Kingdom - Love by the Seaside", ("Goomba",)
        yield "Seaside Kingdom - The Stone Pillar Seal", ("Gushen",)
        # Swim the tunnel as Cheep Cheep or fly from the Stone Pillar as Gushen.
        yield "Seaside Kingdom - The Lighthouse Seal", (("Cheep Cheep", "Gushen"),)
        yield "Seaside Kingdom - On the Cliff Overlooking the Beach", ("Gushen",)
        yield "Seaside Kingdom - Ride the Jetstream", ("Gushen",)
        yield "Seaside Kingdom - Good Job, Captain Toad!", ("Gushen",)
        yield "Seaside Kingdom - Hurry and Stretch", ("Uproot",)
        yield "Seaside Kingdom - Stretch on the Side Path", ("Uproot",)
        yield "Seaside Kingdom - Rapid Ascent on Hot Spring Island", ("Gushen",)
        yield "Seaside Kingdom - Bird Traveling Over the Ocean", ("Gushen",)
        yield "Seaside Kingdom - Aim! Poke!", ("Pokio",)
        yield "Seaside Kingdom - Poke! Roll!", ("Pokio",)
        yield "Seaside Kingdom - Fly Through the Narrow Valley", ("Gushen",)
        yield "Seaside Kingdom - Treasure Chest in the Narrow Valley", ("Gushen",)
        yield "Seaside Kingdom - Lighthouse Leaper", ("Glydon",)
        yield "Sand Jar", ("Gushen",)

        # Change when entrance rando implemented
        yield "Seaside Kingdom - Wading in the Cloud Sea", ("Mini Rocket",)
        yield "Seaside Kingdom - Sunken Treasure in the Cloud Sea", ("Mini Rocket",)

        # Snow
        yield "Snow Kingdom - The Gusty Barrier", ("Ty-foo",)
        yield "Snow Kingdom - Atop a Blustery Arch", ("Ty-foo",)
        yield "Shiverian Racer", ("Ty-foo",)
        yield "Snow Kingdom - Ice-Dodging Goomba Stack", ("Goomba",)
        yield "Snow Kingdom - Fishing in the Glacier!", ("Lakitu",)
        yield "Snow Kingdom - Snowline Circuit Class S", ("Shiverian Racer",)
        yield "Snow Kingdom - Iceburn Circuit Class A", ("Shiverian Racer",)
        yield "Snow Kingdom - Iceburn Circuit Class S", ("Shiverian Racer",)
        yield "Snow Kingdom - Stacked-Up Ice Climb", ("Goomba",)
        yield "Snow Kingdom - I Met a Snow Cheep Cheep!", ("Cheep Cheep (Snow Kingdom)",)
        yield "Shiverian Nesting Dolls", ("Ty-foo",)

        # Change when entrance rando implemented
        yield "Snow Kingdom - Blowing and Sliding", ("Ty-foo",)

        # Luncheon
        yield "Luncheon Kingdom - Atop the Jutting Crag", ("Lava Bubble",)
        yield "Luncheon Kingdom - Lurking in the Pillar's Shadow", ("Lava Bubble",)
        yield "Luncheon Kingdom - Golden Turnip Recipe 2", ("Lava Bubble",)
        yield "Luncheon Kingdom - Love Above the Lava", ("Goomba",)
        yield "Luncheon Kingdom - A Strong Simmer", ("Lava Bubble",)
        yield "Luncheon Kingdom - An Extreme Simmer", ("Lava Bubble",)
        yield "Luncheon Kingdom - Excavate ‘n' Search the Cheese Rocks", ("Hammer Bro",)
        yield "Luncheon Kingdom - Climb the Cheese Rocks", ("Hammer Bro",)
        yield "Luncheon Kingdom - Light the Lantern on the Small Island", (("Fire Bro", "Lava Bubble"),)
        yield "Luncheon Kingdom - All the Cracks Are Fixed", ("Lava Bubble",)
        yield "Luncheon Kingdom - Taking Notes: Swimming in Magma", ("Lava Bubble",)
        yield "Luncheon Kingdom - Magma Narrow Path", ("Lava Bubble",)
        yield "Luncheon Kingdom - Crossing to the Magma", ("Lava Bubble",)
        yield "Luncheon Kingdom - Treasure Beneath the Cheese Rocks", ("Hammer Bro",)
        yield "Luncheon Kingdom - Alcove Behind the Pillars of Magma", LUNCHEON_VOLCANO_ACCESS
        yield "Luncheon Kingdom - Beneath the Rolling Vegetables", ("Lava Bubble",)
        yield "Luncheon Kingdom - Golden Turnip Recipe 3", ("Hammer Bro",)
        yield "Luncheon Kingdom - Light the Two Flames", ("Fire Bro",)
        yield "Luncheon Kingdom - The Rooftop Lantern", ("Fire Bro", "Hammer Bro")
        yield "Luncheon Kingdom - Diving from the Big Pot!", ("Lava Bubble",)
        yield "Luncheon Kingdom - Taking Notes: Big Pot Swim", ("Lava Bubble",)
        yield "Luncheon Kingdom - By the Cannon Pointed at the Big Pot", ("Lava Bubble",)
        yield "Luncheon Kingdom - Lanterns on the Gear Steps", ("Fire Bro",)
        yield "Luncheon Kingdom - Treasure of the Lava Islands", ("Lava Bubble",)
        yield "Luncheon Kingdom - Flying Over the Lava Islands", ("Lava Bubble",)
        yield "Souvenir Forks", ("Hammer Bro", "Lava Bubble")
        yield "Vegetable Plate", ("Hammer Bro", "Lava Bubble")

        # Change when entrance rando implemented
        yield "Luncheon Kingdom - Fork Flickin' to the Summit", ("Lava Bubble", "Volbonan")
        yield "Luncheon Kingdom - Fork Flickin' Detour", ("Lava Bubble", "Volbonan")

    if options.goal > options.goal.option_luncheon:

        # Ruined
        yield "Ruined Kingdom - Roulette Tower: Climbed", ("Mini Rocket",)
        yield "Ruined Kingdom - Roulette Tower: Stopped", ("Mini Rocket",)
        yield "Ruined Kingdom - Charging Through an Army", ("Chargin' Chuck",)

        # Bowser
        yield "Bowser Kingdom - Stack up above the wall", ("Goomba",)
        yield "Bowser Kingdom - Poking Your Nose in the Plaster Wall", ("Pokio",)
        yield "Bowser Kingdom - Poking the Turret Wall", ("Pokio",)
        yield "Bowser Kingdom - Jizo All in a Row", ("Jizo",)
        yield "Bowser Kingdom - Underground Jizo", ("Jizo",)
        yield "Bowser Kingdom - Fishing(?) in Bowser's Castle", ("Lakitu",)
        yield "Bowser Kingdom - Jizo's Big Adventure", ("Jizo",)
        yield "Bowser Kingdom - Jizo and the Hidden Room", ("Jizo",)
        yield "Bowser Kingdom - Behind the Big Wall", ("Spark Pylon",)
        yield "Bowser Kingdom - Taking notes: Between spinies", ("Spark Pylon",)
        yield "Bowser Kingdom - Treasure Inside the Turret", ("Pokio",)
        yield "Bowser Kingdom - Exterminate the Ogres!", ("Spark Pylon",)
        yield "Bowser Kingdom - Poking Your Nose by the Great Gate", ("Pokio",)
        yield "Bowser Kingdom - Found Behind Bars!", ("Pokio", "Spark Pylon")
        yield "Bowser Kingdom - On Top of the Spinning Tower", ("Pokio",)
        yield "Bowser Kingdom - Sphynx Over Bowser's Castle", ("Binoculars",)
        yield "Bowser Kingdom - I Met a Pokio!", ("Pokio",)
        yield "Bowser Kingdom - Behind the Tall Wall: Poke, Poke!", ("Pokio",)
        yield "Bowser Kingdom - Inside a Block at the Gate", ("Pokio",)
        yield "Bowser Kingdom - Third Courtyard Outskirts", ("Spark Pylon",)
        yield "Bowser Kingdom - Stone Wall Circuit", ("Spark Pylon",)
        yield "Bowser Kingdom - Climb the Wooden Tower", ("Pokio",)
        yield "Bowser Kingdom - Invader in Bowser's Castle", ("Goomba",)

        # Moon
        yield "Moon Kingdom - Under the Bowser Statue", ("Bowser statue",)
        yield "Moon Kingdom - In a Hole in the Magma", ("Parabones",)
        yield "Moon Kingdom - Around the Barrier Wall", MOON_CAVERN_TRAVEL
        yield "Moon Kingdom - On Top of the Cannon", MOON_CAVERN_TRAVEL
        yield "Moon Kingdom - Fly to the Treasure Chest and Back", MOON_CAVERN_TRAVEL
        yield "Moon Kingdom - Jumping High as a Frog", ("Frog",)

    if options.goal > options.goal.option_moon:
        # Mushroom and Dark Side
        yield "Mushroom Kingdom - Gobbling Fruit with Yoshi", ("Yoshi",)
        yield "Mushroom Kingdom - Yoshi's Second Helping!", ("Yoshi",)
        yield "Mushroom Kingdom - Yoshi's All Filled Up!", ("Yoshi",)
        yield "Mushroom Kingdom - Yoshi's Feast in the Sea of Clouds", ("Yoshi",)
        yield "Mushroom Kingdom - Love at Peach's Castle", ("Goomba",)
        yield "Mushroom Kingdom - Toad Defender", ("Goomba",)
        yield "Mushroom Kingdom - Tussle in Tostarena: Rematch", ("Knucklotec's Fist",)
        yield "Mushroom Kingdom - Struggle in Steam Gardens: Rematch", ("Uproot",)
        yield "Mushroom Kingdom - Dust-Up in New Donk City: Rematch", ("Sherm",)
        yield "Mushroom Kingdom - Battle in Bubblaine: Rematch", ("Gushen",)
        yield "Mushroom Kingdom - Blowup at Mount Volbono: Rematch", ("Lava Bubble",)
        yield "Mushroom Kingdom - Rumble in Crumbleden: Rematch", ("Yoshi",)
        yield "Picture Match Part (Mario)", ("Mini Rocket",)
        yield "Mushroom Kingdom - Picture Match: Basically Mario", ("Mini Rocket", "Picture Match Part (Mario)")
        yield "Mushroom Kingdom - Picture Match: A Stellar Mario!", ("Mini Rocket", "Picture Match Part (Mario)")
        yield "Dark Side - Yoshi Under Siege", ("Yoshi",)
        yield "Dark Side - Fruit Feast Under Siege", ("Yoshi",)
        yield "Dark Side - Yoshi on the Sinking Island", ("Yoshi",)
        yield "Dark Side - Fruit Feast on the Sinking Island", ("Yoshi",)
        yield "Dark Side - Yoshi's Magma Swamp", ("Yoshi",)
        yield "Dark Side - Fruit Feast in the Magma Swamp!", ("Yoshi",)

    if options.goal > options.goal.option_dark:
        yield "Darker Side - A Long Journey's End!", (
            "Lava Bubble", "Uproot", "Yoshi", "Glydon", "Volbonan", "Pokio", "Spark Pylon", "Frog"
        )


# for debugging purposes, you may want to visualize the layout of your world. Uncomment the following code to
# write a PlantUML diagram to the file "my_world.puml" that can help you see whether your regions and locations
# are connected and placed as desired
#     from Utils import visualize_regions
#     visualize_regions(self.multiworld.get_region("Menu", self.player), "my_world.puml")
