# DellMainframeZDP

A twin of zDP for PowerMax. Its one idea: **Pictures of a mainframe's disks every few minutes in up to 1,024 fields: halving the gap between them halves how far back they reach, unless you give them more fields.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMainframeZDP.md`](../product_specs/DellMainframeZDP.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMainframeZDP        # backend :8335, frontend :5508
```

Trace endpoint: `GET /api/strip` (8 steps, the last 6 of them the act, `strip`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `half-the-gap-half-the-past` (`#tour/half-the-gap-half-the-past`); the beat before it, `found-at-once`, carries the question.

## The act

The fields of the strip, in fields. The rows add to the last column on every step.

| Step | Label | Ordinary pictures | Locked pictures | Empty | All fields there are |
|---|---|---|---|---|---|
| 2 | Every ten minutes | 0 | 0 | 1,024 | 1,024 |
| 3 | Two days later | 240 | 48 | 736 | 1,024 |
| 4 | The strip is full | 976 | 48 | 0 | 1,024 |
| 5 | Wrong amounts at 9:40 | 976 | 48 | 0 | 1,024 |
| 6 | Every five minutes | 976 | 48 | 0 | 1,024 |
| 7 | A fault that began on Friday | 976 | 48 | 0 | 1,024 |

Under the map the reader sets "Between two pictures" (6 choices) and "Pictures kept" (3 choices) and "The fault is found" (4 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Pictures are taken in a fixed cycle. Ten minutes was the shortest at first, and since version 8.3 of the mainframe software it is 5. [Dell PowerMax: Data Protector for z Systems (zDP) Essentials](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-protector-for-z-systems-zdp-essentials), read 2026-12-30.
- At most 1,024 pictures for one group of disks since 2019, and 256 before that. When the number that was set is reached, the oldest picture is given up. [Dell PowerMax: Data Protector for z Systems (zDP) Essentials](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-protector-for-z-systems-zdp-essentials), read 2026-12-30.
- One picture covers all disks of a group in the same instant. To use it, it is linked to other disks, which have to be at least as many and as large. [Dell PowerMax: Data Protector for z Systems (zDP) Essentials](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-protector-for-z-systems-zdp-essentials), read 2026-12-30.
- A picture can be made secure, called locked here. Then nobody can delete it before its time is up, and a full array doesn't remove it. [Dell EMC PowerMax and VMAX: zDP Best Practices (H18472)](https://www.delltechnologies.com/asset/fr-fr/products/storage/industry-market/h18472-dell-emc-powermax-vmax-zdp-best-practices.pdf), read 2026-12-30.
- Dell's own example: a picture every 12 minutes, 240 of them, which is 48 hours. The first of every hour is secure for two days. [Dell EMC PowerMax and VMAX: zDP Best Practices (H18472)](https://www.delltechnologies.com/asset/fr-fr/products/storage/industry-market/h18472-dell-emc-powermax-vmax-zdp-best-practices.pdf), read 2026-12-30.
- The pictures take room for what changes on the disks. When the array's storage is 90% full, the ones that are not secure are given up. [Dell EMC PowerMax and VMAX: zDP Best Practices (H18472)](https://www.delltechnologies.com/asset/fr-fr/products/storage/industry-market/h18472-dell-emc-powermax-vmax-zdp-best-practices.pdf), read 2026-12-30.
- Some of the orders to zDP need a second person to agree. [Dell PowerMax: Data Protector for z Systems (zDP) Essentials](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-protector-for-z-systems-zdp-essentials), read 2026-12-29.

**Worked out from those**

- Dell's formula: minutes between two pictures, times their number, divided by 60. 1,024 pictures ten minutes apart reach back 170.7 hours, which is 7 days and 2 hours. Five minutes apart it is 85.3 hours, 3 days and 13 hours.
- One locked picture an hour, each for two days, makes 48. They are counted inside the 1,024, as they are inside the 240 of Dell's example.

**Chosen for this example**

- The bank, the fault at 9:40, the fault that ran for five days, and the choice of one locked picture an hour.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The act has a sixth step: a fault that began on Friday and is found on Wednesday. The spec tells it in its first paragraph and leaves it out of the trace, and without it the shorter past costs nobody anything.
- The signature is the step where the gap is halved, because the step's name says that, although the spec calls the step before it the claim.
- How many pictures are kept is a setting, up to 1,024. So a bank that keeps fewer can halve the gap and give the strip more fields. The what-if panel shows that.
- The spec asked what happens when locked pictures fill the number. Dell's two papers don't say, so the twin never locks more than 48.
- How soon a fault is noticed lies outside this product, and the papers say nothing about it. The twin has it as a knob.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the fields always add to 1024
- the story in numbers
- the reach is the number times the gap
- half the gap is half the past at any number
- the friday fault is out of reach at five minutes and not at ten
- a locked picture is never the oldest
- the drawing counts what the ledger counts

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
