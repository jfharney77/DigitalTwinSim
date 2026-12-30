# ObjectScale X560: holds a third more on the same disks when they stand in three places and not two

- **Twin:** [`DellObjectScaleX560/`](../DellObjectScaleX560/README.md) · **Family:** storage · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellObjectScale` is about how one object is found with no folders. This one is about how much room a second and a third building cost. `DellPowerProtect` also keeps a copy elsewhere, and there each copy is a whole one.

## The idea

A second building usually means a second full copy, and here it does too: two sites use twice the disk of one. The surprise is the third. With three sites, each one receives copies from the other two and keeps only the two mixed together, in the space of one (an XOR). If a site burns down, a mix and the copy that is still standing give back what it held. So the same disks hold more in three places than in two, and more again in four. The price is that the mix is no use by itself: until the lost site is rebuilt, reading its data means asking two sites.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Raw disk for each byte stored, by number of sites: 1.33, 2.67, 2.00, 1.77, 1.67, 1.60, 1.55, 1.52 for one to eight | read from Dell, summarised, in the guide for ECS 3.5, the earlier name of this software ([data protection](https://www.dell.com/support/manuals/en-us/ecs-appliance-/ecs_p_adminguide_3_5_0_1/ecs-data-protection?guid=guid-50b2aed0-96e1-4df0-bae0-9f6f813d6b3d&lang=en-us)) |
| The mixing needs more than two sites and "Replicate to All Sites" switched off; at most eight sites | read from Dell, summarised, for today's ObjectScale ([technical FAQ](https://www.dell.com/en-us/infohub/articles/dell-objectscale-technical-faq)) |
| The lower figures need about the same amount written at each site. Dell's own example has three sites | read from Dell, summarised ([storage efficiency](https://www.dell.com/support/kbdoc/en-in/000009497/ecs-storage-efficiency)) |
| Inside each site data is cut in 12 pieces with 4 more for protection | read from Dell, summarised ([overview](https://www.dell.com/en-us/infohub/articles/dell-objectscale-overview-and-architecture-1)) |
| X560: 2U nodes with 6, 12 or 24 disks, 48 to 576 TB each, at least five to start, 25 GbE | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/objectscale-spec-sheet.pdf)) |
| "Contact Sales" on Dell's page, no price shown | read from Dell, summarised ([shop](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/objectscale)) |
| Reading a lost site's data by asking two others | inferred from how the mix works |
| 24 nodes of 96 TB | illustrative; 96 TB is one of the listed node sizes |

## The picture

- **Front of the node:** Dell's shop page above has one, file name dell-objectscale-x560-24x3-5-lf.
- **Hardware guides:** Dell lists an installation guide and a parts guide on [this page](https://www.dell.com/support/kbdoc/en-uk/000311136/dell-objectscale-hardware-documentation-infohub). They could not be opened from here.
- The spec sheet says the node is based on the PowerEdge R760xd2, and that server has a twin with a map of its own.

The addresses come from Dell's pages; the pictures were not looked at. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Four buildings, each with a rack of nodes, joined by lines. In each rack, disks in three colours: **your data**, **protection inside the site**, **copies and mixes for other sites**. Below, one node opened up: 24 disks, cache drive, processors, network cards, two supplies. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `spread`. The same 24 nodes, 2,304 TB of raw disk, are set up four ways. **Ledger:** TB of data, of protection inside each site, and of protection against losing a site. The total is 2,304 on every step.

| Step | What happens | Nodes in each place | Data / inside / between (TB) |
|---|---|---|---|
| 1 | All in one building. A fire there loses everything | 24 | 1728 / 576 / 0 |
| 2 | Two buildings, each with a full copy of the other | 12 | 864 / 288 / 1152 |
| 3 | Three buildings. The third keeps the other two mixed | 8 | 1152 / 384 / 768 |
| 4 | Four buildings | 6 | 1296 / 432 / 576 |
| 5 | One of the four burns down, and 576 TB of disk with it. Every byte can still be worked out from the other three. The columns show the plan that a new building must be filled back up to | 6 | 1296 / 432 / 576 |

Step 3 makes the claim: 864 becomes 1,152 with no new disk. Step 5 is the price. The three buildings left hold 1,728 TB of disk, and keeping 1,296 TB of data safe in three places takes 2,592. Until there is a new building, a second fire loses data.

## Components, builds and tour

- **Categories:** disks and node sizes, cache drive, protection inside a site, sites and replication groups, Replicate to All Sites, access while a site is down, network, the all-flash XF960 and the denser X7700.
- **Builds:** A hospital group with four buildings and slow-changing scans, which gains the most. A film company with one main site and one small one, where nearly everything is written in one place, so the mix has little to work with.
- **Signature step:** `a-third-place-makes-room`
- **Question:** Two sites hold 864 TB of data on 24 nodes. The same nodes are spread over three sites, still safe against losing one. How much do they hold? A: 576 TB. B: 864 TB. C: 1,152 TB. Answer: C.

## Tests that only this twin has

- The three columns add to 2,304 on every step.
- Raw divided by data matches Dell's table for one to four sites to within 0.01. Dell cuts 1.777 to 1.77 and does not round it.
- For n sites, two or more, the column for other sites is (data + inside) / (n - 1).
- No step puts fewer than five nodes in a building.
- With Replicate to All Sites on, step 3 holds less than step 2.

## Open questions

- The table is from the ECS 3.5 guide. Today's FAQ describes the same mixing and gives no figures. Check the 4.x guide before building.
- Dell keeps about a tenth of the capacity back for repairs and mixing. The trace leaves that out and should say so.
- How step 5 should be drawn. The burnt building's part of each column should look different from the rest, and the shortfall of 864 TB could be a number of its own.
- What a reader sees while a site is down. Dell's FAQ says some listings and writes are limited.
