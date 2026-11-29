# Fast Story (Odyssey 1.0.0)

The optional build auto-skips eligible cinematics and in-stage demos through
Odyssey's own cutscene skip states, and auto-advances ordinary NPC dialogue
and shop greetings. It does not synthesize general controller input. Player
choices, purchases, receipts, rewards, travel destination selection, and
scenes without a native skip path remain under game/player control.

```sh
cd Mod
make -j4 emu DEBUGLOG=1 SERVERIP=127.0.0.1 FAST_STORY=1
```

Omit `FAST_STORY` (or set it to `0`) for stock input. Keep the generated
IPS and subsdk1 paired. No APWorld, Hero, seed or save-format change.

## 1.0.0 native path

Both variants of the cinematic skip request and the registered in-stage
skip request retain the game's eligibility checks and guide readiness.
The shared skip states, not a stage-name or actor allowlist, define which
scenes can auto-skip. The two confirm hooks run only in dedicated Skip?
windows; the native cursor move selects Yes first. The original callers
still wait for their confirmation to be ready and run their own cleanup,
callback, fade and scene transitions. The in-stage caller still checks
its native demo requester. No hook forces the rocket to depart or changes
the travel path.

## Release QA

- In the same QA seed, use the Odyssey to revisit a kingdom and then travel
  forward. Do not press anything during the + Skip ship launch. Verify the
  selected destination actually loads and an unchecked location reaches AP.
- On a disposable fresh profile, check the opening cinematic and first Cappy
  conversation, then confirm the first wire still enters the seeded kingdom.
- Check an ordinary NPC and a shop greeting. Verify a shop purchase prompt
  and a story/route choice remain manual, and that receipt and reward
  animations still complete.
- Replay with FAST_STORY off and verify manual cutscene skip still works.
- A scene with its own bespoke skip implementation may not use the two
  shared states; record any missed + Skip prompts, rather than globally
  injecting input.

The C++ host tests and ExeFS build do not replace live emulator QA.
