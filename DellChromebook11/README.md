# DellChromebook11

A twin of Chromebook 11 C1126M. Its one idea: **A school laptop whose last update is fixed at June 2036 whenever you buy it: the ten years run in the shop and the store room too, so buying late buys less.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellChromebook11.md`](../product_specs/DellChromebook11.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellChromebook11        # backend :8261, frontend :5434
```

Trace endpoint: `GET /api/years` (7 steps, the last 5 of them the act, `years`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-clock-runs-in-the-box` (`#tour/the-clock-runs-in-the-box`); the beat before it, `next-door`, carries the question.

## The act

Google's ten years, in months. The rows add to the last column on every step.

| Step | Label | Gone before it was bought | Used in class | Still to come | From release to last day |
|---|---|---|---|---|---|
| 2 | A school buys the newer one | 7 | 0 | 113 | 120 |
| 3 | The school next door buys the older one | 19 | 0 | 101 | 120 |
| 4 | New in the box, three years on | 43 | 0 | 77 | 120 |
| 5 | Five years in class | 7 | 60 | 53 | 120 |
| 6 | The last day | 7 | 113 | 0 | 120 |

Under the map the reader sets "Model" (2 choices) and "Bought in January" (5 choices) and "You keep it for" (7 choices). The page looks up one of 70 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The C1126M costs $490 with 4 GB and $590 with 8 GB, without a touch screen. It weighs from 1.42 kg. [Dell, Chromebook 11 C1126M](https://www.dell.com/en-us/shop/p/-/SPD/DELLCHROMEBOOK11C11261M/), read 2026-12-30.
- The CC11260 costs $500 with 4 GB and $600 with 8 GB, without a touch screen. Its processor is an Intel N150. [Dell, Chromebook 11 CC11260](https://www.dell.com/en-us/shop/dell-laptops/spd/dellchromebook11cc11260), read 2026-12-30.
- The C1126M has a MediaTek Kompanio 540, an 11.6-inch screen, 64 GB of storage and a 45 Wh battery. [Dell Canada, Chromebook 11 C1126M](https://www.dell.com/en-ca/shop/cty/spd/dellchromebook11c1126m), read 2026-12-30.

**Read elsewhere**

- Chromebooks get updates "for 10 years from the platform release date", and not from the day they are bought. Read in a copy of the page stored on 2026-12-21. [Google, auto update policy for ChromeOS devices](https://support.google.com/chrome/a/answer/6220366), read 2026-12-30.
- Updates until June 2036 for the Chromebook 11 C1126M, June 2035 for the CC11260, June 2033 for the older Chromebook 3120. [Google, auto update policy for ChromeOS devices](https://support.google.com/chrome/a/answer/6220366), read 2026-12-30.
- After the last update a school's settings "may not work as intended, and technical support will not be provided". [Google, auto update policy for ChromeOS devices](https://support.google.com/chrome/a/answer/6220366), read 2026-12-30.
- The C1126M has no fan. Its memory is soldered in, and its owner can change the battery. [Starry Hope, Dell Chromebook 11 C1126M](https://www.starryhope.com/chromebooks/models/dell-chromebook-11-c1126m/), read 2026-12-30.
- Chromebooks "get automatic updates every four weeks". For models from before 2021 a school can choose the longer time itself. [Google, Chromebooks will get 10 years of automatic updates](https://blog.google/products-and-platforms/products/education/automatic-update-extension-chromebook/), read 2026-12-31.

**Worked out from those**

- Ten years before the last days lie June 2026 for the C1126M and June 2025 for the CC11260. So in January 2027 the first has 113 of its 120 months left and the second 101. At the prices above that is $4.34 and $4.95 for each month.

**Chosen for this example**

- The two schools, the dealer with old stock who still asks $490 in 2030, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The older CC11260 is not the cheaper one, as the spec supposed. Dell's American shop asks $500 for it and $490 for the C1126M with the same 4 GB. The second school buys it by its looks, and the cost at the end is another one: nobody pays you for the months you do not use, and the date does not promise that the laptop lasts.
- The purchase is in January 2027 and not in September 2026, because the prices were read in late December 2026. All counts moved by four months.
- The steps run in the order of the calendar, so the dealer's old stock in 2030 comes before the look at the first school in 2032.
- The tour asks how many months a boxed one from the dealer still has. The spec's question, whether the later date is worth more to someone who keeps a laptop for four years, is answered by the panel under the map and by the family among the buyers.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the months add to 120 on every step
- the last day never moves
- each month of waiting makes the rest dearer
- the dates are the ones on the page that is cited
- the strips show the ledger
- for a few years either model does

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
