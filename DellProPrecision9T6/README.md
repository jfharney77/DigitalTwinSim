# DellProPrecision9T6

A twin of Dell Pro Precision 9 T6. Its one idea: **A tower with room for five 300 W graphics cards and a supply that gives its 2,400 W only from 200 V up: at an American office's 120 V it gives 1,500 W, which feeds three of the five.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProPrecision9T6.md`](../product_specs/DellProPrecision9T6.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProPrecision9T6        # backend :8257, frontend :5430
```

Trace endpoint: `GET /api/outlet` (8 steps, the last 5 of them the act, `outlet`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-wall-counts-the-cards` (`#tour/the-wall-counts-the-cards`); the beat before it, `the-second-line`, carries the question.

## The act

The cards there is room for, in cards. The rows add to the last column on every step.

| Step | Label | Fed at full load | Put in, and not covered | Left out | Room for 5 of 300 W |
|---|---|---|---|---|---|
| 3 | An office in Denver | 3 | 0 | 2 | 5 |
| 4 | The fourth card all the same | 3 | 1 | 1 | 5 |
| 5 | An electrician, and 208 volts | 5 | 0 | 0 | 5 |
| 6 | A trade fair in Tokyo | 2 | 0 | 3 | 5 |
| 7 | On to Frankfurt | 5 | 0 | 0 | 5 |

Under the map the reader sets "Volts at the outlet" (5 choices) and "Cards" (3 choices) and "Processor" (2 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The 2,400 W supply gives 1,200 W at 90 to 114 volts, 1,500 W at 115 to 199 and 2,400 W at 200 to 264. It draws 16 A at most. [Dell Pro Precision 9 T6 Setup and Specifications, power ratings](https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t6260-desktop/dell-pro-precision-9-tower-t6-pw9t6260_ss/power-ratings?guid=guid-e5fb9ee0-0654-4bd8-ae15-2302bc5307aa&lang=en-us), read 2026-12-30.
- Dell's cooling plan allows 1,500 W of graphics cards and a processor of 350 W. The same page says that at low voltage the power is reduced and that the budget has to take the voltage into account. [Dell Pro Precision 9 T6 Setup and Specifications, thermal solution matrix](https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t6260-desktop/dell-pro-precision-9-tower-t6-pw9t6260_ss/thermal-solution-configuration-matrix?guid=guid-0a520914-7aac-4069-a149-a69f12a56aad&lang=en-us), read 2026-12-30.
- Room for two cards of 600 W, five of 300 or seven of 50. A 72-litre tower with up to 15 slots. [Dell Pro Max and Precision desktop brochure](https://www.delltechnologies.com/asset/en-nz/products/workstations/briefs-summaries/dell-pro-max-and-precision-desktop-brochure.pdf), read 2026-12-30.
- From $7,979. The American cord chosen by default is for 250 volts and 20 A. One for 125 volts and 20 A can be had at the same price. The 96 GB card of 300 W is offered up to three at a time. [Dell Pro Precision 9 T6, Dell shop](https://www.dell.com/en-us/shop/desktop-computers/spd/dellproprecision9t6pw9t6260), read 2026-12-30.
- Five cards of 300 W are offered in Britain, with 72 GB each. The cord there is for 250 volts and 13 A. [Dell Pro Precision 9 T6, Dell shop in Britain](https://www.dell.com/en-gb/shop/workstation/spd/dellproprecision9t6pw9t6260), read 2026-12-30.

**Read elsewhere**

- Processors from 18 cores and 200 W to 86 cores and 350 W, 16 memory slots, 31 to 53 kg. [StorageReview, Dell expands professional workstation portfolio](https://www.storagereview.com/news/dell-expands-professional-workstation-portfolio-with-new-precision-and-pro-max-systems), read 2026-12-30.
- The supply passes on 92% of what it takes from the wall at half load. [ManualHarbor, Dell Pro Precision 9 T6, from the Energy Star list](https://manualharbor.com/computers/dell/pro-precision-9-t6-pw9t6260), read 2026-12-30.
- Over three hours or more an American circuit of 15 A should carry no more than 12, and one of 20 A no more than 16. That is 80% of what is printed on it, by the electrical code. [HomeServe, How much can you plug into one outlet?](https://www.homeserve.com/blog/home-improvement/overloaded-outlet/), read 2026-12-31.

**Worked out from those**

- Without cards the computer wants 350 + 150 = 500 W. At 1,500 W that leaves 1,000, enough for three cards of 300. At 1,200 it leaves 700, enough for two. At 2,400 it leaves 1,900, enough for all five.
- With three cards 1,400 W are asked for, about 1,522 at the wall, or 12.7 A at 120 volts. With five it is 2,000 W, about 2,174 at the wall, and 10.5 A at 208 volts.

**Chosen for this example**

- 110 volts in the panel stands for a weak line in an office. How far the voltage really sinks depends on the building.
- 150 W for memory, drives, fans and board, every part at its full power at once, and the journey from Denver to Tokyo and Frankfurt.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The table of volts and watts is now read from Dell's own manual and not from a news article. The figures agree; the lowest range starts at 90 volts and the highest ends at 264.
- The spec let the computer switch off when a fourth card is put in at 120 volts. What the T6 really does then is not published: it may refuse, slow down or switch off. The twin shows 200 W too many and says that this is open. The ledger counts cards the supply covers, not cards that run.
- The spec gave five cards 480 GB of memory. Dell's shop offers the 96 GB card only up to three at a time, so that sum was left out. Five cards of 300 W are offered with 72 GB each.
- The circuit matters as well as the voltage. Dell's 125 volt cord is for a 20 A outlet, which has a different socket from the ordinary 15 A one. The twin puts the Denver office on such a circuit.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- five cards are the total on every step
- the supply steps at 115 and 200 volts and nowhere between
- the number of cards follows from volts and watts
- a fourth card is 200 watts too many
- small cards run on every outlet
- two of 600 need 200 volts
- the wall gives more than arrives and never over 16 amperes
- a smaller processor buys no card on an american outlet

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
