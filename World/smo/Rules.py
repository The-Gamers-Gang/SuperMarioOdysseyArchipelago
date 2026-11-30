from worlds.generic.Rules import set_rule as apply_rule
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


    for name, captures in capture_location_requirements(options):
        set_location_rule(name, CaptureRule(self.player, *captures))


def capture_location_requirements(options: SMOOptions):
    if not options.capture_sanity.value:
        return

    # Cascade Story
    yield "Cascade Kingdom - Our First Power Moon", ("Chain Chomp",)
    yield "Cascade Kingdom - Multi Moon Atop the Falls", (("Big Chain Chomp", "T-Rex"), "Broode's Chain Chomp")
    yield "Broode's Chain Chomp", (("Big Chain Chomp", "T-Rex"),)

    #         lambda state: state.has("Chain Chomp", self.player) or state.has("T-Rex", self.player))
    #         lambda state: state.has("Broode's Chain Chomp", self.player))
    # Sand Story
    yield "Sand Kingdom - The Hole in the Desert", ("Bullet Bill", "Knucklotec's Fist")

    if options.goal > options.goal.option_lake:

        # Wooded Story
        yield "Wooded Kingdom - Path to the Secret Flower Field", ("Sherm",)
        yield "Wooded Kingdom - Defend the Secret Flower Field!", ("Uproot", "Sherm")

    if options.goal > options.goal.option_lake:

        # Metro Story
        yield "Metro Kingdom - New Donk City's Pest Problem", ("Sherm",)
        yield "Metro Kingdom - Powering Up the Station", ("Manhole",)

    if options.goal > options.goal.option_metro:

        # Seaside Story
        yield "Seaside Kingdom - The Hot Spring Seal", ("Gushen",)
        yield "Seaside Kingdom - The Glass Is Half Full!", ("Gushen",)

        # Snow Story
        yield "Snow Kingdom - The Bound Bowl Grand Prix", ("Shiverian Racer",)

        # Luncheon Story
        yield "Luncheon Kingdom - Under the Cheese Rocks", ("Hammer Bro",)
        yield "Luncheon Kingdom - Climb Up the Cascading Magma", ("Lava Bubble",)
        yield "Luncheon Kingdom - Big Pot on the Volcano: Dive In!", ("Meat",)
        yield "Luncheon Kingdom - Cookatiel Showdown!", ("Lava Bubble",)

    if options.goal > options.goal.option_luncheon:

        # Ruined Story
        yield "Ruined Kingdom - Battle with the Lord of Lightning!", ("Spark Pylon",)

        # Bowser Story
        yield "Bowser Kingdom - Infiltrate Bowser's Castle!", ("Spark Pylon",)
        yield "Bowser Kingdom - Smart Bombing", ("Pokio",)

        # Moon Story
        yield "Beat the Game", ("Bowser",)

    # Cap
    yield "Cap Kingdom - Frog-jumping above the Fog", ("Frog",)
    yield "Cap Kingdom - Frog-jumping from the Top Deck", ("Frog",)
    yield "Cap Kingdom - Skimming the Poison Tide", ("Paragoomba",)
    yield "Cap Kingdom - Slipping through the Poison Tide", ("Paragoomba",)
    yield "Cap Kingdom - Push-Block Peril", ("Spark Pylon",)
    yield "Cap Kingdom - Hidden Among the Push-Blocks", ("Spark Pylon",)
    yield "Bonneton Tower Model", ("Spark Pylon", "Paragoomba")

    # Cascade
    yield "Cascade Kingdom - Chomp Through the Rocks", ("Chain Chomp",)
    yield "Cascade Kingdom - Dinosaur Nest: Running Wild!", ("T-Rex",)
    yield "Cascade Kingdom - Nice Shot with the Chain Chomp!", ("Chain Chomp",)
    yield "Cascade Kingdom - Very Nice Shot with the Chain Chomp!", ("Chain Chomp",)
    yield "Cascade Kingdom - Behind the Waterfall", (("Big Chain Chomp", "T-Rex"),)

    # Sand
    yield "Sand Kingdom - Wandering Cactus", ("Cactus",)
    yield "Sand Kingdom - Underground Treasure Chest", ("Bullet Bill",)
    yield "Sand Kingdom - Fishing in the Oasis", ("Lakitu",)
    yield "Sand Kingdom - Love in the Heart of the Desert", ("Goomba",)
    yield "Sand Kingdom - You're Quite a Catch, Captain Toad!", ("Lakitu",)
    yield "Sand Kingdom - On the Lone Pillar", ("Bullet Bill",)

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
        yield "Wooded Kingdom - Inside the Rock in the Forest", (("Coin Coffer", "Sherm"),)
        yield "Wooded Kingdom - Stretching Your Legs", ("Uproot",)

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

        # Change when entrance rando implemented
        yield "Lake Kingdom - Unzip the Chasm", ("Zipper",)
        yield "Lake Kingdom - Super-Secret Zipper", ("Zipper",)
        yield "Underwater Dome", ("Zipper",)

    if options.goal > options.goal.option_lake:

        # Cloud
        yield "Cloud Kingdom - Picture Match: Basically a Goomba", ("Picture Match Part (Goomba)",)

        # Lost
        yield "Lost Kingdom - Soaring Over the Forgotten Isle!", ("Glydon",)
        yield "Lost Kingdom - Twist ‘n' Turn-Up Treasure", ("Tropical Wiggler",)

        # Metro
        yield "Metro Kingdom - Remotely Captured Car", ("RC Car",)
        yield "Metro Kingdom - RC Car Pro!", ("RC Car",)
        yield "Metro Kingdom - Rewiring the Neighborhood", ("Spark Pylon",)
        yield "Metro Kingdom - Off the Beaten Wire", ("Spark Pylon",)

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
        yield "Seaside Kingdom - Fly Through the Narrow Valley", ("Gushen",)
        yield "Seaside Kingdom - Treasure Chest in the Narrow Valley", ("Gushen",)
        yield "Seaside Kingdom - Lighthouse Leaper", ("Glydon",)
        yield "Sand Jar", ("Gushen",)

        # Change when entrance rando implemented
        yield "Seaside Kingdom - Wading in the Cloud Sea", ("Mini Rocket",)
        yield "Seaside Kingdom - Sunken Treasure in the Cloud Sea", ("Mini Rocket",)

        # Snow
        yield "Snow Kingdom - Ice-Dodging Goomba Stack", ("Goomba",)
        yield "Snow Kingdom - Fishing in the Glacier!", ("Lakitu",)
        yield "Snow Kingdom - Snowline Circuit Class S", ("Shiverian Racer",)
        yield "Shiverian Nesting Dolls", ("Ty-foo",)

        # Change when entrance rando implemented
        yield "Snow Kingdom - Blowing and Sliding", ("Ty-foo",)

        # Luncheon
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
        yield "Luncheon Kingdom - Alcove Behind the Pillars of Magma", ("Lava Bubble",)
        yield "Luncheon Kingdom - Beneath the Rolling Vegetables", ("Lava Bubble",)
        yield "Luncheon Kingdom - Golden Turnip Recipe 3", ("Hammer Bro",)
        yield "Souvenir Forks", ("Hammer Bro", "Lava Bubble")
        yield "Vegetable Plate", ("Hammer Bro", "Lava Bubble")

        # Change when entrance rando implemented
        yield "Luncheon Kingdom - Fork Flickin' to the Summit", ("Volbonan",)
        yield "Luncheon Kingdom - Fork Flickin' Detour", ("Volbonan",)

    if options.goal > options.goal.option_luncheon:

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

        # Moon
        yield "Moon Kingdom - Under the Bowser Statue", ("Bowser statue",)
        yield "Moon Kingdom - In a Hole in the Magma", ("Parabones",)
        yield "Moon Kingdom - Around the Barrier Wall", ("Banzai Bill",)
        yield "Moon Kingdom - Fly to the Treasure Chest and Back", ("Banzai Bill",)


# for debugging purposes, you may want to visualize the layout of your world. Uncomment the following code to
# write a PlantUML diagram to the file "my_world.puml" that can help you see whether your regions and locations
# are connected and placed as desired
#     from Utils import visualize_regions
#     visualize_regions(self.multiworld.get_region("Menu", self.player), "my_world.puml")
