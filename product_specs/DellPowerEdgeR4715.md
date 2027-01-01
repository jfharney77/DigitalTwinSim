# PowerEdge R4715: does nine tenths of its best database work with three quarters of its cores

- **Twin:** [`DellPowerEdgeR4715/`](../DellPowerEdgeR4715/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR7715` works out from clock speeds which processor a licence fee should pick. This one uses a measured result, on one server with four processors. `DellPowerEdgeR5715` is from the same report and is about how long disks take.

## The idea

The R4715 is a small 1U server that stops at 32 cores. Four processors fit it: 8, 16, 24 and 32 cores. A report on Dell's own site ran one database on all four with nothing else changed. The 24-core did 90% of what the 32-core did. The last eight cores, a quarter of the total, brought a tenth of the work. The gain is not smooth either: going from 16 to 24 brought more than going from 8 to 16, and that is also the step where the processor's cache doubles. When the data no longer fits in memory the last eight cores earn more, so the answer depends on the database and not only on the server.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| New orders a minute (NOPM), work mostly in the processor: 480,818 with 8 cores, 737,445 with 16, 1,017,429 with 24, 1,133,714 with 32 | read in StorageReview's report on Dell's site, summarised ([InfoHub](https://www.dell.com/en-us/infohub/articles/from-database-and-virtualized-workloads-to-backup-dell-poweredge-r4715-and-r5715-for-smb-realities)) |
| The same with more work on the drives: 296,105, 493,093, 740,574, 910,321 | read from the same report |
| The setup: MariaDB, 384 GB of memory, eight NVMe drives | read from the same report |
| Processors: EPYC 9015 (8 cores, 125 W, 64 MB of cache), 9135 (16, 200 W, 64 MB), 9255 (24, 200 W, 128 MB), 9335 (32, 210 W, 128 MB) | read from the same report |
| One socket, 1U, 24 memory slots, 1.5 TB; no graphics cards | read in a review, summarised ([StorageReview](https://www.storagereview.com/review/dell-poweredge-r4715-review-1u-amd-epyc-built-for-the-midmarket)) |
| On sale, with eight 2.5-inch or four 3.5-inch bays, supplies of 800 or 1,100 W | read from Dell's New Zealand shop, summarised ([shop](https://www.dell.com/en-nz/shop/ipovw/poweredge-r4715)) |
| The cache is why 16 to 24 gains so much | inferred. The report does not say so |

## The picture

[Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r4715/r4715_ism/inside-the-system?guid=guid-fff3b41f-fdb8-4981-9d57-25ad3353da81&lang=en-us) has three inside views. Two make the comparison, as tabs:

- **No riser, everything visible:** figure 1, [the picture](https://dl.dell.com/content/guides/public/Html/r4715_ism/images/GUID-95428770-F671-40E5-B2E9-7F052DC91949-low.jpg), 12 callouts. The processor is 10, the memory slots 3.
- **With both risers:** figure 3, [the picture](https://dl.dell.com/content/guides/public/Html/r4715_ism/images/GUID-F35A70CE-6CF0-4879-AF17-8B76914D3373-low.jpg), 12 callouts.

The addresses come from Dell's page; the pictures were not looked at, so the front edge and pixel sizes are still to be read. Show them live from Dell (skill, step 8). Do not copy them.

## The map

Front to rear: eight drives, backplane, fans, **processor drawn as four blocks of eight cores with the cache beside them**, 24 memory slots on both sides, boot module, risers, network card, supplies. The parts in bold carry the idea. A block of cores has three looks: not fitted, fitted, fitted and earning less than the one before.

## The trace

After its own start-up, a phase named `cores`. **Ledger:** percent of the 32-core result: reached, and not reached. The total is 100 on every step. Beside it: new orders a minute, and what the last eight cores added.

| Step | What happens | Reached / not reached (%) | Orders a minute | Added by the last eight |
|---|---|---|---|---|
| 1 | 8 cores | 42.4 / 57.6 | 480,818 | 480,818 |
| 2 | 16 cores | 65.0 / 35.0 | 737,445 | 256,627 |
| 3 | 24 cores, and twice the cache | 89.7 / 10.3 | 1,017,429 | 279,984 |
| 4 | 32 cores | 100.0 / 0.0 | 1,133,714 | 116,285 |
| 5 | 24 cores again, with the data mostly on the drives. The 32-core does 910,321 there | 81.4 / 18.6 | 740,574 | 247,481 |

Step 4 makes the claim. Step 5 is what keeps it honest: when the server waits for its drives more often, the last eight cores are worth nearly twice as much.

## Components, builds and tour

- **Categories:** the four processors, memory, drive bays, RAID cards, risers, network, supplies, fans, boot module, what this server leaves out.
- **Builds:** A wholesaler whose whole order book fits in memory, which should buy 24 cores and put the rest into memory. A firm with ten years of orders on the drives, for which the 32-core pays.
- **Signature step:** `the-last-eight-cores`
- **Question:** The database fits in memory. The 24-core is changed for the 32-core, a third more cores. How much more work gets done? A: about 33%. B: about 11%. C: none. Answer: B.

## Tests that only this twin has

- Reached and not reached add to 100 on every step.
- Every figure for orders a minute is one of the eight in the report. Nothing in between is made up.
- What each block of eight added sums to the 32-core result.
- The step from 16 to 24 adds more than the step from 8 to 16, and the last adds least.

## Open questions

- One test by one reviewer. If Dell or AMD print other figures for the same four processors, show both.
- How large the database was. The report does not say, and the two profiles are named and not explained.
- The improvement backlog once looked at this server and left it, because as a lesson about memory slots it repeats the R6715. This idea is another one, and the owner may still prefer to fold it into `DellPowerEdgeR5715`, which already cites the report.
- The US shop page was not opened. The New Zealand one was.
