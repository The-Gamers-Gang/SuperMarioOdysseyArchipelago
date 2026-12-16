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

Zero uses regular kingdom progression. Values 1 through 9 pick exactly
that many distinct intermediate kingdoms in a seed-selected order. Cap, Bowser
and Moon are fixed and do not count. The draft pool is Cascade, Sand, Wooded,
Lake, Lost, Metro, Seaside, Snow and Luncheon. Cloud and Ruined are initially
excluded because their scripted cutscenes/ship transitions need separate
validation. Short routes require the Moon goal and default moon requirements.

Capture shuffle grants Frog for the Cap intro. Capture checks stay in their
modeled kingdoms and story phases. If an active check or story gate needs a
capture from a skipped kingdom, the unlock can still appear as a shuffled
item. For example, a route with Metro and without Wooded can still award
Sherm. The Cap opening wire keeps its existing Spark Pylon exception.

On new short routes, Frog and Spark Pylon checks are available in the intro.
Cap moons, shops and Paragoomba open when the first kingdom allows the trip
back. A linear route needs its first departure quota. A permit route needs
access to the globe. If a linear capture-shuffle route starts in Lake or
Luncheon, AP requests an early placement for Zipper or Lava Bubble respectively.
The reward can be in another player's world.

Short routes omit the Desert Wanderer checks because the Cascade revisit
is outside their modeled route. Regular routes follow the conversations from
Sand through Metro, Cascade and Luncheon, then the postgame stops when enabled.
The Invisibility Hat ID stays reserved because its unlock follows the last goal.

New slots store `reachability_version: 3`. With Capture Sanity, the three
nighttime city moons in Metro need Spark Pylon. The boss also needs Sherm.
Dark Side seeds omit Doctor in the House if the shop pool lacks either
Doctor item. Unversioned and version 2 slots keep their original checks
and rules when rebuilt by a tracker. Changing APWorlds cannot relocate
rewards in an existing seed. No new YAML setting is required.

The APWorld filters actual locations before item creation and fill. It
conservatively omits painting/secret-path and hint-art journeys and certain
late revisits/outfits where the short route has not established the needed
world and story prerequisites. Location/item IDs are unchanged. The same
route is stored in slot data, shown in the spoiler, reconstructed for
Universal Tracker, and sent by the matching connector to the game mod.
Remove `early_kingdom_order` from YAML for new seeds. Existing
Cascade/Sand/Lake shuffle seeds load their saved order.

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
Bowser's Kingdom. In new permit seeds, every moon item you receive counts,
even from an unselected kingdom or Bowser's Kingdom. Power Moons, Story Moons
and Power Stars count as one each. Multi-Moons count as three. Travel still
requires permits. Opening Moon Kingdom still requires Bowser's own quota,
including any Bowser moons you received early. Older seeds keep their original
selected-kingdom rule. Use `/permits` in the Odyssey client to see permit ownership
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
