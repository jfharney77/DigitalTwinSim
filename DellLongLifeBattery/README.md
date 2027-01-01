# DellLongLifeBattery

A twin of Dell Long Life Cycle battery. Its one idea: **A second laptop battery for $20 more that holds no more than the ordinary one: nothing to notice in the first year, and in the third it still lasts a working day, on figures that are only partly Dell's.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellLongLifeBattery.md`](../product_specs/DellLongLifeBattery.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellLongLifeBattery        # backend :8359, frontend :5532
```

Trace endpoint: `GET /api/wear` (8 steps, the last 6 of them the act, `wear`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `same-size-other-years` (`#tour/same-size-other-years`); the beat before it, `three-years-on`, carries the question.

## The act

Where the 55.8 Wh of the new pack are, in Wh. The rows add to the last column on every step.

| Step | Label | Used in the working day | Left over in the evening | Gone for good | What it held when new |
|---|---|---|---|---|---|
| 2 | The first day | 40 | 15.8 | 0 | 55.8 |
| 3 | After a year | 40 | 7.6 | 8.2 | 55.8 |
| 4 | After two years | 39.4 | 0 | 16.4 | 55.8 |
| 5 | After three years, the ordinary pack | 31.2 | 0 | 24.6 | 55.8 |
| 6 | After three years, the long-life pack | 40 | 6.6 | 9.2 | 55.8 |
| 7 | The laptop that goes back after a year | 40 | 12.7 | 3.1 | 55.8 |

Under the map the reader sets "Pack" (2 choices) and "Full charges a year" (5 choices) and "Age" (5 choices). The page looks up one of 50 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On the order form of the Pro 7 13 2-in-1: a battery of 55.8 Wh, and for $20.00 more a "Long lifecycle battery, 3-year limited hardware warranty". [Dell Pro 7 13 2-in-1, product page](https://www.dell.com/en-us/shop/p/-/SPD/DELL-PRO-P703260-2-IN-1-LAPTOP/), read 2026-12-30.
- Dell's own number for the long-life pack: it is "designed to undergo 1,000 charge and recharge cycles". [Dell, What is a computer battery?](https://www.dell.com/en-us/lp/hmc-battery-chromebook-modal), read 2026-12-30.
- How much is left after them stands on no product page that was found. In 2017 a Dell employee wrote in Dell's forum that such a pack would "maintain 75% capacity" after 1,000 charges, which with a charge each day is about three years. [Dell Community, Long Life Cycle Polymer battery option, 2017](https://www.dell.com/community/Laptops-General/Long-Life-Cycle-Polymer-battery-option/td-p/5174969), read 2026-12-30.
- The ordinary pack's 300 charges are a customer's words in Dell's forum: "1000 cycles (against 300 cycles for the standard battery)". [Dell Community, Precision Long Cycle Life battery, 2020](https://www.dell.com/community/en/conversations/precision-mobile-workstations/precision-long-cycle-life-battery/647f8ee8f4ccf8a8defe018c), read 2026-12-30.
- Most of Dell's laptop batteries have one year of warranty, and those with Long Life or Long Cycle Life in the name have three. An Extended Battery Service of one, two or three years can be bought with the laptop or within its first year. [Dell support, Laptop battery warranty](https://www.dell.com/support/kbdoc/en-us/000123808/battery-faqs), read 2026-12-30.
- Ordinary users "will likely notice a reduced runtime after 18 to 24 months". Dell suggests a new battery when the running time is less than half of what it was. ExpressCharge "reaches 80% charge in about one hour". [Dell support, Laptop battery, frequently asked questions](https://www.dell.com/support/kbdoc/en-uk/000175212), read 2026-12-30.
- Both kinds can have the same size and the same fast charging: the Latitude 7440 was listed with 57 Wh, with and without Long Lifecycle, both with ExpressCharge. [Latitude 7440 technical guidebook](https://delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/technical-support/latitude-7440-technical-guidebook.pdf), read 2026-12-30.
- A replacement battery isn't cheap: the one for two older Latitudes, with 39 Wh, is listed at $156.24, with one year of warranty. [Dell 3-cell 39 Wh replacement battery](https://www.dell.com/en-us/shop/p/APD/CPX-YJ9RP/), read 2026-12-30.

**Read elsewhere**

- A news site found the same 300 on a specification list of the Dell XPS 15 in 2020. That 80 percent is left by then is the site's explanation, not Dell's. [Notebookcheck, The new Dell XPS 15's battery is rated for 300 cycles](https://www.notebookcheck.net/The-new-Dell-XPS-15-s-battery-is-rated-for-300-cycles-and-apparently-that-s-ok.466422.0.html), read 2026-12-30.

**Worked out from those**

- The ordinary pack loses 20 percent in 300 charges, which at 220 charges a year is 8.2 Wh a year. The long-life pack loses 25 percent in 1,000, or 3.1 Wh a year. After three years 31.2 are left in the one and 46.6 in the other, and the working day needs 40.

**Chosen for this example**

- The whole decline over the years. The twin takes it that a pack loses the same with every charge and nothing by lying still. Real packs also age with time and heat, so the two would lie closer together in a laptop that is seldom unplugged.
- The working day of 40 Wh away from a socket, 5 watts on average, and one full charge on each of 220 working days, because the evening uses up what is left. The two customers as well.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had only a customer's word for the 1,000 charges. Dell says it itself on a page about batteries, so the twin takes it from there.
- The spec assumed that 80 percent is left after 1,000 charges. A Dell employee wrote 75 percent in 2017, so the twin uses that. After three years the long-life pack then holds 46.6 Wh and not 48.4, and runs 9.3 hours and not 9.7.
- The ordinary pack's 300 charges still come from a customer and a news site, and the 80 percent after them only from the news site. The page says so.
- Fast charging is no longer a difference: a guidebook of 2023 lists it for both kinds in the same laptop. Dell's page of the Pro 7 names no size for the long-life pack itself.
- The tour's question has to come just before the step that makes the claim, so it asks about the third year and not about the first day. The first day has a stop of its own.
- A last step was added for a laptop that goes back after a year, because that is where the $20 buy nothing.
- PhysicsClient's ageing model wasn't used. It counts time as well as charges, but it would need numbers for both packs that nobody gives.
- The shop page came from a stored copy of 13 December 2026, and some of the other pages from stored copies too.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the new pack is the total on every step
- at zero charges the packs are equal in every figure
- the steps say what the arithmetic says
- a pack has its rated share left after its rated charges
- the day never uses more than it needs
- after one year neither pack falls short
- the drawn squares are one pack
- the weak facts are marked

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
