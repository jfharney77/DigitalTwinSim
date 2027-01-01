# DellTrustedUpdateExperience

A twin of Dell Trusted Update Experience. Its one idea: **Dell's updates for a PC come together on one known day a month: twelve repairs cost one restart, and a repair that is finished early waits for the date while the hole it closes stays open.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellTrustedUpdateExperience.md`](../product_specs/DellTrustedUpdateExperience.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellTrustedUpdateExperience        # backend :8297, frontend :5470
```

Trace endpoint: `GET /api/month` (7 steps, the last 5 of them the act, `month`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `twelve-parcels-one-restart` (`#tour/twelve-parcels-one-restart`); the beat before it, `finished-early`, carries the question.

## The act

The days of the story, in days. The rows add to the last column on every step.

| Step | Label | No hole known | Hole open | Hole closed | Still to come | From one date to the Friday after the next |
|---|---|---|---|---|---|---|
| 2 | A hole becomes known | 10 | 0 | 0 | 21 | 31 |
| 3 | The repair is finished, and waits | 10 | 4 | 0 | 17 | 31 |
| 4 | The second Tuesday comes | 10 | 18 | 0 | 3 | 31 |
| 5 | Twelve parcels, one restart | 10 | 21 | 0 | 0 | 31 |
| 6 | The same hole, judged dangerous | 10 | 4 | 17 | 0 | 31 |

Under the map the reader sets "The hole becomes known" (6 choices) and "Until the next second Tuesday" (2 choices) and "The way to the PC" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Updates are released on the Dell Support site on the second Tuesday of every month." [Dell support article 000197092, Drivers and Downloads Update Release Schedule](https://www.dell.com/support/kbdoc/000197092), read 2026-12-30.
- They "will generally appear" in Dell's update programs on the second Friday, and in the catalog for companies generally on the fourth Tuesday. BIOS and drivers go to Windows Update at the same time. [Dell support article 000197092, Drivers and Downloads Update Release Schedule](https://www.dell.com/support/kbdoc/000197092), read 2026-12-30.
- "Dell reserves the right to release updates at any time for issues that present a significant risk." [Dell support article 000197092, Drivers and Downloads Update Release Schedule](https://www.dell.com/support/kbdoc/000197092), read 2026-12-30.
- Months for functions and months for security take turns. Updates are checked against each model of PC. [Dell Trusted Update Experience white paper](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/industry-market/dell-trusted-update-experience-white-paper.pdf), read 2026-12-30.
- "A survey conducted by Kaspersky in 2021 found that 50% of respondents postpone installing updates." [Dell Trusted Update Experience white paper](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/industry-market/dell-trusted-update-experience-white-paper.pdf), read 2026-12-30.
- It works for every PC that Dell still supports. [Dell's blog, A simplified way to update PCs](https://www.dell.com/en-us/blog/a-simplified-way-to-update-pcs/), read 2026-12-30.

**Worked out from those**

- From one second Tuesday to the next are 28 or 35 days. A second Friday that comes three days after the Tuesday is only possible after 28. After 35 days it always falls four days before the Tuesday, so Dell's "generally" has to be read there as the Friday after. This twin does that.
- That a finished repair waits for the date follows from the calendar. Dell doesn't publish how long one really waits, or how often it lets one out early.

**Chosen for this example**

- The story: a hole known on day 10, its repair finished on day 14, twelve repairs in the month, and a restart for each if they came one by one. The dates are January 12 to February 12, 2027.
- In an emergency the repair is taken to reach the update program and the PC on the day it is finished.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The story runs over 31 days and not 38. The spec used a month of 35 days with a Friday three days after the date. In every such month the second Friday falls before the second Tuesday, so that story can't happen by Dell's own words. After 28 days it can, as in February 2027: the hole is open for 21 days, 17 of them with a finished repair.
- The dates are real ones, January 12 to February 12, 2027.
- The question stands before the step with the twelve parcels, so the step on the support site, which would give the answer away, is on the first page and not in the tour.
- The spec asked what a PC does that hears from Microsoft too. Dell's page says that BIOS and drivers are handed to Windows Update at the same time; when Windows offers them is not said.
- Left open: whether Dell really holds finished repairs back or most are finished shortly before the date, how often the side door was used, and whether a security repair that is ready in a month for functions waits one month more.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for the same 31 days
- the steps in order
- the story has real dates
- after 35 days the second friday comes before the second tuesday
- outside the side door nothing leaves before a date
- a day later costs four weeks
- one restart for the date and one for the emergency

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
