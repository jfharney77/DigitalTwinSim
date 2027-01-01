# DellPowerMaxDataReduction

A twin of PowerMax Data Reduction. Its one idea: **Storage that leaves the busiest data unpacked and packs the quiet data twice: it gives away room for speed, and loses the bet on the day the old books are opened.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerMaxDataReduction.md`](../product_specs/DellPowerMaxDataReduction.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerMaxDataReduction        # backend :8352, frontend :5525
```

Trace endpoint: `GET /api/pack` (7 steps, the last 5 of them the act, `pack`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `ten-terabytes-for-speed` (`#tour/ten-terabytes-for-speed`); the beat before it, `all-packed`, carries the question.

## The act

The data as the servers see it, in TB. The rows add to the last column on every step.

| Step | Label | Not packed | Packed once | Packed twice | What the servers have stored |
|---|---|---|---|---|---|
| 2 | Everything is packed as it comes in | 0 | 100 | 0 | 100 |
| 3 | The busiest fifth stays open | 20 | 80 | 0 | 100 |
| 4 | What nobody has touched for a month | 20 | 40 | 40 | 100 |
| 5 | The old books are opened | 20 | 70 | 10 | 100 |
| 6 | The books are closed again | 20 | 40 | 40 | 100 |

Under the map the reader sets "Left open for speed" (5 choices) and "Not touched for 30 days" (6 choices) and "Kind of data" (3 choices). The page looks up one of 90 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "This function allows up to 20% of the busiest data to be stored on the system uncompressed." The array finds out by itself which data that is, from what the servers ask for. [Dell, PowerMax 2500 and 8500: Data Reduction, H19254, July 2022](https://delltechnologies.com/asset/en-hk/products/storage/industry-market/h19254-dell-powermax-data-reduction.pdf), read 2026-12-30.
- The reason Dell gives: to avoid the delay "that results from constantly decompressing frequently accessed data". No page read says how long that delay is. [Dell, PowerMax 2500 and 8500: Data Reduction, H19254, July 2022](https://delltechnologies.com/asset/en-hk/products/storage/industry-market/h19254-dell-powermax-data-reduction.pdf), read 2026-12-30.
- Data that "has not been accessed for 30 days" is packed once more with a stronger method, in the background. [Dell, PowerMax 2500 and 8500: Data Reduction, H19254, July 2022](https://delltechnologies.com/asset/en-hk/products/storage/industry-market/h19254-dell-powermax-data-reduction.pdf), read 2026-12-30.
- The rule for the busiest data "does not apply to net new writes". What is newly written is packed as it comes in. [Dell, PowerMax: Data Reduction](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-reduction-2), read 2026-12-30.
- Data that was left open because it was busy "may be compressed later". [Dell, PowerMax: Data Reduction](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-reduction-2), read 2026-12-30.
- Switching the packing off for a group of volumes doesn't unpack what is already stored. [Dell, PowerMax: Data Reduction](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-reduction-2), read 2026-12-30.
- The packing is done by a part of its own in each controller. If one fails, software does the work in its place. [Dell, PowerMax: Data Reduction](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-reduction-2), read 2026-12-30.
- Data that a server has already encrypted or packed can't be made smaller. Dell calls it unreducible, and its guarantee leaves it out. [Dell, PowerMax: What to do if the Data Reduction Ratio is less than expected](https://www.dell.com/support/kbdoc/000257400), read 2026-12-30.
- The paper plans with 4 to 1 for ordinary servers, 3 to 1 for mainframes, and that includes keeping equal blocks only once, which this page leaves out. [Dell, PowerMax 2500 and 8500: Data Reduction, H19254, July 2022](https://delltechnologies.com/asset/en-hk/products/storage/industry-market/h19254-dell-powermax-data-reduction.pdf), read 2026-12-30.

**Worked out from those**

- 100 TB packed 2 to 1 need 50 TB. With 20 TB left open it is 20 and 40, together 60. With 40 TB packed 4 to 1 it is 20, 20 and 10, together 50 again.
- Each terabyte left open costs half a terabyte of room, and each one packed twice gives back a quarter. So two quiet terabytes pay for one busy one.

**Chosen for this example**

- The 100 TB, the packing at 2 to 1 and 4 to 1, the 40 TB that nobody touches, the 30 TB that are written anew at the year's end, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- In the spec 30 TB of old data become packed only once because they are read again. Neither paper says what a read does to data that was packed twice. Dell does say that newly written data is packed once, so in this story the old books are written anew, and the figures are the same.
- The spec also moved the open fifth to other data on that day. No page read says that data is unpacked because it has become busy, so the open fifth stays where it was.
- One Dell article says up to 20% "of the allocations" in the storage pool, the other up to 20% "of the busiest data". The twin takes it as a fifth of the data that the servers see.
- The twin DellPowerMax gives Dell's guarantee of 5 to 1. It counts equal blocks as well, and it is no contradiction to the 2 to 1 here, which is illustrative and for the packing alone.
- Open: whether the array gives up the open fifth when it gets full, and how much slower a read from the tightly packed part is.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the servers always see a hundred terabytes
- never more than a fifth is left open
- the room is all of the open part half of the second and a quarter of the third
- the story
- the squares on the map are the terabytes
- two quiet terabytes pay for one open one
- encrypted data takes its full room

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
