"""Run with python -B tests/verify_reachability.py <clean AP 0.6.8 checkout>."""
import json

from verify_generation import CollectionState, SMOWorld, roll
from BaseClasses import MultiWorld
from worlds.smo.Items import moon_types
from worlds.smo.KingdomOrder import PERMIT_NAMES
from worlds.smo.Locations import TOURIST_STOPS


def restore(slot):
    """Follow the Universal Tracker path, with no generated items or precollected state."""
    mw = MultiWorld(1)
    mw.set_seed(1)
    mw.game[1] = SMOWorld.game
    mw.player_name = {1: "Audit1"}
    mw.generation_is_fake = True
    w = mw.worlds[1] = SMOWorld(mw, 1)
    w.options = SMOWorld.options_dataclass(**{
        key: cls.from_any(cls.default) for key, cls in SMOWorld.options_dataclass.type_hints.items()
    })
    mw.re_gen_passthrough = {w.game: w.interpret_slot_data(json.loads(json.dumps(slot)))}
    w.generate_early()
    w.create_regions()
    w.set_rules()
    return mw


def inventory(mw, *names):
    state = CollectionState(mw)
    for name in names:
        state.collect(mw.worlds[1].create_item(name), prevent_sweep=True)
    return state


def full_except(mw, *missing, target=None):
    state = CollectionState(target or mw)
    for location in mw.get_filled_locations():
        if location.item.name not in missing:
            state.collect(location.item, prevent_sweep=True)
    return state


def can(mw, state, uid):
    return mw.get_location(SMOWorld.location_id_to_name[uid], 1).can_reach(state)


def short(n, permits=True, **options):
    return dict(goal="moon", kingdoms_before_bowser=n, kingdom_permits=permits,
                capture_sanity=True, progression_balancing=60, **options)


def check_opening():
    slot = roll([short(4, shop_sanity="all")], 3).worlds[1].fill_slot_data()
    assert slot["reachability_version"] == 4
    for first, keys in [(7, ["Spark Pylon", "Sherm"]), (1, ["T-Rex", "Broode's Chain Chomp"])]:
        for permits in (True, False):
            slot.update(short_kingdom_route=[first, 10], kingdom_permits=permits)
            mw = restore(slot)
            start = ["Frog"] + ([PERMIT_NAMES[first]] if permits else [])
            before = inventory(mw, *start)
            assert all(can(mw, before, uid) for uid in (3701, 3702))
            assert not any(can(mw, before, uid) for uid in (238, 230, 2501, 3703))
            if not permits:
                name = "Metro" if first == 7 else "Cascade"
                required = slot["counts"][name.lower()]
                start.extend([f"{name} Power Moon"] * (required - 1))
                assert not can(mw, inventory(mw, *start, *keys), 238)
                start.append(f"{name} Power Moon")
            after = inventory(mw, *start, *keys)
            assert all(can(mw, after, uid) for uid in (238, 230, 2501, 3703))
            assert not set(TOURIST_STOPS).intersection(l.name for l in mw.get_locations())

    slot.update(short_kingdom_route=[7, 10], kingdom_permits=True)
    for bad in (True, 5, "3"):
        try:
            restore(dict(slot, reachability_version=bad))
        except ValueError as error:
            assert "reachability version" in str(error)
        else:
            raise AssertionError(f"Invalid reachability version accepted: {bad!r}")
    del slot["reachability_version"]
    old = restore(slot)
    assert can(old, inventory(old, "Frog"), 238)
    assert {881, 908} <= {l.address for l in old.get_locations()}
    assert old.worlds[1].fill_slot_data()["reachability_version"] == 1


