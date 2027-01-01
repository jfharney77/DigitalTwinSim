# DellSoundbarSB725

A twin of Dell Pro 7 Conferencing Soundbar SB725. Its one idea: **A speaker bar under the monitor that keeps the office's noise out of your call: the far end thinks you are alone, while four of twelve colleagues can now follow both sides.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSoundbarSB725.md`](../product_specs/DellSoundbarSB725.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSoundbarSB725        # backend :8315, frontend :5488
```

Trace endpoint: `GET /api/call` (7 steps, the last 5 of them the act, `call`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-guard-two-doors` (`#tour/one-guard-two-doors`); the beat before it, `a-headset`, carries the question.

## The act

What the twelve colleagues can follow, in people. The rows add to the last column on every step.

| Step | Label | Both sides of the call | One side only | Nothing | Colleagues in the room |
|---|---|---|---|---|---|
| 2 | A plain headset | 0 | 4 | 8 | 12 |
| 3 | The soundbar on the monitor | 4 | 0 | 8 | 12 |
| 4 | The caller speaks softly | 4 | 4 | 4 | 12 |
| 5 | Turned down, and the chair moved closer | 2 | 2 | 8 | 12 |
| 6 | A room with a door | 0 | 0 | 12 | 12 |

Under the map the reader sets "How you take the call" (3 choices) and "Loudness of the bar" (5 choices) and "The room" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Dual-directional AI noise cancellation distinguishes human voices and reduces background distractions." The microphone reaches about 2.3 m. [Dell UK, Dell Pro 7 Conferencing Soundbar (SB725)](https://www.dell.com/en-uk/shop/dell-pro-premium-conferencing-soundbar-sb725/apd/520-bbly/pc-accessories), read 2026-12-30.
- The cancellation works "on both ends of the call". The bar costs from $89.99 and holds by magnets to more than 50 of Dell's monitors. [Dell, Dell Expands Audio Portfolio with Four Exciting New Additions](https://www.dell.com/en-us/blog/dell-expands-audio-portfolio-with-four-exciting-new-additions), read 2026-12-30.
- It is 297 mm wide, weighs about 253 g and hangs on one USB-A plug. Dell gives 90 dB for the loudness, with no distance. [Dell UK, Dell Pro 7 Conferencing Soundbar (SB725)](https://www.dell.com/en-uk/shop/dell-pro-premium-conferencing-soundbar-sb725/apd/520-bbly/pc-accessories), read 2026-12-30.

**Read elsewhere**

- A reseller's sheet gives the distance: 90 dB at 0.5 m. [SHI, Dell Pro Premium Conferencing Soundbar SB725](https://www.shi.com/product/50457364/Dell-Pro-Premium-Conferencing-Soundbar-SB725), read 2026-12-30.
- On a test call the other side heard neither loud music on the desk nor a mechanical keyboard, and only the reviewer's voice with people around. [Tom's Guide, Dell SB725 review](https://www.tomsguide.com/computing/peripherals/dell-pro-premium-conferencing-soundbar-sb725-review), read 2026-12-30.
- The same reviewer finds that it "would be disruptive to others working around you", that it could let them in on private information, and that it suits a room of one's own. [Tom's Guide, Dell SB725 review](https://www.tomsguide.com/computing/peripherals/dell-pro-premium-conferencing-soundbar-sb725-review), read 2026-12-30.
- In 28 offices speech lost 5.1 dB on average each time the distance doubled, between 2.7 and 7.4. The study counts speech below 45 dB as no longer bothering anybody. [Room acoustic measurements in 28 open-plan offices, arXiv 2501.15744](https://arxiv.org/html/2501.15744v1), read 2026-12-30.
- A conversation is about 60 dB at three feet, which is 0.9 m. [OSHA Technical Manual, Noise](https://osha.gov/otm/section-3-health-hazards/chapter-5), read 2026-12-31.
- A maker of doors for offices names a sliding one rated at 36 dB and a wooden one for private rooms at 47. [Criterion Industries, Specifying acoustic doors](https://www.criterionindustries.com.au/blogs/blog/specifying-acoustic-doors-a-practical-guide), read 2026-12-31.

**Worked out from those**

- From 0.9 m to half a meter is a little less than half the distance, so 60 dB become 64 to 65. The twin counts 65.
- 65 dB at 0.5 m, less 5.1 dB for each doubling, falls to 45 dB at about 7.6 m. At 71 dB that is about 17 m, and at 59 dB about 3.4 m.

**Chosen for this example**

- The door of the story is a good one that shuts tight and holds back 35 dB. A light door holds back less.
- The twelve colleagues and where they sit, between 2 and 28 m away. A real room has walls, screens and carpets that change who hears what.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec let speech lose 6 dB for each doubling of the distance, from memory. A study of 28 offices measured 5.1 dB on average, so the twin uses that, and speech carries further.
- With the bar turned up, the spec had 8 colleagues hearing both sides. Your own voice gets no louder, so 4 more hear the caller alone: 4, 4 and 4. The middle row of the ledger therefore reads "one side only".
- The distance for the 90 dB, open in the spec, is on a reseller's page: 0.5 m. Dell's own page still doesn't give it.
- That the program works both ways, open in the spec, is now on two of Dell's pages. How well it cleans the caller's side was not tested in the review.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- twelve colleagues on every step
- the squares agree with the ledger
- a louder bar never lowers the number who hear both
- with a headset nobody hears the caller
- the distances in the text
- the radio reaches the caller only without the program

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
