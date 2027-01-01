# DellPowerEdgeR9815

A twin of PowerEdge R9815. Its one idea: **A one-socket server whose sixteen memory slots take the big modules or the fast ones: 4 TB, or 1.6 times the speed and 2 TB, and work that does not fit makes the fast ones the slower choice.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeR9815.md`](../product_specs/DellPowerEdgeR9815.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR9815        # backend :8244, frontend :5417
```

Trace endpoint: `GET /api/choose` (8 steps, the last 5 of them the act, `choose`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `big-or-fast-never-both` (`#tour/big-or-fast-never-both`); the beat before it, `all-of-it-fits`, carries the question.

## The act

Where the job's data is, in TB. The rows add to the last column on every step.

| Step | Label | In memory | Left on the drives | All the job's data |
|---|---|---|---|---|
| 3 | Sixteen big modules | 3 | 0 | 3 |
| 4 | Sixteen fast modules, same job | 2 | 1 | 3 |
| 5 | Another job, on the fast ones | 2 | 1 | 3 |
| 6 | That job on the big ones | 3 | 0 | 3 |
| 7 | Changing your mind | 0 | 3 | 3 |

Under the map the reader sets "Data read again and again" (8 choices) and "Sixteen modules of" (4 choices) and "Drives together give" (3 choices). The page looks up one of 96 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- One 6th generation AMD EPYC processor with up to 256 cores. RDIMM up to 4 TB at up to 8,000 MT/s. MRDIMM up to 2 TB at up to 12,800 MT/s. [PowerEdge R9815 product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r9815), read 2026-12-30.
- 16 memory channels with one slot on each. RDIMM in 32, 64, 96, 128 and 256 GB. MRDIMM in 64 and 128 GB, and the 128 GB one "may not be available at product launch". [PowerEdge R9815 Installation and Service Manual, System memory guidelines](https://www.dell.com/support/manuals/en-gb/poweredge-r9815/r9815_ism/system-memory-guidelines?guid=guid-cdcb7b7e-7d3f-453b-aa01-3d5aa0d2a65b&lang=en-us), read 2026-12-30.
- "DIMM mixing configurations are not supported. All DIMM slots must be populated with the exact same DIMMs." 1, 2, 4, 8, 12 or 16 modules. [PowerEdge R9815 Installation and Service Manual, General memory module installation guidelines](https://www.dell.com/support/manuals/en-gb/poweredge-r9815/r9815_ism/general-memory-module-installation-guidelines?guid=guid-c083cc9e-310d-40ec-a1ff-0a5781bb4a4c&lang=en-us), read 2026-12-30.
- Peak memory speed 1,024 GB/s with RDIMM and 1,638.4 GB/s with MRDIMM. The article is dated 11 November 2026. [Dell Info Hub, PowerEdge R9815 technical note](https://www.dell.com/en-us/infohub/articles/refresh-14th-generation-poweredge-fleets-at-13-1-or-better-with-the-poweredge-r9815-technical-note), read 2026-12-30.
- 2U, up to 16 or 24 E3.S drives of the sixth PCIe generation, up to four fans, two supplies of 800 to 3,200 W, air or liquid cooling. The page speaks of "1U compute density" in another place. [PowerEdge R9815 product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r9815), read 2026-12-30.

**Read elsewhere**

- A reseller quoting Dell's manual: in rooms rated for more heat than usual (classes A3 and A4), MRDIMMs and RDIMMs of 96 GB and more are not supported. [Servnet UK, Dell PowerEdge R9815 data sheet](https://www.servnetuk.com/datasheet/dell-poweredge-r9815), read 2026-12-30.

**Worked out from those**

- 16 channels x 8 bytes x 8,000 million is 1,024 GB/s, or 4 GB/s for each of 256 cores. At 12,800 it is 1,638.4 GB/s, or 6.4 for each core.
- Every time for a pass is size divided by speed, with both speeds at their peak. Real programs reach less, so these are the shortest times possible. What the drives must supply is added at the end; nothing is fetched ahead.

**Chosen for this example**

- The job with 3 TB of data, the other job that uses 1.5 TB of it all day, and drives that give 100 GB/s together.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had the rule against mixing the two kinds from memory. Dell's service manual states it for all modules, so it is cited now.
- The spec inferred the largest sizes, 256 and 128 GB. The manual lists both, and says the 128 GB MRDIMM may not be available at launch. The twin says so, and the what-if panel has the 64 GB size, which makes 1 TB.
- The product page read on 2026-12-30 also lists a front with 24 drives, which the spec did not have.
- The modules are told apart by colour and a reading, not by their height, because the map has no bars inside a row of slots.
- Still open: what the memory reaches in practice, and when the 128 GB MRDIMM can be ordered.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- memory and drives hold the whole job on every step
- capacity and speed are dells figures
- the seconds shown are size over speed
- the two kinds swap places just above two terabytes
- no step and no build has both kinds
- the builds quote the engine

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