def check_permit_quota():
    slot = roll([short(2, start_inventory={PERMIT_NAMES[1]: 1, PERMIT_NAMES[9]: 1})]).worlds[1].fill_slot_data()
    assert set(slot["short_kingdom_route"]) == {1, 9}
    # Cascade + Snow set a target of 15. Only the Cascade permit is held in this replay.
    mw = restore(slot)
    bowser = mw.get_entrance("Pooled Moon Quota to Bowser", 1).access_rule
    moon = mw.get_entrance("Enter Moon", 1).access_rule
    before = [PERMIT_NAMES[1], "Frog", "Coins", *(["Cascade Power Moon"] * 8), "Snow Power Moon",
              "Sand Multi-Moon", "Sand Story Moon", "Power Star"]
    assert not bowser(inventory(mw, *before))
    at_target = inventory(mw, *before, "Bowser Power Moon")
    assert bowser(at_target)
    assert not mw.get_entrance("Permit to Snow", 1).access_rule(at_target)
    assert not moon(inventory(mw, *before, *(["Bowser Power Moon"] * 7)))
    assert moon(inventory(mw, *before, *(["Bowser Power Moon"] * 8)))

    for name in moon_types:
        required = 15 - (3 if "Multi-Moon" in name else 1)
        assert not bowser(inventory(mw, name, *(["Cascade Power Moon"] * (required - 1)))), name
        assert bowser(inventory(mw, name, *(["Cascade Power Moon"] * required))), name

    for version in (1, 2, 3):
        old = restore(dict(slot, reachability_version=version))
        legacy = old.get_entrance("Pooled Moon Quota to Bowser", 1).access_rule
        assert not legacy(inventory(old, *before, "Bowser Power Moon"))
        assert legacy(inventory(old, *before, "Snow Multi-Moon", "Cascade Multi-Moon"))
    linear = roll([short(2, False)]).worlds[1].fill_slot_data()
    assert linear["reachability_version"] == 3


def check_doors_and_tourists():
    for goal in ("lake", "metro", "moon", "darker"):
        mw = roll([dict(goal=goal, capture_sanity=True, shop_sanity="all")], 142)
        slot = mw.worlds[1].fill_slot_data()
        restored = restore(slot)
        for uid, unlock in [(416, "Lakitu"), (409, "Cheep Cheep"), (971, "Puzzle Part (Lake Kingdom)")]:
            missing = full_except(mw, unlock)
            assert not can(mw, missing, uid) and can(mw, full_except(mw), uid)
            assert not can(restored, full_except(mw, unlock, target=restored), uid)
        for garment in ("Swim Goggles", "Swimwear"):
            assert not can(mw, full_except(mw, garment, "Boxer Shorts"), 406)
        assert can(mw, full_except(mw, "Boxer Shorts"), 406)
        assert can(mw, full_except(mw, "Swim Goggles", "Swimwear"), 406)
        if goal != "lake":
            for uid in (121, 122):
                assert can(mw, full_except(mw), uid)
                for part in ("Builder Helmet", "Builder Outfit", "Spark Pylon"):
                    assert not can(mw, full_except(mw, part), uid)
        if goal in ("moon", "darker"):
            stops = TOURIST_STOPS[:3] if goal == "moon" else TOURIST_STOPS
            for stop in stops:
                loc = mw.get_location(stop, 1)
                assert loc.can_reach(full_except(mw))
                assert not loc.can_reach(full_except(mw, "Knucklotec's Fist"))
            assert 2581 not in {l.address for l in mw.get_locations()}
    # Local outfit purchases remain events. After an event sweep both doors work.
    local = roll([dict(goal="metro", capture_sanity=False, shop_sanity="off")])
    s = CollectionState(local)
    s.sweep_for_advancements()
    assert all(can(local, s, uid) for uid in (406, 121, 122))


def check_night_metro():
    # On the old graph this seed put Spark Pylon at Swaying in the Breeze.
    for permits in (True, False):
        mw = roll([short(1, permits)], 2)
        slot = mw.worlds[1].fill_slot_data()
        assert slot["short_kingdom_route"] == [7]
        assert mw.can_beat_game()
        start = ["Frog"] + ([PERMIT_NAMES[7]] if permits else [])
        assert any(l.can_reach(CollectionState(mw)) for l in mw.find_item_locations("Spark Pylon", 1))
        for graph in (mw, restore(slot)):
            for uid in (39, 54, 100):
                assert not can(graph, inventory(graph, *start, "Sherm"), uid)
                assert can(graph, inventory(graph, *start, "Spark Pylon"), uid)
            assert not can(graph, inventory(graph, *start, "Spark Pylon"), 37)
            assert can(graph, inventory(graph, *start, "Spark Pylon", "Sherm"), 37)
        for overrides in (dict(reachability_version=2), dict(capture_sanity=0)):
            other = restore(dict(slot, **overrides))
            assert all(can(other, inventory(other, *start), uid) for uid in (39, 54, 100))


