"""Run with python -B tests/verify_generation.py <clean AP 0.6.8 source checkout>."""
import os
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import yaml

root = Path(__file__).resolve().parents[1]
scratch = tempfile.TemporaryDirectory()
here = Path(scratch.name)
ap = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ap))
os.environ.update(SKIP_REQUIREMENTS_UPDATE="1", APCONFIG_NO_GUI="1")
from Utils import local_path, user_path
local_path.cached_path = str(ap)
user_path.cached_path = str(here)
import settings
settings.skip_autosave = True
package = here / "worlds" / "smo.apworld"
package.parent.mkdir()
with ZipFile(package, "w", ZIP_DEFLATED) as archive:
    for file in (root / "World" / "smo").rglob("*"):
        if file.is_file() and "__pycache__" not in file.parts:
            archive.write(file, file.relative_to(root / "World"))

from BaseClasses import CollectionState
from Generate import mystery_argparse, main as prepare
from Main import main as generate
from worlds.smo import SMOWorld
from worlds.smo.Items import world_list, moon_types, location_hint_list
from worlds.smo.Locations import full_moon_locations_list, goals_table
from worlds.smo.Connector.Player import SMOPlayer
from worlds.smo.Connector.Data import moon_list


def roll(configs, seed=714):
    players = here / f"players{len(configs)}"
    players.mkdir(exist_ok=True)
    for index, config in enumerate(configs, 1):
        data = {"name": f"Audit{index}", "game": SMOWorld.game, SMOWorld.game: config}
        (players / f"{index}.yaml").write_text(yaml.safe_dump(data), encoding="utf8")
    args, _ = prepare(mystery_argparse(["--player_files_path", str(players), "--outputpath",
                                        str(here / "generated"), "--seed", str(seed), "--spoiler", "0"]))
    args.skip_output = True
    return generate(args, seed)


def verify_final_hosts(mw):
    slots = {i: w.fill_slot_data() for i, w in mw.worlds.items()}
    for loc in mw.get_locations():
        item = loc.item
        if item and item.name == "Coins":
            assert slots[item.player]["coin_values"][loc.player][loc.address] == item.coin_amount
    for player, world in mw.worlds.items():
        sd = slots[player]
        for kingdom, mapping in enumerate(location_hint_list):
            for uid, hint in mapping.items():
                name = world.location_id_to_name[uid]
                if name in mw.regions.location_cache[player]:
                    item = world.get_location(name).item
                    index = sd["shine_replace_data"][kingdom][hint][1]
                    expected = f"{item.coin_amount} Coins" if item.name == "Coins" else item.name.replace("_", " ")
                    assert sd["shine_items"][kingdom][index] == expected, (name, expected)


if __name__ == "__main__":
    for i, kingdom in enumerate(world_list):
        assert set(full_moon_locations_list[i].values()) == set(moon_list[kingdom]), kingdom
    for goal in goals_table:
        for captures in (False, True):
            mw = roll([dict(goal=goal, capture_sanity=captures)])
            assert not mw.has_beaten_game(CollectionState(mw), 1)
            assert mw.can_beat_game()
    for seed in range(1, 6):
        mw = roll([dict(goal="darker", capture_sanity=True, counts="extreme", extra_moons="none")], seed)
        verify_final_hosts(mw)
        replay = SMOPlayer()
        ids = [replay.get_next_moon(loc.item.code) for loc in mw.get_locations(1) if loc.item.name in moon_types]
        assert -1 not in ids and len(ids) == len(set(ids))
    from worlds.smo.Items import outfits
    assignments = []
    for seed in (714, 714, 715):
        mw = roll([dict(shop_sanity="shuffle", kingdoms_before_bowser=4,
                        kingdom_permits=True, capture_sanity=True)], seed)
        placed = {l.name: l.item.name for l in mw.get_locations(1)
                  if l.name in outfits and l.address is not None}
        assert sorted(placed) == sorted(placed.values())
        assert any(name != reward for name, reward in placed.items())
        assert mw.can_beat_game()
        assignments.append(placed)
    assert assignments[0] == assignments[1] and assignments[1] != assignments[2]
    for balance in (0, 50, 60):
        for seed in range(714, 724):
            mw = roll([dict(kingdoms_before_bowser=k, capture_sanity=True, kingdom_permits=True,
                            progression_balancing=balance) for k in (4, 6)], seed)
            verify_final_hosts(mw)
    print("Verified all native IDs, 14 goal profiles, 5 extreme Darker seeds and 30 two-player seeds.")
