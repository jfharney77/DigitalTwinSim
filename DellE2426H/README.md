# DellE2426H

A twin of Dell Pro 24 Monitor E2426H. Its one idea: **An office monitor that still has a VGA socket, on which the picture arrives without pixels: the monitor must guess where each of 1,920 begins, and a guess two too long leaves upright bands of blur.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellE2426H.md`](../product_specs/DellE2426H.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellE2426H        # backend :8274, frontend :5447
```

Trace endpoint: `GET /api/comb` (7 steps, the last 5 of them the act, `comb`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `where-a-pixel-begins` (`#tour/where-a-pixel-begins`); the beat before it, `numbers`, carries the question.

## The act

The points of one line, in points. The rows add to the last column on every step.

| Step | Label | Clean | Blurred | One line of the picture |
|---|---|---|---|---|
| 2 | DisplayPort: every point has a number | 1,920 | 0 | 1,920 |
| 3 | The blue cable, and a guess two too long | 1,368 | 552 | 1,920 |
| 4 | The count is right, the moment is wrong | 0 | 1,920 | 1,920 |
| 5 | Auto Adjust over a dark photograph | 0 | 1,920 | 1,920 |
| 6 | Auto Adjust over black text | 1,920 | 0 | 1,920 |

Under the map the reader sets "Beats the monitor counts" (9 choices) and "The cut comes" (3 choices) and "Change takes up" (3 choices). The page looks up one of 81 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The larger sister, E2726HS, has a VGA socket as well and costs 169.99 dollars. [Dell Pro 27 E2726HS, Dell's shop](https://www.dell.com/en-us/shop/p/APD/210-BTPT/), read 2026-12-28.
- For a torn or scrambled picture Dell says to use Auto Adjust, or to set Phase and Pixel Clock by hand. [Dell E2420H Monitor Usage and Troubleshooting Guide](https://www.dell.com/support/kbdoc/en-us/000123937/dell-e2420h-monitor-usage-and-troubleshooting-guide), read 2026-12-30.
- With DisplayPort "the positioning adjustments are not available". [Dell E2423H Monitor Usage and Troubleshooting Guide](https://www.dell.com/support/kbdoc/en-ca/000203421/dell-e2423h-monitor-usage-and-troubleshooting-guide), read 2026-12-30.
- On an older model: "Auto Adjust allows the monitor to self-adjust to the incoming video signal", and it does nothing without a signal. [Dell E2422HS User's Guide](https://dl.dell.com/manuals/all-products/esuprt_electronics_accessories/esuprt_electronics_accessories_monitor/esuprt_monitor_e_series/dell-e2422hs-monitor_User%27s-Guide_en-us.pdf), read 2026-12-30.

**Read elsewhere**

- Over VGA the monitor shows 1,920 x 1,080 at up to 60 pictures a second, over HDMI and DisplayPort up to 120. Its menu has Auto Adjust, and Pixel Clock and Phase for VGA only: the clock is the coarse setting. [Dell E2426H User's Manual, at ManualsLib](https://www.manualslib.com/manual/4629307/Dell-E2426h.html), read 2026-12-30.
- 1,920 x 1,080 at 60 pictures a second is listed with 67.50 thousand lines and 148.50 million points a second. Auto Adjust works with the VGA socket only. The guide is for the E2426HS, the same monitor on a taller stand. [Dell E2426HS User's Guide in Polish, at Media Expert](https://www.mediaexpert.pl/products/files/14/14810792/Instrukcja-obslugi-DELL-E2426HS.pdf), read 2026-12-30.
- 23.8 inches, IPS, 300 nits, one HDMI, one DisplayPort and one VGA socket. The stand tilts and does nothing else. [Dell Pro E2426H, at B&H](https://www.bhphotovideo.com/c/product/2000221-REG/dell_e2426h_pro_24_full_hd.html), read 2026-12-30.
- HP gives its monitors the same two settings for VGA, Clock and Phase. Clock has to be right first, because Phase depends on it. For the best result HP wants a test picture of its own on the screen while they are adjusted. [HP E243m user guide, Optimizing image performance, at ManualsLib](https://www.manualslib.com/manual/1424364/Hp-E243m.html?page=31), read 2026-12-31.
- The VGA socket dates from 1987, from IBM's PS/2. No standard says how good a cable has to be for which picture, and a short cable spoils the signal less than a long one. [Wikipedia, VGA connector](https://en.wikipedia.org/wiki/VGA_connector), read 2026-12-31.

**Worked out from those**

- 148,500,000 beats divided by 67,500 lines are 2,200 beats to a line, of which 1,920 carry points. 67,500 lines divided by 60 pictures are 1,125 lines.
- With 2,202 beats for 2,200 the cut slips by one point in every 1,101. In each slip it lies in the change for a quarter of the way, and two such bands fall on the screen. Counted point by point that is 552.

**Chosen for this example**

- That Auto Adjust goes by sharp edges, so that a dark photograph gives it nothing to go by, is an assumption of this twin. Dell's pages name the button and not how it works.
- The guess of 2,202, the quarter of each point that is change, and the two buyers. Real edges are softer or harder with the cable, so the panel lets you choose.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Two of the spec's open questions are settled by Dell's manuals: this monitor runs at 60 pictures a second over VGA and at 120 over the digital sockets, and its menu still has Pixel Clock and Phase.
- The 2,200 beats are now worked out from Dell's own table for the sister model, where the spec had them from memory.
- Cutting every one of the 1,920 points in the engine gives 552 blurred ones, where the spec had 550 by a rounder sum.
- The tour asks what a wrong count looks like, and not which mistake makes two bands, because the map would have given that answer away.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a line has 2200 beats and a picture 1125 lines
- every step accounts for 1920 points
- the five steps
- two beats too many make two bands
- the number of bands follows the error in the count
- a wrong moment alone makes every point alike
- over a digital cable neither setting matters

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