def check_postgame_outfit():
    config = dict(goal="dark", counts="moderate", extra_moons="none", story="single_moons",
                  shop_sanity="shuffle", accessibility="full", progression_balancing=60)
    mw = roll([config], 5118)
    slot = mw.worlds[1].fill_slot_data()
    assert slot["counts"]["dark"] == 208
    assert 1164 not in {l.address for l in mw.get_locations()}
    s = CollectionState(mw)
    s.sweep_for_advancements()
    assert all(l.can_reach(s) for l in mw.get_locations())
    for quota in (208, 220, 221, 240, 241, 250):
        for shop in (0, 1, 2, 3, 4):
            saved = dict(slot, counts=dict(slot["counts"], dark=quota), shop_sanity=shop)
            graph = restore(saved)
            names = {l.name for l in graph.get_locations()}
            assert ("Doctor Headwear" in names) == (quota > 220)
            assert ("Doctor Outfit" in names) == (quota > 240)
            assert ("Moon Kingdom - Doctor in the House" in names) == (quota > 240)
    for version in (1, 2):
        legacy = restore(dict(slot, reachability_version=version))
        assert 1164 in {l.address for l in legacy.get_locations()}
    normal = roll([dict(goal="dark", shop_sanity="all")], 5118)
    assert can(normal, full_except(normal), 1164)
    for part in ("Doctor Headwear", "Doctor Outfit"):
        assert not can(normal, full_except(normal, part), 1164)


def check_inventory():
    for overrides, expected in [
        (dict(kingdom_permits=False, start_inventory={PERMIT_NAMES[7]: 1}), "require Kingdom Permits"),
        (dict(start_inventory={PERMIT_NAMES[7]: 1, PERMIT_NAMES[2]: 1}), "Starting permits exceed"),
        (dict(start_inventory={PERMIT_NAMES[7]: 2}), "supports one"),
        (dict(start_inventory={"Frog": 2}), "supports one"),
        (dict(start_inventory={"Sherm": -1}), "negative count"),
        (dict(capture_sanity=False, start_inventory={"Frog": 1}), "requires Capture Sanity"),
    ]:
        try:
            roll([dict(short(1), **overrides)])
        except ValueError as error:
            assert expected in str(error), error
        else:
            raise AssertionError(overrides)
    valid = roll([short(1, start_inventory={PERMIT_NAMES[7]: 1, "Spark Pylon": 1})])
    assert valid.can_beat_game()
    assert not list(valid.find_item_locations("Spark Pylon", 1))


def check_fill():
    for seed in (1, 3, 4, 10, 20, 27, 85):
        for configs in ([short(4)], [short(4), short(6)]):
            mw = roll(configs, seed)
            assert mw.can_beat_game()
            for w in mw.worlds.values():
                assert not {881, 906, 908}.intersection(l.address for l in w.get_locations())

    for seed, n, shop in [(4, 1, "non_outfits"), (48, 2, "shuffle"), (236, 1, "outfits"), (272, 2, "all")]:
        config = short(n, False, shop_sanity=shop, story="all")
        mw = roll([config], seed)
        assert mw.can_beat_game()
        name = {4: "Zipper", 10: "Lava Bubble"}[mw.worlds[1].short_route[0]]
        locations = mw.find_item_locations(name, 1)
        assert len(locations) == 1 and locations[0].can_reach(CollectionState(mw))
        started = roll([dict(config, start_inventory={name: 1})], seed)
        assert not list(started.find_item_locations(name, 1))
        assert started.can_beat_game()


if __name__ == "__main__":
    check_opening()
    check_permit_quota()
    check_doors_and_tourists()
    check_night_metro()
    check_postgame_outfit()
    check_inventory()
    check_fill()
    print("Verified Cap, Metro, outfit gates, starting items, legacy slots, goals, tourists and fills.")
