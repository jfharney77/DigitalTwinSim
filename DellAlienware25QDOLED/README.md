# DellAlienware25QDOLED

A twin of Alienware 25 560 Hz QD-OLED. Its one idea: **A gaming monitor, announced for early 2027, with a button that stretches an almost square picture across the screen: every target gets a third wider, and sixteen degrees of the world at the edges are gone.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAlienware25QDOLED.md`](../product_specs/DellAlienware25QDOLED.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAlienware25QDOLED        # backend :8255, frontend :5428
```

Trace endpoint: `GET /api/stretch` (8 steps, the last 6 of them the act, `stretch`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `wider-target-narrower-world` (`#tour/wider-target-narrower-world`); the beat before it, `black-bars`, carries the question.

## The act

Where the wide view went, in degrees. The rows add to the last column on every step.

| Step | Label | On the screen | Cut off at the sides | The wide view, side to side |
|---|---|---|---|---|
| 2 | The normal wide picture | 106 | 0 | 106 |
| 3 | The square shape, with black bars | 90 | 16 | 106 |
| 4 | The button: a third wider | 90 | 16 | 106 |
| 5 | The target runs, and the gain is gone | 90 | 16 | 106 |
| 6 | An opponent at the door | 90 | 16 | 106 |
| 7 | The same door in the wide picture | 106 | 0 | 106 |

Under the map the reader sets "Shape of the picture" (3 choices) and "How it fills the panel" (2 choices) and "Opponent, degrees to the side" (8 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read elsewhere**

- A button switches the picture to 1280 × 960 and stretches it over the whole panel, "so everything is wider". Team Liquid's players argue "that wider targets are easier to hit". [Club386, hands on with the Alienware AW2527HX at the IFA fair](https://www.club386.com/alienware-aw2527hx-hands-on-ifa/), read 2026-12-30.
- The fact sheet calls it "a dedicated esports button for stretched aspect ratios (4:3 / 3:2)". A 3-year warranty covers burn-in. [Alienware's fact sheet for the AW2527HX, at mobiflip.de](https://www.mobiflip.de/wp-content/uploads/2026/09/aw2527hx_fact-sheet.pdf), read 2026-12-30.
- Not on sale yet. Expected in the first quarter of 2027, without a price. [Club386, hands on with the Alienware AW2527HX at the IFA fair](https://www.club386.com/alienware-aw2527hx-hands-on-ifa/), read 2026-12-30.
- 24.5 inches, 1920 × 1080, one DisplayPort 2.1 and two HDMI 2.1 ports. The stand moves up and down by 155 mm. [PC Monitors, Dell Alienware AW2527HX](https://pcmonitors.info/dell/dell-alienware-aw2527hx-560hz-fhd-qd-oled/), read 2026-12-30.
- 560 pictures a second on a QD-OLED panel. The stand tilts by up to 45 degrees and has a small foot. [PCWorld, Alienware's 560 Hz OLED](https://www.pcworld.com/article/3222270/alienwares-560hz-oled-gives-esports-players-what-tn-monitors-cant.html), read 2026-12-30.
- A colour mode "washes out the colours" for players who are used to older screens. [Club386, hands on with the Alienware AW2527HX at the IFA fair](https://www.club386.com/alienware-aw2527hx-hands-on-ifa/), read 2026-12-30.
- In Counter-Strike 2 the square shape shows 90 degrees from side to side and the wide one 106.26. Up and down it is 73.74 degrees in both. [GamingProMax, field of view in Counter-Strike 2](https://gamingpromax.com/tools/fov-calculator/cs2/), read 2026-12-30.
- In the wide shape "the top and bottom remain the same, but more is drawn at the horizontal edges". [lurppis, The 16:9 vs 4:3 aspect ratio argument](https://medium.com/@lurppis/the-16-9-vs-4-3-aspect-ratio-argument-667bd771b342), read 2026-12-30.
- Of the professionals in Counter-Strike 2, 71% play a stretched picture, 15% keep black bars, and 53% use 1280 × 960. [ProSettings, Counter-Strike 2 resolutions](https://prosettings.net/blog/cs2-resolutions/), read 2026-12-30.
- A graphics card can do it too. NVIDIA's control panel has a full-screen setting that "stretches the desktop to fill the entire display screen". [NVIDIA Control Panel Help, Adjust desktop size and position](https://www.nvidia.com/content/Control-Panel-Help/vLatest/en-us/mergedProjects/nvdsp/Adjust_Desktop_Size_and_Position_-_Windows_Vista_and_Later.htm), read 2026-12-31.

**Worked out from those**

- The view follows from the shape: 2 × atan(4/3 × 3/4) is 90 degrees, and 2 × atan(16/9 × 3/4) is 106. A stretched target is 16/9 divided by 4/3 as wide, which is 1.33 times. 1280 × 960 is 59% of the dots of 1920 × 1080.
- A running target gets wider and faster by the same 1.33, so the time it takes to pass one point of the screen stays the same.

**Chosen for this example**

- The twin takes it that the hand on the mouse turns the view by degrees. A stretched target covers as many degrees as before, so it asks for just as exact a hand.
- A target 60 dots wide in the normal picture, which runs across it at 300 dots a second, and an opponent 47 degrees to the left. The player looks straight ahead.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec advised to wait for Dell's own product page. There is none yet, so this twin rests on the fact sheet and on reports from the fair, and says that the monitor is not on sale.
- The target is 60 dots wide in the normal picture and not 40. It then fills whole squares of the drawing in both shapes: 60 becomes 80.
- A sixth step was added: the opponent at the door, seen in the wide picture. It shows what the button takes away.
- The 90 and 106 degrees were read on a page about Counter-Strike 2. Games that cut the top and bottom in place of the sides are not drawn.
- What the button does that a graphics card can't is not published. The twin says that the stretching itself is nothing new.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the wide view is the total on every step
- the views follow from the shapes
- the target grows by a third only when stretched
- a runner covers a point just as long
- nobody beyond 45 degrees is drawn in the square shape
- the drawings have a cell for everything
- the door is empty with the button and not without
- the panel loses the door only in the square shape

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
