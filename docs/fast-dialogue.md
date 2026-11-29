# Fast Story dialogue QA (Odyssey 1.0.0)

With FAST_STORY=1, ordinary NPC speech using the game's shared TalkMessage
layout reveals its text and advances pages through the stock input branch.
This is not limited to the first Cappy scene. Only the NPC path marks an
active speaker, and active choice widgets block automatic input. No global
controller state is changed. The existing dedicated skips remain separate.

Crazy Cap uses a separate layout. Its ordinary greeting and new-item
introduction reveal text and acknowledge the greeting icon through the
native dialogue-only transition. Item selection, purchase decisions, exits,
receipts, rewards, hints that use the system layout, and other system prompts
remain manual. Bespoke subtitles and dialogue paths not using these callsites
are not covered by this patch yet.

On a disposable profile test a one-page NPC, a multi-page NPC and an NPC
that presents a choice, plus all four Crazy Cap cases: first visit, re-entry,
declined purchase and explicit accepted purchase. Verify no unexpected AP
check when entering, leaving or declining; an accepted eligible purchase
should send exactly the expected AP check. Also verify the opening, Cappy,
manual input with FAST_STORY=0, and unmodified system prompts. The host tests
and IPS checks do not substitute for an emulator playtest.
