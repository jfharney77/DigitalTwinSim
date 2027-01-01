# DellIDRACHeatAllowance

A twin of iDRAC inlet temperature history. Its one idea: **A server that keeps a book of the last year's warm hours: one hour in ten may be warmer than usual and one in a hundred hotter still, and no single hour is ever the mistake.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIDRACHeatAllowance.md`](../product_specs/DellIDRACHeatAllowance.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIDRACHeatAllowance        # backend :8389, frontend :5562
```

Trace endpoint: `GET /api/warm-year` (8 steps, the last 6 of them the act, `warm-year`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-hour-was-forbidden` (`#tour/no-hour-was-forbidden`); the beat before it, `over-the-second-line`, carries the question.

## The act

Air at the server's inlet, the last twelve months, in hours. The rows add to the last column on every step.

| Step | Label | Below 42 °C | Between 42 and 47 °C | Above 47 °C | Twelve months |
|---|---|---|---|---|---|
| 2 | A year with the cooling machine | 8,760 | 0 | 0 | 8,760 |
| 3 | The machine is off, and June is over | 8,260 | 500 | 0 | 8,760 |
| 4 | A warning is written | 8,059 | 701 | 0 | 8,760 |
| 5 | A heat wave | 7,980 | 740 | 40 | 8,760 |
| 6 | The allowance is used up | 7,884 | 805 | 71 | 8,760 |
| 7 | The only cure is time | 8,384 | 305 | 71 | 8,760 |

Under the map the reader sets "Hours between 42 and 47 °C" (9 choices) and "Hours above 47 °C" (6 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The guide to iDRAC9 still has chapters called "Viewing historical temperature data" and "Checking the system for Fresh Air compliance". Their text wouldn't load, so the numbers here are iDRAC8's. [Dell, iDRAC9 User's Guide 7.xx, contents](https://www.dell.com/support/manuals/ar-jo/xc7525-core/idrac9_7.xx_ug/triggers), read 2026-12-30.
- The guide to iDRAC10, the chip in today's servers, lists the same chapters. Their text wasn't read either. [Dell, iDRAC10 User's Guide 1.20.xx, contents](https://www.dell.com/support/manuals/en-in/idrac10-lifecycle-controller-v2-xx-series/idrac10_1.20.xx_ug/iDRAC10-Version-120xx-Users-Guide), read 2026-12-30.

**Read elsewhere**

- The management chip counts the time above 42 and above 47 °C at the server's air inlet. "These values correspond to 40ºC and 45ºC fresh air limits with 2ºC margin for accuracy." [Dell iDRAC8 User's Guide at ManualsLib, page 105](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=105), read 2026-12-30.
- A system may spend 10% of twelve months above the first line and 1% above the second. [Dell iDRAC8 User's Guide at ManualsLib, page 105](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=105), read 2026-12-30.
- Four messages: a warning at 8% and a critical event at 10% for the first line, a warning at 0.8% and a critical event at 1% for the second, each "in the last 12 months". [Dell iDRAC8 User's Guide at ManualsOnline, page 114](https://tv.manualsonline.com/manuals/mfg/dell/idrac8.html?p=114), read 2026-12-30.
- It counts only while the server has power, keeps up to seven years, and reading it takes an Enterprise licence. [Dell iDRAC8 User's Guide at ManualsLib, page 104](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=104), read 2026-12-30.
- "The logged temperature data can be cleared only before shipping from the factory." [Dell iDRAC8 User's Guide at ManualsLib, page 105](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=105), read 2026-12-30.
- For a PowerEdge R760 of class A4: 5 to 35 °C all the time, 35 to 40 °C for 10% of the yearly running time, 40 to 45 °C for 1%. The two papers don't quite fit: the R760's 10% begins at 35 °C, and the chip's counting at 42. [Dell PowerEdge R760 manual at Manual Owl, page 39](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=39), read 2026-12-30.
- In 2011 Dell put it as 900 hours a year at 40 °C and 90 hours at 45 °C. [InfoWorld, Dell warranties servers for fresh-air cooling, 2011](https://www.infoworld.com/article/2272567/dell-warranties-servers-for-fresh-air-cooling-2.html), read 2026-12-30.

**Worked out from those**

- A year has 8,760 hours, so 10% are 876 and 1% is 87.6. The warnings come at 700.8 hours and at 70.1. An hour above 47 °C is also above 42 °C, so it counts for both.

**Chosen for this example**

- The weather: 500 warm hours in June, 201 in July, 79 in a heat wave with 40 of them above 47 °C, and 96 in September with 31 above. The two buyers are made up too.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A step was added after the allowance is used up: the next June passes, and last year's hours leave the book. It shows the only thing that helps, and that the second warning stays.
- The spec asked whether iDRAC10 still keeps this book. The contents of its guide list the chapter, so the twin says so, and says that the chapter itself wasn't read.
- The R760's paper and the chip's guide count from different temperatures. The twin follows the chip's guide and puts the difference in the facts.
- Still open: what follows from a used-up allowance. No page was found that says, so the twin says only that a message is written.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a year is the total on every step
- the lines are the limits and the margin
- a hot hour counts for both
- the warning comes at eight tenths and before the critical event
- the story reaches the allowance exactly and an old june leaves it
- the drawn year always has 365 squares

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
