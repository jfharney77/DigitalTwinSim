# DellPowerEdgeR260

A twin of PowerEdge R260. Its one idea: **A small server 102 mm shorter than the one before it, so a 600 mm wall cabinet closes over its cables: what went with the length is the big disks that slid out, and changing one now means switching the server off.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeR260.md`](../product_specs/DellPowerEdgeR260.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR260        # backend :8203, frontend :5376
```

Trace endpoint: `GET /api/depth` (8 steps, the last 5 of them the act, `depth`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-door-closes` (`#tour/the-door-closes`); the beat before it, `the-old-one`, carries the question.

## The act

The room behind the front rail, in mm. The rows add to the last column on every step.

| Step | Label | Server | Cables | Left over | Rail to back wall |
|---|---|---|---|---|---|
| 3 | The empty cabinet | 0 | 0 | 600 | 600 |
| 4 | The older server goes in | 563 | 37 | 0 | 600 |
| 5 | The shorter one goes in | 461 | 75 | 64 | 600 |
| 6 | The build with large disks | 427 | 75 | 98 | 600 |
| 7 | A large disk dies | 427 | 75 | 98 | 600 |

Under the map the reader sets "Rail to back wall" (7 choices) and "Server" (3 choices) and "Room the cables need" (4 choices). The page looks up one of 84 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Six small drives:** 10 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/inside-the-system?guid=guid-59b7fa82-f062-4da4-ae07-7cf34e8b2f4b&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/r260_ism/images/GUID-3EA404E3-00AA-4913-93F6-68B7094DF25E-low.jpg).
- **Two large disks:** 5 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/inside-the-system?guid=guid-59b7fa82-f062-4da4-ae07-7cf34e8b2f4b&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/r260_ism/images/GUID-D9D994DB-DCB5-4EF9-9C46-636AF4DDC026-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- The R260 is 461.14 mm deep to its furthest point and 426.6 mm to its rear wall. A front cover adds 35.6 mm in front. Without it, 22 mm stand in front of the rail. [Dell PowerEdge R260 Installation and Service Manual, Chassis dimensions](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/chassis-dimensions?guid=guid-23338e2f-2a42-44e7-b271-3f21ddad0324&lang=en-us), read 2026-12-29.
- With the supply on a cable, and without the cover, the R260 is 426.6 mm deep. One supply and no second: 450 W on 100 to 240 V, or 700 W on 200 to 240 V. Up to five standard fans and one stronger one. At most 46.08 TB in small drives or 32 TB in large disks, and 9.61 kg. [Dell PowerEdge R260 product page](https://www.dell.com/en-in/shop/ipovw/poweredge-r260), read 2026-12-29.
- The R250, the server before it, is 563 mm to its furthest point and 534.59 mm to its rear wall. Its cover adds 35.64 mm. [Dell PowerEdge R250 manual, Chassis dimensions](https://www.dell.com/support/manuals/en-al/poweredge-r250/per250_ts_ism_pub/chassis-dimensions?guid=guid-cdc44a48-eaac-4ddf-9669-125ef503aa86&lang=en-us), read 2026-12-29.
- The R260 takes two 3.5-inch disks on cables, or up to six 2.5-inch drives. Four of the six can always be changed while it runs; with NVMe drives, the last two are listed as directly attached. [Dell PowerEdge R260 Installation and Service Manual, Drives](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/drives?guid=guid-bc1c1243-1719-45b2-9084-59f2358df6e6&lang=en-us), read 2026-12-29.
- Inside, from the front: drives, fans, one processor beside four memory slots, a riser with two card slots, a boot card and the supply. [Dell PowerEdge R260 Installation and Service Manual, Inside the system](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/inside-the-system?guid=guid-59b7fa82-f062-4da4-ae07-7cf34e8b2f4b&lang=en-us), read 2026-12-29.
- Dell's rails for the R240, R250 and R260 are 622 mm deep, need 594 mm or more between the front and rear posts, and do not let a server slide out for repair. [Dell Enterprise Systems Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-29.

**Read elsewhere**

- The R250 was sold with four 3.5-inch disks that slide out while it runs, and also with four or two on cables. [Dell EMC PowerEdge R250 Technical Guide, on a shop's site](https://cdn.shopify.com/s/files/1/0248/8539/5502/files/dell-emc-poweredge-r250-technical-guide.pdf), read 2026-12-29.
- One processor of up to eight cores, four memory slots, 128 GB at most. The 700 W supply slides in; the 450 W one is on a cable. [Dell PowerEdge R260 Technical Guide, on a reseller's site](https://szerverplaza.eu/pdf/R260-Technical%20Guide.pdf), read 2026-12-29.
- Hard disks cost far less per terabyte than SSDs. In August 2026 a 30 TB business SSD cost about $22,600 and a similar hard disk $1,216. [Notebookcheck, prices of business SSDs and hard disks](https://www.notebookcheck.net/Enterprise-SSDs-now-cost-18-6x-more-than-HDDs-prices-soar-6-5x-in-a-year.1374822.0.html), read 2026-12-30.

**Worked out from those**

- 563 less 461.14 is 102 mm, and the same with both front covers on. 461.14 less 426.6 leaves 34 to 35 mm for what stands out behind the rear wall. The twin takes this to be the end of the supply that slides out.
- Counted only to its rear wall, the R250 would leave 65 mm in the same cabinet. That is still under 75.
- A disk on cables inside the case has no way out while the server runs, so the twin switches the server off to change it. Dell's list calls these disks cabled and only the small ones hot-swappable.
- That the big sliding disks were given up to save the length is this twin's reading. Dell calls the R260 short and does not say what paid for it.

**Chosen for this example**

- The cabinet: 600 mm from the front rail to the back wall, a shelf to carry the server, and 75 mm for cables to turn a corner. Measure your own.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's rails for this server are 622 mm deep and would not go into the spec's 600 mm cabinet. The server in the story therefore stands on a shelf, and the twin says so.
- The spec's question asked about both servers at once. Here the R250 is shown first, and the question is what happens when the R260 takes its place.
- The 426.6 mm for the build with the cabled supply is on Dell's own product page as well as on a reseller's copy of the spec sheet. The drawing in the manual could not be read, so what stands out behind the rear wall on the other build is worked out from the two figures.
- The R260's price is left out, because no comparison in the twin uses it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the cabinet is 600 mm on every step
- the rows are the lengths dell gives
- the door closes exactly when the cables have their room
- the cover does not change the difference
- the older server is too long even to its rear wall
- only a large disk stops the server
- dells rails do not fit this cabinet

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
