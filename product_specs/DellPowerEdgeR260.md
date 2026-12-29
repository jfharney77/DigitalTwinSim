# PowerEdge R260: gave up ten centimetres of its length to fit a cabinet on the wall, and its big disks no longer slide out

- **Twin:** [`DellPowerEdgeR260/`](../DellPowerEdgeR260/README.md) · **Family:** server · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR360` is about how warm the closet gets. This one is about how deep it is. The proposed `DellPowerEdgeR350` and `DellPowerEdgeXR12` are other small servers with ideas of their own.

## The idea

A small office keeps its server in a shallow cabinet meant for network gear. The older R250 is 599 mm deep with its front cover on; the R260 is 497. Those 102 mm are what cables need to turn a corner, so one closes the door and the other does not. What went with the length is the large disks. The R250 could take four that slid out of the front. The R260 takes two, on cables behind the front panel, so changing a failed one means switching the server off. Small disks still slide out of the front.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| R260: 461.14 mm behind the mounting ears, 35.6 mm more in front with the cover on | read from Dell, summarised ([chassis dimensions](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/chassis-dimensions?guid=guid-23338e2f-2a42-44e7-b271-3f21ddad0324&lang=en-us)) |
| R250: 563 mm behind the ears, 35.64 mm in front | read from Dell, summarised ([chassis dimensions](https://www.dell.com/support/manuals/en-al/poweredge-r250/per250_ts_ism_pub/chassis-dimensions?guid=guid-cdc44a48-eaac-4ddf-9669-125ef503aa86&lang=en-us)) |
| R260: 426.6 mm deep with the cabled supply | read from Dell's spec sheet, summarised, on a reseller's site ([spec sheet](https://promotions.newegg.com/B2B/server/24-0975/images/doc/59-155-899%20Dell-poweredge-r260-spec-sheet.pdf)) |
| Two 3.5-inch disks, cabled, 32 TB at most; or up to six 2.5-inch drives, hot-swap, 46.08 TB at most | read from Dell, summarised ([drives](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/drives?guid=guid-bc1c1243-1719-45b2-9084-59f2358df6e6&lang=en-us), and the spec sheet) |
| The R250 was sold with four hot-swap 3.5-inch bays, or four or two cabled ones | read from Dell's R250 technical guide, summarised, on another shop's site ([guide](https://cdn.shopify.com/s/files/1/0248/8539/5502/files/dell-emc-poweredge-r250-technical-guide.pdf)) |
| One supply and no second, either way: 450 W cabled or 700 W | read from Dell's R260 technical guide, summarised, on a reseller's site ([guide](https://szerverplaza.eu/pdf/R260-Technical%20Guide.pdf)), and the spec sheet |
| One processor of up to eight cores, four DIMM slots, 128 GB, two slots, 1U | read from the same guide |
| On sale from $4,049 | read from Dell, summarised, stored copy of 2026-12-21 ([shop](https://www.dell.com/en-us/shop/servers-storage-and-networking/poweredge-r260/spd/poweredge-r260/pe_r260_tm_vi_vp_sb)) |
| A cabinet with 600 mm behind its front rail, and 75 mm for cables to bend | illustrative |
| The large disks were given up to save the length | inferred. Dell calls the server short and does not say what paid for it |

## The picture

[Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/inside-the-system?guid=guid-59b7fa82-f062-4da4-ae07-7cf34e8b2f4b&lang=en-us) has six inside views. Two make the comparison, as tabs:

- **2.5-inch drives, cabled supply, no shroud:** figure 3, [the picture](https://dl.dell.com/content/guides/public/Html/r260_ism/images/GUID-3EA404E3-00AA-4913-93F6-68B7094DF25E-low.jpg), 12 callouts.
- **3.5-inch disks, cabled supply, no shroud:** figure 6, [the picture](https://dl.dell.com/content/guides/public/Html/r260_ism/images/GUID-D9D994DB-DCB5-4EF9-9C46-636AF4DDC026-low.jpg), 11 callouts.

The addresses come from Dell's page; the pictures were not looked at, so the front edge and pixel sizes are still to be read. Show them live from Dell (skill, step 8). Do not copy them.

## The map

A cabinet from above, drawn to scale: **front rail, server, cables, back wall**. In the server, front to rear: drives, backplane or cables, fans, processor and four DIMMs, riser with two slots, supply. A faint outline shows **where the R250 would end**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `depth`. **Ledger:** mm behind the front rail: server, cables, left over. The total is 600 on every step. Beside it: does the door close, and is the server running.

| Step | What happens | Server / cables / left (mm) | Door | Running |
|---|---|---|---|---|
| 1 | The empty cabinet | 0 / 0 / 600 | closes | - |
| 2 | An R250 goes in. The cables get 37 mm and need 75 | 563 / 37 / 0 | does not close | - |
| 3 | An R260 goes in | 461 / 75 / 64 | closes | yes |
| 4 | The same with the cabled supply | 427 / 75 / 98 | closes | yes |
| 5 | One of its two large disks fails. To change it the server is switched off and pulled out | 427 / 75 / 98 | open | no |

Step 3 makes the claim. Step 5 is the price, and it falls only on the build with large disks: with 2.5-inch drives the same repair is done from the front with the server running.

## Components, builds and tour

- **Categories:** drive bays and how they come out, processors, memory, supplies, slots, boot card, fans, remote management, mounting.
- **Builds:** A dentist with a wall cabinet and six small drives, which gets the short server and keeps the easy repair. A camera store that wants cheap large disks, which should look at a deeper server before buying two on cables.
- **Signature step:** `the-door-closes`
- **Question:** A cabinet has 600 mm behind its rail and cables need 75. Which server lets the door close? A: both. B: only the R260. C: neither. Answer: B.

## Tests that only this twin has

- Server, cables and left over add to 600 on every step.
- The door closes exactly when the cables have 75 mm or more.
- The difference between the two servers is the same with and without the front cover, to a millimetre.
- A failed 2.5-inch drive never stops the server, and a failed 3.5-inch disk always does.

## Open questions

- Two of Dell's documents put the start of the 461.14 mm in different places: the manual measures from the ears, the guide says "without bezel". The trace uses the manual's for both servers.
- The 426.6 mm for the cabled supply is on the spec sheet. In the manual the same figure is the distance to the rear wall. Read the drawing to see what stands out behind it.
- The rails Dell sells for this server, and how shallow a cabinet they fit. That may rule out a cabinet that the server itself would fit.
- Whether an R260 with 2.5-inch drives and the cabled supply is as short. The page says so and the drawing should confirm it.
