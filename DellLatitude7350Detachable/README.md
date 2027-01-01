# DellLatitude7350Detachable

A twin of Latitude 7350 Detachable. Its one idea: **A tablet with its processor behind the glass that works faster on a table than in your hands: a back that is fine for a table is too hot for a palm, so the chip is held back.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellLatitude7350Detachable.md`](../product_specs/DellLatitude7350Detachable.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellLatitude7350Detachable        # backend :8299, frontend :5472
```

Trace endpoint: `GET /api/develop` (7 steps, the last 5 of them the act, `develop`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `two-hands-cost-a-third` (`#tour/two-hands-cost-a-third`); the beat before it, `a-third-done`, carries the question.

## The act

The job, in photos, in photos. The rows add to the last column on every step.

| Step | Label | Done on the table | Done in your hands | Left | All that have to be worked out |
|---|---|---|---|---|---|
| 2 | The job begins on the table | 0 | 0 | 300 | 300 |
| 3 | Forty minutes on the table | 100 | 0 | 200 | 300 |
| 4 | An hour in two hands | 100 | 100 | 100 | 300 |
| 5 | Back on its leg | 150 | 100 | 50 | 300 |
| 6 | Finished after two hours and twenty minutes | 200 | 100 | 0 | 300 |

Under the map the reader sets "In your hands" (6 choices) and "The table is faster by" (3 choices) and "Photos in the job" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The same 51%, with the same note. Dell doesn't say what it compared with, and it doesn't say how the machine tells one mode from the other. [Dell, announcement of the new Latitude AI PCs](https://www.dell.com/en-us/blog/dell-technologies-announces-new-latitude-ai-pcs), read 2026-12-30.
- From 0.79 kg without the keyboard, with a 46.5 Wh battery. The page showed $2,833 and a button to buy when it was stored on 2026-12-14. A Core Ultra 7 was $300 more and a long-life battery $20. [Dell US shop, Latitude 7350 Detachable](https://www.dell.com/en-us/shop/p/spd/latitude7350det), read 2026-12-30.
- In Australia the page says that the product "is no longer available", and the pages for Britain and New Zealand say the same. [Dell Australia shop, Latitude 7350 Detachable](https://www.dell.com/en-au/shop/dell-laptops/latitude-7350-detachable/spd/latitude-13-7350-detachable-laptop), read 2026-12-30.

**Read elsewhere**

- "Intelligent thermal modes that ensure your device runs up to 51% faster in laptop mode, 37% quieter in tablet mode, and up to 5C cooler in tablet mode." The note says only: based on internal analysis, January 2024. [Dell's data sheet for the Latitude 7350 Detachable, at a dealer](https://inquirecontent2.ingrammicro.com/Additional-pdf9/1081065573.pdf), read 2026-12-30.
- Two fans, and extra air intakes under the leg that are open when the leg is out. A flat heat spreader, called a vapor chamber, with the Core Ultra 7. The keyboard is optional. [Dell's data sheet for the Latitude 7350 Detachable, at a dealer](https://inquirecontent2.ingrammicro.com/Additional-pdf9/1081065573.pdf), read 2026-12-30.
- The long-life battery is made for 1,000 charges and has a three-year warranty. Dell's software has four fan settings: optimized, cool, quiet and ultra performance. [Dell's data sheet for the Latitude 7350 Detachable, at a dealer](https://inquirecontent2.ingrammicro.com/Additional-pdf9/1081065573.pdf), read 2026-12-30.
- In the fast setting the processor took 30 W, reached 91 degrees after about a minute and then settled at 17 W. In the balanced setting it settled at 13 W, with less noise. The review didn't compare table and hands. [Notebookcheck, review of the Latitude 7350 Detachable](https://www.notebookcheck.net/Core-Ultra-7-164U-performance-debut-Dell-Latitude-7350-Detachable-review.885931.0.html), read 2026-12-30.
- Nearly ten hours in an office test. [StorageReview, review of the Latitude 7350 Detachable](https://www.storagereview.com/review/dell-latitude-7350-detachable-review-flexibility-on-the-go), read 2026-12-30.
- The leg makes it hard to use on a lap. [TechRadar, review of the Latitude 7350 Detachable](https://www.techradar.com/pro/dell-latitude-7350-detachable-review), read 2026-12-28.
- The owner's manual says that the tablet powers the keyboard when it is attached. So the battery this page speaks of is the tablet's. [Dell Latitude 7350 Detachable Owner's Manual, page 14 (copy at ManualOwl)](https://www.manualowl.com/m/Dell/Latitude-7350-Detachable/Manual/731190?page=14), read 2026-12-31.
- The keyboard holds on with magnets. [StorageReview, review of the Latitude 7350 Detachable](https://www.storagereview.com/review/dell-latitude-7350-detachable-review-flexibility-on-the-go), read 2026-12-31.

**Worked out from those**

- 300 photos at 150 an hour take 2 hours, and at 100 an hour 3 hours. 40 minutes at 150, 60 at 100 and 40 at 150 make 100 photos each, together 2 hours and 20 minutes.

**Chosen for this example**

- The 300 photos, and 150 and 100 an hour. The ratio of 1.5 is Dell's best case, rounded down, and read as this tablet against itself.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- What the 51% is measured against is still open. Dell names it in one sentence with "quieter in tablet mode", so the twin reads it as the same tablet in its two modes, and says that this is a reading.
- The spec has the tablet notice that it is held. No page says how it chooses the mode, so the twin leaves that open.
- Dell's sheet adds two things that carry the idea: the back stays up to 5 degrees cooler in tablet mode, and extra air intakes open under the leg. Both are on the map.
- The tablet is no longer sold in Britain, Australia and New Zealand. It was still offered in the United States in December 2026.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- done and left make the job on every step
- the speed depends on the place and on nothing else
- the factor is not above dells best case
- two hours on the table three in the hands and two twenty mixed
- the keyboard changes nothing
- in the hands it is never the louder of the two
- the chart is lower in the hands
- a small job never shows the difference

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
