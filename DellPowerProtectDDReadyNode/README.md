# DellPowerProtectDDReadyNode

A twin of Data Domain All-Flash Ready Node. Its one idea: **A backup store on an ordinary 2U server that comes in one size, 220 TB: a second box starts knowing nothing, so whatever both of them meet is stored twice, and which jobs go where decides how much.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerProtectDDReadyNode.md`](../product_specs/DellPowerProtectDDReadyNode.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerProtectDDReadyNode        # backend :8218, frontend :5391
```

Trace endpoint: `GET /api/grow` (8 steps, the last 6 of them the act, `grow`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-second-box-knows-nothing` (`#tour/the-second-box-knows-nothing`); the beat before it, `empty-list`, carries the question.

## The act

What the space on the floor holds, in TB. The rows add to the last column on every step.

| Step | Label | Blocks held for the first time | The same blocks held again | Free | All the space on the floor |
|---|---|---|---|---|---|
| 2 | One box, nearly full | 200 | 0 | 20 | 220 |
| 3 | 50 TB are due, and no bay is empty | 200 | 0 | 20 | 220 |
| 4 | A second box goes in the rack | 200 | 0 | 240 | 440 |
| 5 | Half the jobs move over | 250 | 40 | 150 | 440 |
| 6 | Sort the jobs, like with like | 250 | 10 | 180 | 440 |
| 7 | The same blocks in one that grows | 250 | 0 | 6 | 256 |

Under the map the reader sets "New blocks on the way" (6 choices) and "What both groups of jobs contain" (5 choices) and "What you buy" (2 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The Ready Node "comes fully populated with all the disks with a maximum capacity of 220TBu". It has no cloud tier. [Dell InfoHub, Dell PowerProtect Data Domain All-Flash Ready Node](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-ready-node), read 2026-12-30.
- All three expansion shelves on Dell's spec sheet are marked "N/A" for the Ready Node. [Dell PowerProtect Data Domain appliances spec sheet, H12927](https://www.delltechnologies.com/asset/en-sg/products/data-protection/technical-support/h12927-dellemc-powerprotect-dd-ss.pdf), read 2026-12-30.
- Twenty 15.36 TB flash drives hold the data, ten on each of two PERC H965i cards in RAID 6. Four of 3.84 TB are the cache. A BOSS-N1 card holds the hypervisor. [Dell InfoHub, Dell PowerProtect Data Domain All-Flash Ready Node](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-ready-node), read 2026-12-30.
- The customer installs and maintains VMware ESXi 8.0 or later and vCenter. The node takes a capacity licence of its own, and a Data Domain Virtual Edition cannot be turned into one. [Dell InfoHub, Dell PowerProtect Data Domain All-Flash Ready Node](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-ready-node), read 2026-12-30.
- 400 mixed streams at once, and two network cards with two 25 Gb/s ports each. [Dell InfoHub, Dell PowerProtect Data Domain All-Flash Ready Node](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-ready-node), read 2026-12-30.
- The server under it is a PowerEdge R760. [Dell InfoHub, Dell PowerProtect Data Domain All-Flash Ready Node](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-ready-node), read 2026-12-27.
- 2U, 1,260 W with 24 SSDs and the boot card, and up to 11 PB of backups before blocks are shared. [Dell product page, Data Domain All-Flash Ready Node](https://www.dell.com/en-us/shop/ipovw/power-protect-dd-af-ready-node), read 2026-12-30.
- A site with more than one Data Domain "must consistently backup the same client system or set of data to the same Data Domain system". This is in a guide for an older release, 6.1. [Data Domain Operating System 6.1 Administration Guide](https://www.delltechnologies.com/asset/en-us/products/data-protection/technical-support/docu85190.pdf), read 2026-12-30.
- Other sizes: DD6410 from 12 to 256 TB, DD9410 from 192 to 768 TB, all-flash DD9910F from 272 to 544 TB. [Dell PowerProtect Data Domain family data sheet](https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf), read 2026-12-30.
- Dell weighs the DD6410 with 4 SSDs and 20 hard drives in it, and grows it with ES120 shelves of 8 TB hard drives. [Dell PowerProtect Data Domain appliances spec sheet, H12927](https://www.delltechnologies.com/asset/en-sg/products/data-protection/technical-support/h12927-dellemc-powerprotect-dd-ss.pdf), read 2026-12-30.

**Worked out from those**

- 20 drives of 15.36 TB are 307.2 TB. RAID 6 gives up two drives in each group of ten, 61.44 TB. That leaves 245.76 TB, and 220 of it is sold as usable. Dell does not say where the other 25.76 TB goes.
- 20 data drives and 4 cache drives fill the 24 bays at the front of an R760.

**From memory, not checked**

- No Data Domain lends blocks to another one, and Smart Scale, which can move whole backups between systems, does not change that. No page read says so in one sentence.

**Chosen for this example**

- The 200 TB already held, the 50 TB that arrive, how the new blocks split, and the 40 and 10 TB that both boxes meet. Dell gives no such figures. Yours depend on your own machines.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec only inferred that a Ready Node cannot be expanded. Dell's article says it comes fully populated, and its spec sheet marks every shelf N/A, so the twin says it plainly.
- The spec's 400 write and 110 read streams are given here as 400 mixed streams, which is how the article reads today.
- The provider in the use cases is sent to a DD9410 and not a DD6410, because 50 TB a year from 200 TB fills the DD6410 after one year.
- The map leaves out fans, supplies and processors, so there is no comparison with the R760's own pictures.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the six steps read as the spec has them
- every box adds up to its own size
- one box never holds anything twice
- sorting the jobs creates no new blocks
- the squares drawn are the terabytes counted
- the drives explain all but 25 76 tb
- the book is the sum of the boxes

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
