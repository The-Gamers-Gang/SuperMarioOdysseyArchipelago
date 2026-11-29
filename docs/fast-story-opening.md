# Fast Story: opening cinematic and first Cappy conversation

The optional 1.0.0 emulator build skips the named **DemoOpeningStage**
cinematic (Mario and Bowser above Peach's Castle), using the game's own skip
guide and confirmation. It also proposes a native skip for Cappy’s first conversation,
pending runtime QA. It does not bypass playable Cap/Cappy initialization,
the Cap wire, kingdom transitions, story moons, boss intros, or purchases.
Shared NPC and shop greeting behavior is documented in [Fast Dialogue](fast-dialogue.md). There is no APWorld, seed, connector protocol, or save-format
option. The ordinary build is unchanged at all optional input call sites.

Opt-in emulator build:

```sh
cd Mod
make -j4 emu DEBUGLOG=1 SERVERIP=127.0.0.1 FAST_STORY=1
```

Omit `FAST_STORY` (or set it to `0`) for stock cutscene input. Keep the
resulting IPS and subsdk1 paired. Do not stack standard and Fast Story mod
copies. A build for game versions other than 1.0.0 is rejected when opted in.

## Native path

The three 1.0.0 call sites were checked against a vanilla main executable with
the expected build ID and text hash. The replacements keep each original input
query and add synthetic input only when the active demo's native resource
name exactly equals `DemoOpeningStage`. In order:

- Open the skip guide only within the loading-scene skip state's native checks.
- Request a skip only after its stock guide reports ready.
- Inside the native confirmation, queue the stock Up move if the choice is
  No, then let the game's confirm routine decide only once Yes is selected.
  No direct nerve jumps, confirm flag writes, or changes to fade/audio/scene
  teardown or first-save initialization.

## QA

Host test: `c++ -std=c++20 -Wall -Wextra tests/test_fast_story_opening.cpp
-o /tmp/test-fast-story-opening && /tmp/test-fast-story-opening`.

A playable A/B test requires 1.0.0 and a disposable fresh save for each arm.
First boot with Fast Story off and verify manual skip works. Next boot fresh
with the opted-in copy, press nothing during the Bowser cinematic, and verify
the cinematic ends on its own while Mario/Cappy render normally, the title
and intro remain playable, and normal control returns. Separately play through
the first Cap wire, expected seed destination, and one real AP location check.
The cloud compilation and host-only scope tests do not establish native
gameplay behavior.

## Follow-up: dialogue coverage

The first playable Cap conversation ("So sorry for running away like that")
is a separate in-stage event with its own native + Skip prompt. The optional
stage hooks match the currently registered requester's exact native skip
callback from the first-meet event. The native eligibility, guide, and
confirmation routines still run. Only the game calls the actor's skip callback.
The new callsites are separate from the three cinematic input hooks.
In-game QA still needs to check that Cappy joins
normally, capture and controls work, and the first wire enters the seed's
selected kingdom. Verify a genuine check reaches Archipelago there.

For later bespoke scenes, audit the exact native event and its skip/close path before
adding it. Prioritize natively skippable story and boss intros. Keep transaction prompts, choices, rewards, item receipts,
mandatory progression, and unrecognized events manual. No global advance or
confirm injection. This is not part of the route/globe patch.

## Outgoing Odyssey travel cinematic

The opt-in uses the native, skippable outgoing Odyssey interstitial's
exact selected return state. It follows the stock confirmation and
screen/load path. It does not shorten the physical rocket departure before
the interstitial or skip destination loading and arrival.

QA: pick one new destination and one visited kingdom, let the outgoing
interstitial skip on its own, and verify actual arrival and a new AP check.
Run once with the option off to compare. The on-stage rocket animation and
landing still play in both builds.
