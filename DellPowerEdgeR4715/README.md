# DellPowerEdgeR4715

A twin of PowerEdge R4715. Its one idea: **A 1U one-socket AMD server that stops at 32 cores: on one measured database 24 cores did nine tenths of the 32-core's work, and the last eight cores brought a tenth, or almost a fifth when the data was on the drives.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeR4715.md`](../product_specs/DellPowerEdgeR4715.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR4715        # backend :8226, frontend :5399
```

Trace endpoint: `GET /api/cores` (8 steps, the last 6 of them the act, `cores`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-last-eight-cores` (`#tour/the-last-eight-cores`); the beat before it, `twice-the-cache`, carries the question.

## The act

Of the work the 32-core does, in %. The rows add to the last column on every step.

| Step | Label | Reached | Not reached | What the 32-core does |
|---|---|---|---|---|
| 2 | Eight cores | 42.4 | 57.6 | 100 |
| 3 | Sixteen cores | 65 | 35 | 100 |
| 4 | Twenty-four cores, and twice the cache | 89.7 | 10.3 | 100 |
| 5 | The last eight cores | 100 | 0 | 100 |
| 6 | The data moves to the drives | 81.4 | 18.6 | 100 |
| 7 | The last eight cores, once more | 100 | 0 | 100 |

Under the map the reader sets "Cores" (4 choices) and "Where the data mostly is" (2 choices) and "Orders a minute you need" (6 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Inside, from above:** 11 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r4715/r4715_ism/inside-the-system?guid=guid-fff3b41f-fdb8-4981-9d57-25ad3353da81&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/r4715_ism/images/GUID-95428770-F671-40E5-B2E9-7F052DC91949-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- New orders a minute in the test that leans on the processor: 480,818 with 8 cores, 737,445 with 16, 1,017,429 with 24 and 1,133,714 with 32. [From database and virtualized workloads to backup, Dell InfoHub](https://www.dell.com/en-us/infohub/articles/from-database-and-virtualized-workloads-to-backup-dell-poweredge-r4715-and-r5715-for-smb-realities), read 2026-12-30.
- The same database in the test that leans on the drives: 296,105, 493,093, 740,574 and 910,321. [From database and virtualized workloads to backup, Dell InfoHub](https://www.dell.com/en-us/infohub/articles/from-database-and-virtualized-workloads-to-backup-dell-poweredge-r4715-and-r5715-for-smb-realities), read 2026-12-30.
- The test machine: MariaDB, 384 GB of memory and eight NVMe drives. The report does not say how large the database was. [From database and virtualized workloads to backup, Dell InfoHub](https://www.dell.com/en-us/infohub/articles/from-database-and-virtualized-workloads-to-backup-dell-poweredge-r4715-and-r5715-for-smb-realities), read 2026-12-30.
- The processors: EPYC 9015 with 8 cores, 125 W and 64 MB of cache; 9135 with 16, 200 W and 64 MB; 9255 with 24, 200 W and 128 MB; 9335 with 32, 210 W and 128 MB. [From database and virtualized workloads to backup, Dell InfoHub](https://www.dell.com/en-us/infohub/articles/from-database-and-virtualized-workloads-to-backup-dell-poweredge-r4715-and-r5715-for-smb-realities), read 2026-12-30.
- Inside, front to rear: drives, backplane, cooling fans, memory on both sides of one processor, boot module, network card, management card and two supplies. [Dell PowerEdge R4715 Installation and Service Manual, Inside the system](https://www.dell.com/support/manuals/en-us/poweredge-r4715/r4715_ism/inside-the-system?guid=guid-fff3b41f-fdb8-4981-9d57-25ad3353da81&lang=en-us), read 2026-12-30.
- On sale, with eight 2.5-inch or four 3.5-inch drive bays. [Dell's New Zealand shop, PowerEdge R4715](https://www.dell.com/en-nz/shop/ipovw/poweredge-r4715), read 2026-12-27.

**Read elsewhere**

- One socket in 1U and 32 cores at most. 24 memory slots, 1.5 TB at most. Eight fan modules, air cooling only, supplies of 800 or 1,100 W. [StorageReview, Dell PowerEdge R4715 review](https://www.storagereview.com/review/dell-poweredge-r4715-review-1u-amd-epyc-built-for-the-midmarket), read 2026-12-30.

**Worked out from those**

- Shares of the 32-core's result, and what each eight cores added, are divided and subtracted from those eight figures. Nothing between them is filled in.
- The cache doubles from 16 cores to 24, and that step gains the most. That the one causes the other is this twin's reading. The report does not say so.

**Chosen for this example**

- The two buyers on the use-case page, and the numbers of orders to choose from under the map.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The act has a sixth step, the 32-core with the data on the drives, so that what the last eight cores add there can be compared with what they add when the data is in memory.
- The report was read again on 2026-12-30. It names the two tests and does not say how large the database was, so the twin says 'mostly in memory' and 'mostly on the drives' as its own plain words for them.
- It is still one test by one reviewer. No second set of figures for the same four processors in this server was found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- reached and not reached are the whole on every step
- every number of orders is one the report printed
- what each eight added sums to the largest result
- the third eight add most after the first and the last add least
- the cache doubles at the step that gains most
- the last eight are worth nearly twice the share on the drives
- the same need takes another processor when the data is on the drives

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
