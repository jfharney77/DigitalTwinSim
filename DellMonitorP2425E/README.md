# DellMonitorP2425E

A twin of Dell Pro 24 Plus 16:10 P2425E. Its one idea: **An office monitor with 1,200 lines where its sister has 1,080: menus take the same number of lines on both, so all of the extra goes to the page, and a film gets two black bars.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMonitorP2425E.md`](../product_specs/DellMonitorP2425E.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMonitorP2425E        # backend :8308, frontend :5481
```

Trace endpoint: `GET /api/window` (7 steps, the last 5 of them the act, `window`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `menus-pay-once` (`#tour/menus-pay-once`); the beat before it, `the-flatter-one`, carries the question.

## The act

Where the taller screen's lines go, in lines. The rows add to the last column on every step.

| Step | Label | Menus and buttons | Your table or picture | Black, or not there | Lines of the taller screen |
|---|---|---|---|---|---|
| 2 | A table on the flatter screen | 240 | 840 | 120 | 1,200 |
| 3 | The same table on the taller one | 240 | 960 | 0 | 1,200 |
| 4 | A film, and two black bars | 0 | 1,080 | 120 | 1,200 |
| 5 | A call, with the buttons underneath | 120 | 1,080 | 0 | 1,200 |
| 6 | Larger letters take it all back | 300 | 900 | 0 | 1,200 |

Under the map the reader sets "Lines that menus take" (5 choices) and "Size of everything" (6 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The P2425E has 1,920 x 1,200 dots at 100 Hz on 24.07 inches. Its glass shows 518.4 x 324 mm, and a dot is 0.270 mm. [Dell Pro 24 Plus 16:10 USB-C Hub Monitor, P2425E, US product page](https://www.dell.com/en-us/shop/p/APD/210-BLXD/), read 2026-12-30.
- Its flatter sister, the P2425H, has 1,920 x 1,080 dots at 100 Hz on 23.8 inches. Its glass shows 527.04 x 296.46 mm, and a dot is 0.2745 mm. [Dell Pro 24 Plus Monitor, P2425H, British product page](https://www.dell.com/en-uk/shop/dell-24-monitor-p2425h/apd/210-bmff/), read 2026-12-30.
- One USB-C cable brings the picture and gives a laptop up to 90 W. The monitor itself uses 15 W in ordinary use and 190 W at the very most. [Dell Pro 24 Plus 16:10 USB-C Hub Monitor, P2425E, US product page](https://www.dell.com/en-us/shop/p/APD/210-BLXD/), read 2026-12-30.
- $349.99 in the United States, where the page said "currently unavailable" in the middle of December. [Dell Pro 24 Plus 16:10 USB-C Hub Monitor, P2425E, US product page](https://www.dell.com/en-us/shop/p/APD/210-BLXD/), read 2026-12-30.
- It could be put in the basket in Britain in late November, for £188.40 with tax. [The same monitor on Dell's British shop](https://www.dell.com/en-uk/shop/dell-pro-24-plus-16-10-usb-c-hub-monitor-p2425e/apd/210-bmjf/monitors-monitor-accessories), read 2026-12-30.
- The flatter P2425H stood at £134.32 with tax on the British page in late December, without stock. [Dell Pro 24 Plus Monitor, P2425H, British product page](https://www.dell.com/en-uk/shop/dell-24-monitor-p2425h/apd/210-bmff/), read 2026-12-30.

**Read elsewhere**

- A sheet of A4 is 210 x 297 mm. [Markus Kuhn, University of Cambridge, International standard paper sizes](https://www.cl.cam.ac.uk/~mgk25/iso-paper.html), read 2026-12-31.
- A row of an Excel table is about 15 points high at the ordinary size. At 96 dots to the inch that is 20 lines. [Microsoft Q&A, Excel row height logic calculation](https://learn.microsoft.com/en-us/answers/questions/257675/excel-row-height-logic-calculation), read 2026-12-31.

**Worked out from those**

- 1,200 less 240 leaves 960 lines, or 48 rows. 1,080 less 240 leaves 840, or 42 rows. So 11.1% more lines give 14.3% more rows. A sheet of A4 needs 297 / 0.270 = 1,100 lines. A film needs 1,920 x 9 / 16 = 1,080, which leaves 120. The taller glass is 9 mm narrower and 28 mm higher.

**Chosen for this example**

- The film and the colleague's screen are 16 wide to 9 high.
- The menus of a program and the bar with the clock take 240 lines together at the ordinary size of letters. It depends on the program. Count yours and try it under the map.
- The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Menus take 240 lines here and 200 in the spec. With 240 every part of the screen is a whole number of table rows at 100% and at 125%, so the map can draw one stripe for each row. The gain is then 14.3% and not 13.6%, and at 125% there are 36 rows and not 38.
- The sheet of A4 stands between the two screens as a yardstick, because it is too wide to be drawn in front of both.
- How many lines menus really take is still open. Nobody has measured it for this twin.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for 1200 lines
- menus take the same on both screens at every size
- all the extra lines go to the table
- a film is never larger on the taller screen
- rows are never rounded up
- larger letters use the gain up at 110 percent
- a sheet of a4 fits one glass and not the other
- the map draws heights to one scale

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
