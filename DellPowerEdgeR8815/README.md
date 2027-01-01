# DellPowerEdgeR8815

A twin of PowerEdge R8815. Its one idea: **A 1U server for 4.9 petabytes in twenty drives: the space is saved every day, and on the day the box dies the others need more than a day of full network to give every piece a second home again.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeR8815.md`](../product_specs/DellPowerEdgeR8815.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR8815        # backend :8251, frontend :5424
```

Trace endpoint: `GET /api/rebuild` (7 steps, the last 5 of them the act, `rebuild`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-lid-five-petabytes` (`#tour/one-lid-five-petabytes`); the beat before it, `the-lid`, carries the question.

## The act

The 4,915 TB of one full box, in TB. The rows add to the last column on every step.

| Step | Label | With two homes | With one home | Data in the story |
|---|---|---|---|---|
| 2 | A normal day | 4,915 | 0 | 4,915 |
| 3 | The box dies | 0 | 4,915 | 4,915 |
| 4 | After a whole working day | 1,440 | 3,475 | 4,915 |
| 5 | Whole again | 4,915 | 0 | 4,915 |
| 6 | The same data on twenty small boxes | 4,669 | 246 | 4,915 |

Under the map the reader sets "Boxes that hold the data" (5 choices) and "Network for the copying" (5 choices) and "Drives that take the copies" (2 choices). The page looks up one of 50 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Up to 20 bays for long E3.L drives of 245.76 TB, 4.91 PB in all. Or up to 20 short E3.S drives of 61.44 TB, 1.23 PB in all. Sold through Contact Sales, with no price shown. [Dell PowerEdge R8815, product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r8815), read 2026-12-30.
- 1U high and 95.9 cm deep. One 6th generation AMD EPYC processor with up to 256 cores, 16 memory slots, up to 3 PCIe slots of the 6th generation. At most 23.28 kg. [Dell PowerEdge R8815, product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r8815), read 2026-12-30.
- The slot for the usual network card, OCP 3.0, is of the 4th generation and four lanes wide. [Dell PowerEdge R8815, product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r8815), read 2026-12-30.
- Two power supplies that cover for each other, 800 to 1,800 W. [Dell PowerEdge R8815, product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r8815), read 2026-12-30.

**Read elsewhere**

- A Kioxia E3.L drive of 245.76 TB reads 12,000 MB/s and writes 3,500 MB/s in long pieces, may be filled about 0.3 times a day in pieces of 16 KiB and 0.075 times in pieces of 4 KiB, and takes 30 W at work. [Kioxia LC9 E3.L drives, product page](https://www.kioxia.com/en-jp/business/ssd/enterprise-ssd/lc9-e3l.html), read 2026-12-30.
- Four lanes of PCIe 4 carry about 7.9 GB/s each way. 400 Gb/s are 50, so such a network card has to go into one of the three wide slots. [TrueNAS, interconnect maximum effective data rates](https://www.truenas.com/docs/references/performance/interconnect-data-rates/), read 2026-12-31.
- An E3.L drive is 142.2 mm long and an E3.S drive 112.75 mm. [Kioxia, EDSFF E3 form factor](https://americas.kioxia.com/en-ca/business/ssd/solution/edsff/e3.html), read 2026-12-31.

**Worked out from those**

- With drives of 4 TB the same room would take 4,915 / 4, which is more than 1,200 drives.
- 20 x 245.76 = 4,915 TB. 400 Gb/s are 50 GB/s or 180 TB an hour. 4,915 / 180 = 27.3 hours, and 246 / 180 = 1.4 hours.
- Twenty drives together read 240 GB/s and write 70 GB/s. The network at 50 is the slowest of the three, and from 560 Gb/s on the writing is. To fill one drive takes 245.76 TB / 3.5 GB/s = 19.5 hours.

**Chosen for this example**

- Every piece of data is kept twice, in two different boxes. The other boxes have room for the copies on twenty drives, and 400 Gb/s of network can be given to the copying.
- Which maker's drives Dell puts in is not on the page. Kioxia's figures stand in for them.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The copying runs between the other boxes, from the pieces that are left to free room, because the dead box can't send anything. The spec drew the cable at the back of the server itself.
- The spec gives no place in the box for the parts behind the drives, and Dell's page has no drawing. They are sorted from front to back by kind and not placed.
- Left open: whether a full set of the largest drives can be ordered today, and at which room temperature. Dell's page lists sizes and names no limits.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the data is 4915 tb on every step
- the figures of the story
- the time is the amount over the slowest part
- beyond 560 gigabits twenty drives cannot write faster
- one of twenty small boxes risks a twentieth
- more than two thirds hang on one copy after a working day
- the figures of the two buyers
- the catalog times

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
