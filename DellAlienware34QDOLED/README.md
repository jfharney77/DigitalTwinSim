# DellAlienware34QDOLED

A twin of Alienware 34 QD-OLED (AW3426DW). Its one idea: **A QD-OLED monitor that sets its red, green and blue in a row and not in a triangle: small black letters lose their pink and green edges, with no pixel added.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAlienware34QDOLED.md`](../product_specs/DellAlienware34QDOLED.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAlienware34QDOLED        # backend :8240, frontend :5413
```

Trace endpoint: `GET /api/letter` (7 steps, the last 5 of them the act, `letter`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `three-lamps-in-a-row` (`#tour/three-lamps-in-a-row`); the beat before it, `sharpening-misses`, carries the question.

## The act

The edges of one capital E, in . The rows add to the last column on every step.

| Step | Label | Coloured line above or below | Coloured line at the side | Clean | Pixel edges round the E |
|---|---|---|---|---|---|
| 2 | The older panel, sharpening off | 52 | 28 | 0 | 80 |
| 3 | Sharpening switched on | 52 | 0 | 28 | 80 |
| 4 | The new panel, sharpening off | 0 | 28 | 52 | 80 |
| 5 | Lamps in a row, sharpening on | 0 | 0 | 80 | 80 |
| 6 | A film, and nothing changes | 0 | 0 | 80 | 80 |

Under the map the reader sets "The letter" (5 choices) and "The lamps of a pixel" (3 choices) and "Sharpening in Windows" (2 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "RGB stripe subpixels", 3440 x 1440 at 280 Hz, 0.2315 mm from pixel to pixel, 300 cd/m² typical and 1,300 at its peak, $799.99. Read from a copy of 2026-12-15. [Dell, Alienware 34 280Hz QD-OLED Gaming Monitor, AW3426DW](https://www.dell.com/en-us/shop/alienware-34-280hz-qd-oled-gaming-monitor-aw3426dw/apd/210-bwfr), read 2026-12-30.
- Three years of warranty that include burn-in. Two HDMI 2.1, one DisplayPort 1.4, USB-C with up to 15 W. [Dell, Alienware 34 280Hz QD-OLED Gaming Monitor, AW3426DW](https://www.dell.com/en-us/shop/alienware-34-280hz-qd-oled-gaming-monitor-aw3426dw/apd/210-bwfr), read 2026-12-30.

**Read elsewhere**

- "You will not see the pink and green fringing artifacts that appeared on earlier QD-OLED monitors." Text is like that of an LCD with as many pixels to the inch. 27% brighter than the model before in an ordinary picture, from around 250 to more than 300 cd/m², and the same price. [TechSpot, Dell Alienware AW3426DW review](https://www.techspot.com/review/3145-dell-alienware-aw3426dw/), read 2026-12-30.
- "Perfect text rendering with none of the fringing." About 110 pixels to the inch, as on the models before. [TFTCentral, Dell Alienware AW3426DW review](https://tftcentral.co.uk/reviews/dell-alienware-aw3426dw), read 2026-12-30.
- The lamps of the new panel stand "vertically like pillars", in place of "the typical triangular sub-pixel arrangement". [TFTCentral, Samsung Display's 34-inch panel with V-Stripe layout](https://tftcentral.co.uk/news/samsung-display-announce-mass-production-of-new-34-qd-oled-panel-with-v-stripe-sub-pixel-layout), read 2026-12-30.
- In the triangle green sits above red and blue. Letters get magenta "on upper surfaces" and green at the bottom. On the new layout nothing is left above and below, and a thin line at upright edges can still be seen in places, such as the rim of the screen. [PC Monitors, QD-OLED and WOLED fringing issues](https://pcmonitors.info/articles/qd-oled-and-woled-fringing-issues/), read 2026-12-30.
- "The green subpixel positioned above the red and blue subpixels." [CinemaConfig, QD-OLED triangular subpixel](https://cinemaconfig.com/reference/qd-oled-triangular-subpixel), read 2026-12-30.
- ClearType, the sharpening in Windows, works "by accessing the individual vertical color stripe elements in every pixel", red, green and blue. [Microsoft, ClearType overview](https://learn.microsoft.com/en-us/typography/cleartype/), read 2026-12-30.
- ClearType only knows red, green, blue. On the new panel the red stripe is a little taller than the green and the green than the blue. [heise online, OLED with true RGB](https://heise.de/-11127454), read 2026-12-30.
- ClearType "is unaware" of the triangle, and the lines at the top and bottom of letters stay in all of its modes. [GitHub, PowerToys issue 25595, on ClearType and QD-OLED](https://www.github.com/microsoft/PowerToys/issues/25595), read 2026-12-30.
- In the older QD-OLED triangle green sits above red and blue. A minority of monitors have their row the other way round, blue first. [PC Monitors, QD-OLED and WOLED fringing issues](https://pcmonitors.info/articles/qd-oled-and-woled-fringing-issues/), read 2026-12-31.

**Worked out from those**

- Round a capital E of 10 by 14 pixels there are 52 level pixel edges (10 + 8 + 8 above its bars, 8 + 8 + 10 below) and 28 upright ones (14 + 6 + 8): 80 in all. At 0.2315 mm to a pixel it is 2.3 mm wide. A 27-inch 4K monitor has 163 pixels to the inch.
- An edge counts as coloured when its three lamps don't end at the same distance from it. Sharpening evens out sideways distances for lamps that stand red, green, blue from left to right. This gives the triangle the benefit of the doubt: the pages read don't say that sharpening cleans its upright edges, only that it does not clean the others. The small difference in height on the new panel is left out.

**Chosen for this example**

- Which of red and blue is on the left in the triangle. The twin draws red there. It makes no difference to the count.
- The letters, their strokes of 2 pixels, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's second step rests on an inference: that sharpening cleans the upright edges on a triangle. No page read confirms it. The twin keeps the step, says that it favours the older panel, and rests the idea on the 52 level edges, which two pages do confirm.
- One page says that the new lamps are not all of the same height. The twin counts them as equal, because two reviews of this monitor see no coloured lines, and says so.
- The spec wanted each of the letter's edges in its real colour. The map has five colours with fixed meanings, so orange stands for a coloured line above or below the letter and yellow for one beside it. The names of the real colours are in the text.
- The spec's scaled E is a reading in millimetres, since a page can't know how large it is shown.
- The spec asked whether every 34-inch model has this panel. Only the AW3426DW was read; the AW3426DWM was not.
- No picture is compared: Dell shows none of the lamps.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the 80 edges are counted from the letter
- the trace is what the lamps say
- the colour of a line comes from the places of the lamps
- sharpening never cleans a level edge
- only a row that starts with red is clean for every letter
- no pixel is added
- the strip reads what the ledger says

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
