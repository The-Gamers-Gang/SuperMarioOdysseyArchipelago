# Fast Story dialogue QA (Odyssey 1.0.0)

With `FAST_STORY=1`, NPC dialogue aboard the Odyssey during kingdom travel
can reveal its text and advance pages automatically through the game's
normal dialogue input branch. The hook is scoped to the travel conversation
state, which the game uses separately from the parked Odyssey interior.
Player choices and system messages stay manual.

NPC conversations in kingdoms, including Crazy Cap greetings and new-item
introductions, use the game's normal controls. The in-kingdom talk state
also preserves manual input when the game offers a cutscene skip prompt.

For emulator QA, try a one-page conversation, a multi-page conversation,
an NPC that presents a choice, and Crazy Cap's first-visit and re-entry
greetings. Check that the parked Odyssey uses manual input and that dialogue
on a flight to another kingdom can advance automatically. Verify manual
skip still works on a skippable in-kingdom conversation, and check that an
explicit eligible shop purchase issues the expected AP check. Repeat one
flight with `FAST_STORY=0` to compare normal input.
