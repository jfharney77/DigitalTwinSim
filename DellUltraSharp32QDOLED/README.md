# DellUltraSharp32QDOLED

A twin of UltraSharp 32 4K QD-OLED U3226Q. Its one idea: **A studio monitor with a colour meter in its lower edge that measures and corrects itself at night: the colours are no better than a careful person would get, but nobody has to remember to do it.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellUltraSharp32QDOLED.md`](../product_specs/DellUltraSharp32QDOLED.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellUltraSharp32QDOLED        # backend :8227, frontend :5400
```

Trace endpoint: `GET /api/night` (8 steps, the last 6 of them the act, `night`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `checked-while-nobody-watched` (`#tour/checked-while-nobody-watched`); the beat before it, `four-by-lunch`, carries the question.

## The act

What the studio knows about its screens, in screens. The rows add to the last column on every step.

| Step | Label | Checked and right | Checked and off | Not checked | All the screens in the studio |
|---|---|---|---|---|---|
| 2 | 200 hours later, all look fine | 0 | 0 | 12 | 12 |
| 3 | Someone goes round with a meter | 3 | 1 | 8 | 12 |
| 4 | At night every screen checks itself | 10 | 2 | 0 | 12 |
| 5 | The two that are off correct themselves | 12 | 0 | 0 | 12 |
| 6 | One screen stands upright | 11 | 0 | 1 | 12 |
| 7 | Who checks the meter? | 11 | 0 | 1 | 12 |

Under the map the reader sets "Screens in the studio" (6 choices) and "Who checks them" (4 choices) and "Screens turned upright" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- $2,599.99, with a built-in colorimeter. Dell Color Management software lets a company calibrate many of these monitors from one place. [Dell shop page, UltraSharp 32 4K QD-OLED Monitor U3226Q](https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-32-4k-qd-oled-monitor-u3226q/u3226q/-), read 2026-12-30.
- 300 nits of brightness, 1,000 at the peak. Thunderbolt 4, two HDMI 2.1, one DisplayPort 1.4, a network port and USB. [Dell shop page, UltraSharp 32 4K QD-OLED Monitor U3226Q](https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-32-4k-qd-oled-monitor-u3226q/u3226q/-), read 2026-12-30.

**Read elsewhere**

- The schedule is "Every 200 Hours" or daily, weekly, monthly or quarterly. It can start by itself when the monitor goes into standby. [Dell U3226Q user's guide, a copy on a shop's site](https://itworkshop.lv/documents/catalog/2404214/other-digital-assets-e776935cf604516271721ad9a6da48a6.pdf), read 2026-12-30.
- The meter warms up for 20 or 30 minutes. A calibration takes about 6 minutes in Express and about 30 in Comprehensive. [Dell U3226Q user's guide, a copy on a shop's site](https://itworkshop.lv/documents/catalog/2404214/other-digital-assets-e776935cf604516271721ad9a6da48a6.pdf), read 2026-12-30.
- With Auto Recalibrate on, the monitor corrects itself when the color error (Delta E 2000) is above 2, and warns if it is still off "after 3 recalibration attempts". [Dell U3226Q user's guide, a copy on a shop's site](https://itworkshop.lv/documents/catalog/2404214/other-digital-assets-e776935cf604516271721ad9a6da48a6.pdf), read 2026-12-30.
- "Calibration in Portrait Mode is not supported." The meter has a Default and a Correlated profile. [Dell U3226Q user's guide, a copy on a shop's site](https://itworkshop.lv/documents/catalog/2404214/other-digital-assets-e776935cf604516271721ad9a6da48a6.pdf), read 2026-12-30.
- The meter pivots out of the lower edge and measures one point near the bottom of the panel. No computer has to be connected. With Dell's software it can be compared with a better meter from another maker. [Expert Reviews, Dell UltraSharp U3226Q review](https://www.expertreviews.co.uk/technology/monitors/dell-ultrasharp-u3226q-review), read 2026-12-30.
- "The colorimeter is measuring only one tiny spot on the bottom of the panel." [ITPro, Dell UltraSharp U3226Q monitor review](https://www.itpro.com/uk/hardware/monitors/dell-ultrasharp-u3226q-monitor-review-qd-oled-goes-pro), read 2026-12-30.
- This reviewer found no more than 1.5% difference in brightness across the whole panel of one monitor. [Expert Reviews, Dell UltraSharp U3226Q review](https://www.expertreviews.co.uk/technology/monitors/dell-ultrasharp-u3226q-review), read 2026-12-30.
- How good the built-in meter is "will only reveal themselves after months or years of use", says a reviewer of its strengths and flaws. [PCWorld, Dell UltraSharp 32 U3226Q review](https://www.pcworld.com/article/3100082/dell-ultrasharp-32-u3226q-review.html), read 2026-12-30.

**Worked out from those**

- The shortest session that corrects anything is 26 minutes: 20 to warm up and 6 to calibrate. The guide gives no time for a check alone.
- 200 hours are 25 working days of eight hours, so ten rounds a year at 250 working days.

**Chosen for this example**

- Twelve screens, one in six of them off after 200 hours, and an hour of a person's time for each screen. No figure for how fast such a panel drifts was found.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked who checks the meter. A review says Dell's software can compare it with a better one from another maker, and the guide's Correlated profile fits that. A sixth step shows it, in place of the spec's claim that nobody ever checks the meter.
- Dell's labelled front view is only in a PDF, so the page has no picture to compare with.
- One review puts the meter in the top edge. Three other reviews have it at the bottom, and so does the map.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the steps read as the spec has them
- every screen is in exactly one row
- a screen is put right within three tries or stays off
- a session that corrects is never shorter than 26 minutes
- an upright screen is never counted as checked
- by hand and by night find the same screens off
- the desks drawn are the screens counted

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
