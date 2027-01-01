# DellAlienware27DualResolution

A twin of Alienware 27 4K Dual-Resolution (AW2725QF). Its one idea: **A 4K monitor that turns into a 1080p one at 360 Hz with a joystick: four dots then act as one, the graphics card draws half as much a second, and the processor gets half the time for each picture.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAlienware27DualResolution.md`](../product_specs/DellAlienware27DualResolution.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAlienware27DualResolution        # backend :8224, frontend :5397
```

Trace endpoint: `GET /api/switch` (7 steps, the last 5 of them the act, `switch`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `four-dots-act-as-one` (`#tour/four-dots-act-as-one`); the beat before it, `hold-the-stick`, carries the question.

## The act

The dots of the panel, in dots. The rows add to the last column on every step.

| Step | Label | Carry something of their own | Repeat a neighbour | Dots on the panel |
|---|---|---|---|---|
| 2 | A beautiful game in 4K | 8,294,400 | 0 | 8,294,400 |
| 3 | Four dots become one | 2,073,600 | 6,220,800 | 8,294,400 |
| 4 | Twice the pictures | 2,073,600 | 6,220,800 | 8,294,400 |
| 5 | The processor can't keep up | 2,073,600 | 6,220,800 | 8,294,400 |
| 6 | Back to 4K for work | 8,294,400 | 0 | 8,294,400 |

Under the map the reader sets "The mode" (2 choices) and "Overclock setting" (2 choices) and "The processor needs" (7 choices). The page looks up one of 28 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 3840 x 2160 at up to 180 Hz, or 1920 x 1080 at up to 360 Hz. Two HDMI 2.1 and one DisplayPort 1.4. A USB-C socket for accessories that gives 15 W. $499.99. Read from a copy of 2026-12-25. [Dell, Alienware 27 4K Dual-Resolution Gaming Monitor, AW2725QF](https://www.dell.com/en-us/shop/monitors/apd/alienware-27-4k-dual-resolution-gaming-monitor-aw2725qf/aw2725qf_monitor/-), read 2026-12-30.

**Read elsewhere**

- As delivered the limits are 165 Hz in 4K and 330 Hz in the fast mode. An overclock setting, off by default, raises them to 180 and 360. [Dell AW2725QF User's Guide, on a price site](https://gzhls.at/blob/ldb/d/b/c/7/744b8eb4bc6eb901f72d665b2664a2699663.pdf), read 2026-12-30.
- "Press and hold joystick for two seconds" to switch. Close the game first. 0.1554 mm from dot to dot, which is 163 to the inch. [Dell AW2725QF User's Guide, on a price site](https://gzhls.at/blob/ldb/d/b/c/7/744b8eb4bc6eb901f72d665b2664a2699663.pdf), read 2026-12-30.
- Both kinds of socket are listed for both modes, with compression on DisplayPort. The rate can follow the computer from 48 Hz up. [Dell AW2725QF User's Guide, on a price site](https://gzhls.at/blob/ldb/d/b/c/7/744b8eb4bc6eb901f72d665b2664a2699663.pdf), read 2026-12-30.
- A second picture beside or inside the first works in 4K only: "FHD mode cannot support PIP/PBP mode". [Dell AW2725QF User's Guide, on a price site](https://gzhls.at/blob/ldb/d/b/c/7/744b8eb4bc6eb901f72d665b2664a2699663.pdf), read 2026-12-30.
- "A square of four pixels essentially turns into one." [Digital Trends, Alienware AW2725QF review](https://digitaltrends.com/computing/alienware-aw2725qf-review), read 2026-12-30.
- The fast mode works by "pixel doubling". "Everything looks just a little jagged and pixelated" on the desktop, and in games it is forgotten much of the time. [TechRadar, Alienware AW2725QF review](https://techradar.com/computing/monitors/alienware-aw2725qf-review-two-resolutions-one-monitor), read 2026-12-30.
- In the fast mode the picture is "a little softer than 4K". The overclock can be set for each mode. [Tom's Hardware, Alienware AW2725QF review](https://www.tomshardware.com/monitors/gaming-monitors/alienware-aw2725qf-27-inch-4k-dual-mode-gaming-monitor-review), read 2026-12-30.
- 3 ms for a dot to change its colour in the 360 Hz mode, as measured by this review. Dell gives 0.5 ms as the best case. [Tom's Hardware, Alienware AW2725QF review, response and lag](https://www.tomshardware.com/monitors/gaming-monitors/alienware-aw2725qf-27-inch-4k-dual-mode-gaming-monitor-review/2), read 2026-12-30.

**Worked out from those**

- 3840 x 2160 is 8,294,400 dots and 1920 x 1080 is 2,073,600, exactly a quarter. At 180 and 360 pictures a second that is 1,493 and 746 million dots a second. A quarter of the dots twice as often is a half.
- One second divided by 180 is 5.6 ms, by 360 it is 2.8 ms. A processor that needs 4 ms for a picture prepares 250 a second.

**Chosen for this example**

- A game whose processor needs 4 ms for each picture, a graphics card that keeps up with every mode, the player's week, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether the monitor repeats each dot plainly. Three reviews say so: one speaks of four pixels turning into one, two of pixel doubling. The ledger can stand on that.
- Whether a computer really passes through 1080p at 180 Hz when the monitor switches is not known. The second step keeps that state because it shows the two halves of the change one at a time, and says that a computer may go straight to the higher rate.
- The spec asked whether a dot has time to change at 360 Hz. A review measured 3 ms, a little more than the 2.8 ms a picture lasts. The third step says it.
- The spec wants strips of a whole second with 180 and 360 marks. The map shows a tenth of a second with 36 fields, which can be counted by eye.
- Whether 4K at 180 Hz is compressed on DisplayPort 1.4 is still open. Dell's guide lists compression and the twin says no more than that.
- No picture is compared: no steady address of one was seen on Dell's page.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the panel never gains or loses a dot
- in the fast mode three dots repeat each one
- twice the pictures is half the drawing
- a second picture is refused in the fast mode
- no setting on the monitor beats the processor
- the strip shows a tenth of the rate

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
