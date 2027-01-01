# DellPowerVaultMD2424

A twin of PowerVault MD2424. Its one idea: **A shelf of 24 drives with no controller of its own: when its one server dies the data is whole and nobody can reach it until somebody moves two cables to a spare.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerVaultMD2424.md`](../product_specs/DellPowerVaultMD2424.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerVaultMD2424        # backend :8229, frontend :5402
```

Trace endpoint: `GET /api/orphan` (7 steps, the last 5 of them the act, `orphan`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `whole-and-out-of-reach` (`#tour/whole-and-out-of-reach`); the beat before it, `a-good-morning`, carries the question.

## The act

Where the data is, in TB. The rows add to the last column on every step.

| Step | Label | In reach | Whole, but out of reach | Lost | All the data |
|---|---|---|---|---|---|
| 2 | An ordinary morning | 200 | 0 | 0 | 200 |
| 3 | The server dies, and the data is whole | 0 | 200 | 0 | 200 |
| 4 | The cables move, and still nothing | 0 | 200 | 0 | 200 |
| 5 | The spare takes the drives in | 180 | 20 | 0 | 200 |
| 6 | The first server comes back | 200 | 0 | 0 | 200 |

Under the map the reader sets "What stands beside it" (3 choices) and "Somebody is there after" (6 choices) and "Of the 200 TB, on the shelf" (4 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **How the cables run:** 6 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/connect-sas-cables?guid=guid-62b2dfc4-2213-49fc-9550-3df27b38475e&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/md2412_md2424_om/images/GUID-4AF63A41-577C-473F-8F18-DD657FBB86AA-low.png).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- "An enclosure can only be attached to a single server." Its drives can't be split between two. [Dell PowerVault MD24xx Support Matrix, Storage enclosure rules](https://www.dell.com/support/manuals/en-us/storage-md2424/md24xx_sm/storage-enclosure-rules?guid=guid-21e333a5-afb7-40c9-a35c-1e95a5f47775&lang=en-us), read 2026-12-30.
- 2U with 24 drives of 2.5 inches standing side by side, two management modules and two power supplies. [Dell PowerVault MD2412 and MD2424 Owner's Manual, System overview](https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/system-overview?guid=guid-cb28f57e-697e-48cb-81a5-7b0451fb03af&lang=en-us), read 2026-12-30.
- "Both EMMs must be connected to the server for the enclosure to function properly." An EMM is one of the two management modules, so there are always two cables. [Dell PowerVault MD2412 and MD2424 Owner's Manual, Connect SAS cables](https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/connect-sas-cables?guid=guid-62b2dfc4-2213-49fc-9550-3df27b38475e&lang=en-us), read 2026-12-30.
- Drives that a RAID card doesn't know are called foreign. Dell says that such a set "can be imported immediately to get data access back". [Dell support article 000225870, foreign configuration on all drives of an MD24xx](https://www.dell.com/support/kbdoc/en-us/000225870/md24xx-series-foreign-configuration-on-all-drives), read 2026-12-30.
- Disks can be moved from one RAID card to another, the first card has to be offline, and the new card marks them as foreign. That is written for the generation of the PERC H840, one of the cards this shelf works with. Moving to an older generation of card is not supported. [Dell PowerEdge RAID Controller 10 User's Guide, PERC H740P and H840](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2026-12-30.
- The same guide says that what a card had accepted and not yet written is kept in the card's own memory without power, until the server starts again. [Dell PowerEdge RAID Controller 10 User's Guide, PERC H740P and H840](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2026-12-30.
- Up to eight shelves on one PERC H965e, and one such card to a server. [Dell PowerVault MD24xx Support Matrix, Storage enclosure rules](https://www.dell.com/support/manuals/en-us/storage-md2424/md24xx_sm/storage-enclosure-rules?guid=guid-21e333a5-afb7-40c9-a35c-1e95a5f47775&lang=en-us), read 2026-12-30.
- From $11,399.01, on sale in Dell's US shop. [Dell's shop, PowerVault MD series](https://www.dell.com/en-us/shop/ipovw/storage-mdseries), read 2026-12-30.
- A PowerVault ME5, which has controllers of its own, serves several servers. With two controllers, one takes over from the other with little interruption. [PowerVault ME5 Series: VMware vSphere Best Practices, Direct-attached storage](https://infohub.delltechnologies.com/l/dell-powervault-me5-series-vmware-vsphere-best-practices/direct-attached-storage-14), read 2026-12-31.

**Worked out from those**

- The spare server is ready, has the same kind of RAID card and a program that can use the data. Without those, the wait is longer than the 50 minutes here.

**Chosen for this example**

- 180 TB on the shelf and 20 TB inside the server, 40 minutes to find somebody and move the cables, 10 minutes to import, and a new mainboard on the third day.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Moving a whole shelf to another server was only known from memory. Dell's guide for the PERC H840 generation now supports it: disks move between cards, arrive as foreign and are imported. The same text for the newer H965e was not found, and neither was a page on moving from an H840 to an H965e. So the twin asks for the same kind of card and says which card the guide is for.
- The spec asked what happens to writes still in the first card's memory. Dell says the card keeps them. What becomes of them once another card has taken over the drives was not found, so the twin shows that memory as a block, keeps 'lost' at 0 for what is on the drives, and tells the reader to check the last moments of work.
- The test that one module can fail without any change was dropped. Dell calls the modules redundant and also says that both must be connected for the shelf to work properly.
- Dell's pages disagree on plain cards: the rules page says eight shelves on an HBA355e or HBA465e, the cabling page says four MD2424. The twin uses neither number in its arithmetic and names both in the options.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the data is the total and none is lost
- the shelf is connected to one server at most on every step
- a dead server takes everything out of reach
- moving the cables brings back nothing and importing does
- what was inside the server waits for the server
- whoever comes within 70 minutes makes it in two hours

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
