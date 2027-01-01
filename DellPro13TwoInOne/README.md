# DellPro13TwoInOne

A twin of Dell Pro 7 13 2-in-1. Its one idea: **A thin laptop with its memory soldered on: enough today and too little in year four, when nothing can be added, while its USB-C sockets come out with screws.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPro13TwoInOne.md`](../product_specs/DellPro13TwoInOne.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPro13TwoInOne        # backend :8355, frontend :5528
```

Trace endpoint: `GET /api/years` (7 steps, the last 5 of them the act, `years`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `open-and-nothing-to-add` (`#tour/open-and-nothing-to-add`); the beat before it, `running-short`, carries the question.

## The act

What the programs want, in GB. The rows add to the last column on every step.

| Step | Label | Wanted, and in memory | Wanted, and sent to the drive | Bought, and still spare | Not bought, and not missed | Counted up to 32 GB |
|---|---|---|---|---|---|---|
| 2 | Year 1, and plenty to spare | 12 | 0 | 4 | 16 | 32 |
| 3 | Year 3, and just enough | 16 | 0 | 0 | 16 | 32 |
| 4 | Year 4, and four are missing | 16 | 4 | 0 | 12 | 32 |
| 5 | The case is open, and there is nothing to add | 16 | 8 | 0 | 8 | 32 |
| 6 | The same year, ordered with 32 | 24 | 0 | 8 | 0 | 32 |

Under the map the reader sets "Memory you order" (3 choices) and "Wanted in year 1" (5 choices) and "How the need grows" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- From $2,301 with 16 GB of memory. 32 GB cost $540 more and 64 GB $1,610 more. All three are listed as "onboard". [Dell Pro 7 13 2-in-1 (P703260), US shop page](https://www.dell.com/en-us/shop/p/-/SPD/DELL-PRO-P703260-2-IN-1-LAPTOP/), read 2026-12-30.
- Starts at 1.38 kg, with a battery of 55.8 Wh and two USB-C ports with Thunderbolt 4. [Dell Pro 7 13 2-in-1 (P703260), US shop page](https://www.dell.com/en-us/shop/p/-/SPD/DELL-PRO-P703260-2-IN-1-LAPTOP/), read 2026-12-30.

**Read elsewhere**

- "Memory is soldered LPDDR5X-8533 in 16GB, 32GB, or 64GB." With that, the drive is "the main replaceable part inside". [StorageReview, Dell Pro 7 13 2-in-1 review](https://www.storagereview.com/review/dell-pro-7-13-2-in-1-review), read 2026-12-30.
- "Dell also made the USB-C ports replaceable, each held in place by Phillips screws." Six screws hold the bottom cover. [StorageReview, Dell Pro 7 13 2-in-1 review](https://www.storagereview.com/review/dell-pro-7-13-2-in-1-review), read 2026-12-30.
- The average laptop was sold with 10.5 GB in 2023 and 11.8 GB in 2024, 12% more. These are TrendForce's figures for what is sold, and not for what programs need. [Tom's Hardware on TrendForce's figures for laptop memory](https://www.tomshardware.com/laptops/analysts-say-average-laptop-ram-quota-will-reach-118gb-in-2024-up-12-year-on-year), read 2026-12-30.
- In November 2026 Microsoft wrote: "For many people, 8 GB is a great fit for the things they do every day." So the need may grow slowly, or not at all. [Windows Latest on Microsoft's advice about 8 GB](https://www.windowslatest.com/2026/11/04/microsoft-spent-two-years-telling-you-to-buy-16gb-of-ram-now-it-says-8gb-is-a-great-fit-for-windows-11-as-ram-prices-soar), read 2026-12-30.

**Worked out from those**

- $540 is 23.5% of $2,301. So the larger memory pays if the chance of having to replace the laptop early is more than about one in four. Spread over five years it is $108 a year.

**Chosen for this example**

- What the programs want: 12 GB in the first year, 14, 16, 20 and 24 in the fifth. That is about 19% more each year, faster than the market figure above.
- A laptop that is kept for five years, and the two buyers. When memory runs out, a computer moves parts of its work to the drive, which is much slower.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Year 4 was added between years 3 and 5, because the memory runs out there: 20 GB wanted, 16 there. The years 2 and 4 were filled in between the spec's figures.
- The spec asked for a measured source for the growth. TrendForce's figure for laptops sold, 12% a year, was found and is one of the choices in the "try it yourself" panel. By it 16 GB also run short in year 4, by about 1 GB.
- Microsoft's advice of November 2026 points the other way, so the twin says that the extra memory may turn out to be wasted money.
- Whether every processor can be had with every memory size, and what a new main board would cost in year 5, was not found. The twin says that Dell should be asked.
- The model's address on Dell's site was read in a stored copy whose order button was out of action that day, so the twin claims no stock.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the tally is 32 gb on every step
- the trace is the spec s table
- no more is in memory than was bought
- opening the case changes no memory
- sixteen run short in year four and thirty two never do
- the break even chance is about one in four

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
