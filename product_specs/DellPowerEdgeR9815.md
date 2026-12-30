# PowerEdge R9815: makes you choose between twice the memory and 1.6 times the speed, and the wrong one is the slower

- **Twin:** [`DellPowerEdgeR9815/`](../DellPowerEdgeR9815/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR9810` is the Intel sister, and its lesson is that nothing crosses to a second processor. `DellPowerEdgeR6615` says that module size is the only choice there. Here the kind of module is the choice, and it cuts both ways.

## The idea

This server has one processor with up to 256 cores and sixteen memory slots, one to a channel. Two kinds of module fit. The ordinary kind goes up to 4 TB and 8,000 million transfers a second. The newer kind, MRDIMM, does 12,800, and stops at 2 TB. So a buyer with sixteen slots to fill can have the big memory or the fast one. If the work fits into 2 TB, the fast one is better by more than half. If it does not, a part of it has to come from the drives, and the fast memory spends its time waiting for them. The question to ask first is how much memory the work touches, and most people do not know.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| One 6th generation AMD EPYC processor, up to 256 cores, 16 memory slots | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r9815), sold through Contact Sales) |
| RDIMM up to 8,000 MT/s and 4 TB. MRDIMM up to 12,800 MT/s and 2 TB | read from the same page |
| 16 channels. Peak 1,024 GB/s with RDIMM and 1,638.4 with MRDIMM | read from Dell, summarised ([technical note](https://www.dell.com/en-us/infohub/articles/refresh-14th-generation-poweredge-fleets-at-13-1-or-better-with-the-poweredge-r9815-technical-note), 11 November 2026) |
| 2U, up to 16 E3.S drives of the sixth PCIe generation in one front | read from the product page, which in another place speaks of 1U density |
| The largest modules are 256 GB and 128 GB | inferred: 4 TB and 2 TB over 16 slots |
| The two kinds cannot be mixed | from memory. Check in the manual before building |
| Work on 3 TB of data, read from end to end again and again. Drives that give 100 GB/s together | illustrative |

**Added up:** 16 channels x 8 bytes x 8,000 is 1,024 GB/s, 4 for each of 256 cores. At 12,800 it is 1,638.4, or 6.4 a core. One pass over 3 TB takes 2.9 seconds from the big memory. From the fast one it takes 1.2 seconds for 2 TB and 10 more for the terabyte that is on the drives.

## The picture

Dell's product page has photographs of the front, and no address of one was seen. Take the front view from there and pair the drive bays and the control panels. The memory is under the lid and is listed as not visible unless the manual has an inside view. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The server from above with the lid off: drives in front, fans, **the processor in the middle with eight slots on each side**, cards and supplies at the back. The modules are drawn **as tall as they are large and as bright as they are fast**. A pipe from memory to the processor and a thin one from the drives. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `choose`. **Ledger:** TB of the work's data: in memory, on the drives. The total is 3 on every step. Beside it: seconds for one pass over what the work needs.

| Step | What happens | Memory / drives (TB) | One pass (s) |
|---|---|---|---|
| 1 | Sixteen large modules. All of it fits | 3 / 0 | 2.9 |
| 2 | Sixteen fast ones. One terabyte stays outside and is fetched each time | 2 / 1 | 11.2 |
| 3 | A different job on the fast ones. It needs 1.5 TB again and again and the rest once a day | 2 / 1 | 0.9 |
| 4 | That job on the large ones | 3 / 0 | 1.5 |
| 5 | The buyer changes their mind. All sixteen come out, and none is used again | 0 / 3 | no pass |

Steps 2 and 3 make the claim together: the same memory is almost four times slower than the other and then 1.6 times faster. Step 5 is the cost. With one slot to a channel there is no place to add and nothing to keep.

## Components, builds and tour

- **Categories:** the two kinds of module, sizes, channels, cores and bandwidth to each, drives, cards, air or liquid, supplies, how to measure what a program touches.
- **Builds:** A weather model that streams through 1 TB, which wants the fast kind. A database of 3 TB that is asked about everything, which wants the large kind and would crawl on the other.
- **Signature step:** `big-or-fast-never-both`
- **Question:** Your data is 3 TB and the program reads all of it over and over. Which memory finishes first? A: 2 TB at 12,800. B: 4 TB at 8,000. C: the same. Answer: B.

## Tests that only this twin has

- Memory and drives add to 3 TB on every step.
- The seconds come from size and speed and are never typed in.
- There is a size of work below which the fast kind wins and above which the large kind does. The engine finds it, and it lies just above 2 TB.
- No build has both kinds.

## Open questions

- Whether larger MRDIMMs are coming. If a 256 GB one is sold, the choice is about money and the spec is finished.
- What the memory reaches in practice. Both figures are peaks, and the pass times are therefore the best case.
- When it ships. The page read offers a sales contact and no date.
