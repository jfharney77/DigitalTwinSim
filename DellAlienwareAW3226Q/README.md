# DellAlienwareAW3226Q

A twin of Alienware AW3226Q. Its one idea: **A 4K gaming monitor that stops at 165 pictures a second where Dell's dearer one shows 240: in the heaviest games the graphics card draws about 40, and both screens show the same 40.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAlienwareAW3226Q.md`](../product_specs/DellAlienwareAW3226Q.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAlienwareAW3226Q        # backend :8323, frontend :5496
```

Trace endpoint: `GET /api/frames` (7 steps, the last 5 of them the act, `frames`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-same-forty-on-both` (`#tour/the-same-forty-on-both`); the beat before it, `at-the-desk`, carries the question.

## The act

One second of the 240 Hz screen, in places for a new picture, in places. The rows add to the last column on every step.

| Step | Label | Filled on this screen | Empty on this screen | Not on this screen, none missed | Not on this screen, and missed | Places in a second at 240 Hz |
|---|---|---|---|---|---|---|
| 2 | Work at the desk | 60 | 105 | 75 | 0 | 240 |
| 3 | A heavy game: the same 40 on both | 40 | 125 | 75 | 0 | 240 |
| 4 | The card helps itself | 110 | 55 | 75 | 0 | 240 |
| 5 | A light, quick game: 75 are lost | 165 | 0 | 0 | 75 | 240 |
| 6 | In the evening a film | 24 | 141 | 75 | 0 | 240 |

Under the map the reader sets "Pictures drawn in a second" (8 choices) and "Made up between two drawn ones" (4 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The AW3226Q is listed at 31.5 inches, 165 Hz and $649.99, with an estimated value of $699.99. [Dell, best 4K gaming monitors](https://www.dell.com/en-us/lp/best-4k-gaming-monitors), read 2026-12-30.
- Dell's own faster 32-inch screen, the AW3225QF: 3840 x 2160 at 240 Hz over HDMI 2.1 or DisplayPort 1.4, $999.99, three years of cover with burn-in included. [Dell shop, Alienware 32 4K QD-OLED AW3225QF](https://www.dell.com/en-us/shop/computer-monitors/apd/alienware-32-4k-qd-oled-gaming-monitor/aw3225qf_monitor/-), read 2026-12-30.

**Read elsewhere**

- 3840 x 2160, up to 165 Hz, 0.03 ms from grey to grey, 250 cd/m² in normal use and 1,000 at the peak on 3% of the picture. Two HDMI 2.1 sockets and one DisplayPort 1.4. Three years of cover, burn-in included. [Dell's AW3226Q fact sheet, copy at mobiFlip](https://www.mobiflip.de/wp-content/uploads/2026/09/aw3226q-fact-spec-sheet.pdf), read 2026-12-30.
- The reviewer finds 165 Hz slower than a 240 Hz OLED seen the same week and says that the difference can be seen. For most people 165 Hz is called fantastic, and competitive players are sent to faster screens. Text is crisp, and there are no speakers. The $350 Alienware AW2726DM, with fewer dots, also reaches 240 Hz. [PCWorld, Alienware AW3226Q review](https://www.pcworld.com/article/3261900/alienware-aw3226q-review.html), read 2026-12-30.
- On a GeForce RTX 5080, Black Myth: Wukong and Final Fantasy XVI "both land around the 40 FPS mark at native 4K". They are the two slowest of 16 games. [Tom's Hardware, GeForce RTX 5080 review, 4K results](https://www.tomshardware.com/pc-components/gpus/nvidia-geforce-rtx-5080-review/4), read 2026-12-30.
- Over another reviewer's set of games the same card averaged 162.8 pictures a second at 4K, just under what this screen can show. [LanOC, RTX 5080 Founders Edition review](https://lanoc.org/review/video-cards/nvidia-rtx-5080-founders-edition?start=5), read 2026-12-30.
- DisplayPort 1.4 carries up to 25.92 Gb/s of data. It can also compress the picture. [Tom's Hardware, DisplayPort vs. HDMI](https://www.tomshardware.com/features/displayport-vs-hdmi-better-for-gaming), read 2026-12-31.
- DLSS 3 makes its pictures "without game engine input", and the wait between hand and picture grows. So the pictures in between don't react to the hand. [TechSpot, DLSS 3 examined](https://www.techspot.com/article/2546-dlss-3/), read 2026-12-31.

**Worked out from those**

- 240 less 165 is 75 places a second, 31% of the faster screen's, that this one doesn't have. The price is $350 lower.
- A new picture needs 6.1 ms to be drawn down the screen at 165 Hz and 4.2 ms at 240 Hz. So the faster screen finishes even a slow game's picture 1.9 ms sooner.
- 3840 times 2160 is 8,294,400 dots. With 30 bits a dot and 165 pictures a second that is 41 Gb/s, before the pauses between pictures.
- 41 Gb/s don't fit into 25.92, so over that socket the full picture has to be compressed.

**Chosen for this example**

- 60 new pictures a second at the desk, 110 in the heavy game with the card's help, and 240 in the light one. The film has 24. The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec compared the screen with a 240 Hz kind and named none. Dell sells one in the same size, the AW3225QF, so that is the screen beside it here.
- The price is $649.99, as Dell's shop had it on 2026-12-30, and not the $699 of the review.
- The film strip became two grids with the same rows, one for each screen, so that the same 40 pictures can be seen on both.
- Which games run above 165 pictures a second at this size stays open. The charts of the reviews could not be read, only one average of 162.8.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the places are the faster screens and 75 are always beyond
- the five evenings
- no screen shows more than was made
- the faster screen shows more only above 165
- the pictures on the map are the pictures in the ledger
- the grids hold one second each
- the numbers in the prose

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
