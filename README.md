# Super Mario Odyssey - Archipelago Mod
A mod adding Archipelago Multi World support to Super Mario Odyssey.
WARNING: This mod only works on version 1.0.0 of Super Mario Odyssey.

## Features
- Randomize Power Moons
- Randomize Captures
- Supports all non-achievement (Toadette Moon) power moon locations.
- Supports all outfits, stickers, and souvenirs.
- Choose which kingdom is your win condition.

## Installation and Usage
* Install the latest version from the releases page. `smo.apworld` and either `SMO_Archipelago_Vx.x_Switch.zip` for console or `SMO_Archipelago_Vx.x_Emu.zip` for emulator.
* Place `smo.apworld` in the `custom_worlds` folder of your Archipelago install which the default directory is `C:\ProgramData\Archipelago\custom_worlds`

<details>
<summary>Switch</summary> 
  
- Extract `SMO_Archipelago_Vx.x_Switch.zip` and Place the `atmosphere` folder onto the root of your sd card.

</details>

<details>
<summary>Emulator</summary>

### Ryujinx and forks 
- Extract `SMO_Archipelago_Vx.x_Emu.zip` and Place `SMOAP` folder in the mods directory for Super Mario Odyssey.

### Suyu and other Yuzu forks
- Right Click on Super Mario Odyssey in the game menu and select `Open Mod Data Location`.
- Extract `SMO_Archipelago_Vx.x_Emu.zip` and Place `SMOAP` folder in the mods directory that opened.
</details>

### Connecting to the Connector from Super Mario Odyssey.
- When prompted, the `IP Address` you are connecting to is your computer's local ipv4 this is found by entering the `ipconfig` command into command prompt on Windows.
- When prompted, the `Port` is `1027` by default which does not need to be changed.

Credits
- [Sanae](https://github.com/sanae6) Author of original server code
- [CraftyBoss](https://github.com/CraftyBoss) Author of SMO Online
- All other contributors to the aforementioned repos.

## Experimental, seed-randomized early kingdoms

This is a development option, not a released or emulator-verified build.
Use the APWorld, Windows connector, and game mod from **the same commit**.
The upstream connector/mod will not honor the shuffled order.

```yaml
name: OdysseyTest
game: Super Mario Odyssey
Super Mario Odyssey:
  goal: moon
  extra_moons: some
  early_kingdom_order: shuffle
```

The seed independently shuffles **Cascade, Sand and Lake** after Cap and
before Wooded, for six possible sequences (including the normal order).
The same seed uses the same order; different seeds can coincidentally repeat.
Wooded and later story progression stay in their normal order. The selected
route is recorded in slot data and the spoiler. The game uses the same order
from the connector rather than rolling its own. The default `vanilla` option
retains the original graph and the original slot packet size.

The experimental option currently requires a Metro or later goal. Random
moon requirements and capture randomization are not supported with the
experimental option. The shuffle uses the departing kingdom's normal quota
(Cascade 5, Sand 16, Lake 8 if it has another early kingdom after it).
Cascade still uses its story-clear region. Lake followed by Wooded preserves
the existing no-extra-gate graph edge; the later Cloud gate is unchanged.
Revisit checks are kept after the early route in the APWorld.

### Playtest checklist

- Use Odyssey **1.0.0**, a new save per route, and join a fresh AP room
  **before leaving Cap**. Don't reuse a save across rooms.
- For all six permutations, compare the actual first visit to the route in
  the spoiler. Test Sand's native Lake/Wooded choice and Lake's exit in
  particular: the draft only hooks story departures, and the map UI,
  first-visit flags, and actual gate behavior need in-game validation.
- Confirm non-route transports (shop doors, subareas, ordinary revisits),
  that Cloud cannot be skipped to early, and that the later Cloud gate still
  works. Check both sides of each quota and a reconnect after save/resume.
- Check cross-game item delivery in both directions in a disposable room.
  Do not publish this as a stable APWorld or add it to a shared Hero catalog
  until the game-mod checks pass.

`python -m unittest discover -s tests` tests route selection and packet encoding.
`g++ -std=c++17 -I Mod/include tests/early_kingdom_route.cpp -o /tmp/early_kingdom_route && /tmp/early_kingdom_route`
tests the pure routing code, not the Switch integration. A full mod link still
needs devkitA64 and the Odyssey 1.0.0 symbol map; the repo contains only a stub.


## Experimental short routes to Bowser (unverified in-game)

```yaml
name: OdysseyTester
game: Super Mario Odyssey
Super Mario Odyssey:
  goal: moon
  kingdoms_before_bowser: 4
  extra_moons: some
  capture_sanity: true
```

Zero leaves all existing settings unchanged. Values 1 through 9 pick exactly
that many distinct intermediate kingdoms in a seed-selected order. Cap, Bowser
and Moon are fixed and do not count. The draft pool is Cascade, Sand, Wooded,
Lake, Lost, Metro, Seaside, Snow and Luncheon. Cloud and Ruined are initially
excluded because their scripted cutscenes/ship transitions need separate
validation. Short routes require the Moon goal, default Early Kingdom Order
and default moon requirements.

Capture shuffle grants Frog for the Cap intro. Capture checks stay in their
modeled kingdoms and story phases. If an active check or story gate needs a
capture from a skipped kingdom, the unlock can still appear as a shuffled
item. For example, a route with Metro and without Wooded can still award
Sherm. The Cap opening wire keeps its existing Spark Pylon exception.

The APWorld filters actual locations before item creation and fill. It
conservatively omits painting/secret-path and hint-art journeys and certain
late revisits/outfits where the short route has not established the needed
world and story prerequisites. Location/item IDs are unchanged. The same
route is stored in slot data, shown in the spoiler, reconstructed for
Universal Tracker, and sent by the matching connector to the game mod.
Older seeds and the previous three-kingdom shuffle retain their packet format.

### Kingdom Permits

Set `kingdom_permits: true` with a short Moon route (`kingdoms_before_bowser`
from 1 to 9). The Cap wire leads to the first selected kingdom, whose permit is
in starting inventory. The remaining selected permits are shuffled into the
multiworld. Once the Odyssey is available, use the globe to return to Cap or
choose any kingdom whose permit you own.

All selected kingdoms' checks are in the seed from the start, including checks
behind a permit. They can contain items for any player. The permit changes
reachability in the tracker. Adding a permit to `start_inventory` includes its
kingdom in the selected set and uses one of the configured slots.

Intermediate departures still follow local story and ship requirements.
The normal moon quotas of the selected kingdoms are added together to open
Bowser's Kingdom. Any Power Moon, Story Moon, or Multi-Moon reward for a
selected kingdom contributes to that shared total. Bowser's own quota still
opens Moon Kingdom. Use `/permits` in the Odyssey client to see permit ownership
and pooled moon progress. Lake's courtyard painting check requires the Sand
and Luncheon permits when it is present.

Permit mode requires a fresh seed, the matching `smo.apworld`, and a
permit-capable Odyssey 1.0.0 mod. Omitting the option uses the existing route rules.

**Do not merge or use this for a live Hero playtest yet.** The mod must be
built and tested on Odyssey 1.0.0 using matching APWorld, connector and mod
binaries with a new save. Verify native departures, skipped destinations and
map/revisits, moon counters and story gates (especially entering Bowser from
a non-Ruined stop), and completion at the Moon Kingdom. Use a disposable
mixed-game room and confirm actual checks, cross-player item delivery,
reconnect and persisted route. An AP-generation pass or pure C++ test alone
cannot prove the real game can take every route.
