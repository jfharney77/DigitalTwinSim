# PowerProtect Data Domain All-Flash Ready Node: comes in one size, so growing means a second one that stores again what the first already knows

- **Twin:** [`DellPowerProtectDDReadyNode/`](../DellPowerProtectDDReadyNode/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` draws the larger all-flash DD9910F and an air gap. `PhysicsDataDomain` works out the ratio inside one system. Neither has two systems that cannot share what they know.

## The idea

A backup appliance saves room by storing each block of data once. The All-Flash Ready Node does this on an ordinary 2U server with every front bay taken, and it holds 220 TB. There is no larger one and no empty bay. A site that outgrows it buys a second, and the second starts out knowing nothing: any block that both boxes meet is stored twice. How many are stored twice depends on who sends what where, so the fix is a decision about backup jobs and not a purchase.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "A maximum capacity of 220TBu"; no cloud tier | read from Dell, summarised ([InfoHub article](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-ready-node)) |
| It is a PowerEdge R760 running the Data Domain software on ESXi 8 | read from Dell, summarised (same) |
| 20 data SSDs of 15.36 TB on two RAID controllers, ten each, in RAID 6; four cache SSDs of 3.84 TB; two boot SSDs on a BOSS-N1 card | read from Dell, summarised (same) |
| 400 write streams, 110 read streams | read from Dell, summarised (same) |
| 2U, 1,260 W, logical capacity up to 11 PB | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/power-protect-dd-af-ready-node)) |
| "A site with more than one Data Domain system must consistently backup the same client system or set of data" to the same one | read from Dell, summarised ([DD OS 6.1 administration guide](https://www.delltechnologies.com/asset/en-us/products/data-protection/technical-support/docu85190.pdf)); an older release |
| The DD6410 goes from 12 to 256 TB in one system, on hard drives | read from Dell, summarised ([family data sheet](https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf)) |
| All 24 front bays are in use | inferred: 20 data and 4 cache SSDs in a 24-bay R760 |
| It cannot be expanded | inferred from "maximum capacity" and the full bays; no page read says so outright. To check with Dell before building |
| How much two groups of clients have in common | illustrative |

**From drives to 220 TB.** Two groups of ten drives in RAID 6 give up two drives each. Raw 307.2 TB = parity 61.44 + data 245.76, and data 245.76 = usable 220 + 25.76 that the software keeps or Dell does not explain. The split into groups of eight plus two is inferred from "2 x 10" and "RAID6".

## The picture

The machine is a PowerEdge R760, so use that manual: [Inside the system](https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/inside-the-system?guid=guid-043d9f52-a16e-4494-a65a-128c47fd4ea4&lang=en-us), [figure 1](https://dl.dell.com/content/guides/public/Html/per760_ism_pub/images/GUID-D4967B2F-04CF-4814-99BA-DECDD6EA5432-low.jpg), 17 callouts. The address comes from Dell's page; the picture was not looked at. The page must say that it shows the server the product is built on and not the product's own manual. Pair the backplane, fans, memory, risers and supplies. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Two servers, one above the other, each front to rear: **20 data SSDs in two groups**, 4 cache SSDs, two RAID controllers, fans, processors and memory, **block index**, network cards, boot card, supplies. Between them, a thin line for replication and **no line between the two indexes**. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `grow`. **Ledger:** TB of disk holding a block for the first time, holding it again, and free. The total is the usable capacity on the floor.

| Step | What happens | First / again / free | Total |
|---|---|---|---|
| 1 | One box, nearly full | 200 / 0 / 20 | 220 |
| 2 | 50 TB of new blocks are due. There is no empty bay | 200 / 0 / 20 | 220 |
| 3 | A second box goes in the rack | 200 / 0 / 240 | 440 |
| 4 | Half the jobs are pointed at it, by whoever had time | 250 / 40 / 150 | 440 |
| 5 | The jobs are sorted so that like backs up with like | 250 / 10 / 180 | 440 |
| 6 | The same blocks on one DD6410 at its full size | 250 / 0 / 6 | 256 |

Step 4 makes the claim. Step 6 is the honest comparison: one system that grows stores nothing twice, on hard drives, with 6 TB to spare. The 200, 50, 40 and 10 are illustrative.

## Components, builds and tour

- **Categories:** data drives, cache drives, RAID, software and hypervisor, streams, network, replication, licence, the other sizes in the family.
- **Builds:** A hospital whose backups fit in 150 TB and will for years, where one box is the whole answer. A service provider growing by 50 TB a year, who should buy a system that takes shelves.
- **Signature step:** `the-second-box-knows-nothing`
- **Question:** A second Ready Node goes in beside a full one, and half the backup jobs move to it. What happens to blocks that both halves share? A: the first box lends them. B: each box stores its own copy. C: the second box refuses them. Answer: B.

## Tests that only this twin has

- First, again and free add to 220 for each box on the floor (256 in step 6).
- "Again" is zero whenever there is one box, whatever the data.
- "First" does not change between steps 4 and 5: sorting the jobs moves blocks and creates none.
- Raw capacity equals parity plus usable plus the unexplained part, computed from drive counts.

## Open questions

- Whether Dell sells any way to expand a Ready Node. If it does, the idea fails and the spec should be dropped.
- Whether a current DD OS release can share or move blocks between systems. Dell's smart scale feature moves whole backups between systems; that it does not share blocks is from memory.
- Dell's 1,260 W is quoted for 24 SSDs and the boot card. Confirm it is a maximum.
