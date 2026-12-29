# AX-770 for Azure Local: keeps running with one server gone and a drive dead in the other, and pays with three of every four terabytes

- **Twin:** [`DellAX770/`](../DellAX770/README.md) · **Family:** platform · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellVxRail` joins several servers for the first time. The spec for `DellPowerEdgeXR4000` is about the vote that decides which of two servers goes on. This one is about the data on the one that goes on.

## The idea

A branch office often gets the smallest cluster there is, two servers that mirror each other. When one is switched off for an update, the other has everything. It also has the only copy within reach. If a single drive fails in that hour, nobody can read what was on it and the whole volume stops. With exactly two servers, Azure Local offers a second layer. Each server also mirrors its own drives, so every piece of data is written four times. Then a server and a drive can be lost at the same time and the work goes on. Of four terabytes bought, one holds something.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The AX-770 is Dell's server for Azure Local with two Intel Xeon 6 processors, NVMe drives only, up to 245 TB | read from Dell, summarised ([AX System for Azure Local](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ax-system-for-azure-local)) |
| "If two drives fail at the same time, or if a server goes down and a drive fails, volumes that use nested resiliency stay online" | read from Microsoft, summarised ([nested resiliency](https://learn.microsoft.com/en-us/azure/azure-local/concepts/nested-resiliency)) |
| Four copies, two in each server on different drives. 25% of the capacity is usable. A plain mirror across two servers gives 50% | read from the same page |
| A mixed form with parity gives about 35 to 40% | read from the same page |
| Only for clusters of exactly two servers. A volume cannot be changed from one form to the other later | read from the same page |
| Microsoft recommends it for two-server clusters in production, and advises keeping one drive per server free | read from Microsoft, summarised ([plan volumes](https://learn.microsoft.com/en-us/azure/azure-local/concepts/plan-volumes)) |
| Two servers with eight drives of 4 TB each | illustrative |

**Added up:** 2 x 8 x 4 = 64 TB. One free drive in each server is 8. The other 56 hold 14 TB of data four times, or 28 TB twice. A failed drive takes 4 TB with it: 3.5 of copies and 0.5 of free room, since both are spread over all eight.

## The picture

- **The server:** [Dell's support page](https://www.dell.com/support/product-details/en-us/product/ax-770/overview) shows [a front view](https://i.dell.com/is/image/DellContent/content/dam/images/products/servers/poweredge/r770/dell-per770-16x2-5-dell-bezel-lf.psd?fmt=png-alpha&wid=3566&hei=1095). Its file name says it is a PowerEdge R770 with sixteen 2.5-inch bays behind a bezel, so it shows the machine it is made from.

The address comes from Dell's page; the picture was not looked at. With the bezel on, the drives are not visible, so pair the front and the bezel only and list the rest as not visible. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Two servers side by side, **eight drives in each**, a direct cable for storage between them, the switch to the office, the small witness outside. **One piece of data is lit in all the drives that hold it: four dots, two on each side.** A bar under each server shows copies and free room. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `both`. **Ledger:** TB of drives: holding copies, free, out of reach. The total is 64 on every step. Beside it: data nobody can read.

| Step | What happens | Copies / free / out of reach (TB) | Data lost to the users (TB) |
|---|---|---|---|
| 1 | 14 TB of data, four times | 56 / 8 / 0 | 0 |
| 2 | One server is switched off for an update | 28 / 4 / 32 | 0 |
| 3 | Within the hour a drive dies in the other. Each piece on it has its twin on another drive | 24.5 / 3.5 / 36 | 0 |
| 4 | The missing copies are made again in the free room | 28 / 0 / 36 | 0 |
| 5 | Step 3 again, on a plain mirror with 28 TB of data. The drive held the only copy of 3.5 TB that was within reach, and the volume stops | 24.5 / 3.5 / 36 | 28 |

Steps 3 and 5 make the claim together: the ledger is the same to the last digit, and one office is working and the other is not. The cost is in what each could store, 14 TB against 28.

## Components, builds and tour

- **Categories:** two servers or more, four copies or two, the form with parity, free room, the witness, updates one server at a time, drives, the cable between the servers, what runs in Azure and what here.
- **Builds:** A clinic with two servers and nobody on site, where a drive can take two days to replace. A head office with four servers, where this form is not offered and is not needed.
- **Signature step:** `the-last-copy-has-a-twin`
- **Question:** Two servers mirror each other. One is off for an update when a drive fails in the other. What do the users notice? A: nothing, there is a mirror. B: the volume stops. C: it gets slower. Answer: B, unless each server also mirrors itself.

## Tests that only this twin has

- The three figures add to 64 TB on every step.
- Steps 3 and 5 have the same ledger and different answers in the last column.
- No two copies of a piece share a drive.
- The engine refuses this form for one, three or more servers.

## Open questions

- Whether Dell sells the AX-770 as a pair, and whether its setup offers this form or somebody has to choose it by hand. Dell's guide speaks of up to 16 servers, and the page read says nothing about two.
- What the server does with its free room while the other is off. Step 4 assumes that it rebuilds inside itself.
- Whether Microsoft still advises this for all-NVMe servers. Its pages were read as they stood in November and December 2026.
