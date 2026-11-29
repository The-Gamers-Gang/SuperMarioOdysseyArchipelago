# Short-route globe QA (Odyssey 1.0.0)

In a shortened Archipelago route, the Odyssey globe exposes the current
kingdom, visited/unlocked route worlds, and the next kingdom once the
normal departure gates pass. Map decorations can still show other worlds.
Cap can be selected after visiting it, even if Sand was omitted.

An explicitly confirmed destination must remain the destination, even if its
stage name happens to match the game's default forward route. Match a one-time
confirmation to the same ship, save, source, and destination. A native story
warp without that confirmation still uses the shortened route. For an exact
revisit retain the native arrival data. For an offered but new destination
preserve the normal mod unlock path.

QA: Cap wire to Snow; Snow to Cap, and collect a new AP check; new forward
travel to Cascade after the story/moon gate; on a separate route where
Seaside precedes Snow, choose Seaside from Snow and verify actual arrival;
reopen the globe after cancel and after reload. This changes no APWorld data
or seed format. Do not use a live room to verify a development build.
