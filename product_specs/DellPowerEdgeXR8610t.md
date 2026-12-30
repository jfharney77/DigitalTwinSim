# PowerEdge XR8610t: gives up two of three card slots so that twice as many servers fit in the box

- **Twin:** [`DellPowerEdgeXR8610t/`](../DellPowerEdgeXR8610t/README.md) · **Family:** edge · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeXR8720t` puts a whole cell site into one sled. `DellPowerEdgeC6600` shows that a fault in one sled leaves the others alone. This twin asks how many sleds there should be. `PhysicsXR` has the heat and the fans of this family.

## The idea

At the foot of a mast there is room for one box, 2U high and shallow. Dell's XR8000 takes sleds, and there are two kinds. The tall one is a server with three card slots, and two of them fill the box. The flat one, the XR8610t, is the same server at half the height. Four fit. It has the same processor socket and the same eight memory slots, so the box holds twice the cores and twice the memory, and when one sled dies the site loses a quarter and not half. What went to make it flat are two of the three slots. Four servers with one card each have fewer slots between them than two servers with three.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "A half-width, 1U server sled optimized for dense compute on the far edge". One processor with up to 32 cores, eight memory slots, up to 512 GB | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/poweredge-xr8610t), sold through Contact Sales) |
| One x16 Gen5 slot for a half-length card of up to 45 W. No accelerator is listed. The system starts from two small drives on a card | read from the same page |
| Two 25 Gb/s ports on the board, as an option | read from the same page |
| The tall sled, XR8620t, has up to three x16 slots and the same choice of processors and memory | read in Dell's technical guide at a dealer, summarised ([guide](https://www.highendcompute.com.au/datasheets/poweredge-xr8620t-compute-sled.pdf)) |
| The box takes four flat sleds, or two tall ones, or one tall and two flat | read from the same guide |
| Two power supplies serve the whole box, from 800 to 1,800 W, hot-swap and redundant | read from Dell, summarised ([chassis page](https://www.dell.com/en-us/shop/ipovw/poweredge-xr8000r)) |
| A stopped sled can be pulled while the others work | from memory. Check in the manual before building |
| What each site runs, and which sled fails | illustrative |

**Added up:** four flat sleds give 4 x 32 = 128 cores, 2 TB and 4 slots. Two tall ones give 64 cores, 1 TB and 6 slots. One tall and two flat give 96 cores, 1.5 TB and 5.

## The picture

- **Front of the sled:** [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-xr8610t/pexr8610t_ism_pub/system-configurations-front-view-for-poweredge-xr8610t?guid=guid-96501511-2c50-46fa-af4a-4ba45ebc2dad&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/pexr8610t_ism_pub/images/GUID-7DF09D23-8E20-4885-B913-841DAA7D0428-low.jpg), twelve callouts.
- **The box with two tall sleds:** [Dell's page](https://www.dell.com/support/manuals/en-gb/oth-xr8000r/xr8000r_ism_pub/system-configurations-front-view-for-poweredge-xr8000r?guid=guid-97f8c8a5-5a60-4ae4-b262-6277098fe0b7&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/xr8000r_ism_pub/images/GUID-122297B9-726A-41C7-B4DB-BCB00948C9A2-low.png).

The addresses come from Dell's pages; the pictures were not looked at. Pair the slot, the network ports, the handle and the power button on the sled. No picture of the box with four flat sleds was found. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The box from the front: **four places, two across and two high**, and the two power supplies beside them. A tall sled covers two places. Each sled opens to the right into its parts: processor, eight memory slots, start-up card, **the card slot, or three of them**, the network ports. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `sleds`. **Ledger:** places in the box: working, stopped, empty. The total is 4 on every step. Beside it: servers working, and card slots that can be used.

| Step | What happens | Working / stopped / empty | Servers | Slots |
|---|---|---|---|---|
| 1 | Two tall sleds fill the box | 4 / 0 / 0 | 2 | 6 |
| 2 | One of them stops, and half the site with it | 2 / 2 / 0 | 1 | 3 |
| 3 | The same box with four flat sleds | 4 / 0 / 0 | 4 | 4 |
| 4 | One of them stops. Three go on | 3 / 1 / 0 | 3 | 3 |
| 5 | One tall and two flat, for a site that needs three cards in one server | 4 / 0 / 0 | 3 | 5 |

Steps 3 and 4 make the claim. The cost is in the last column: from six slots to four, one card to a server, and that card no hotter than 45 W.

## Components, builds and tour

- **Categories:** sleds flat and tall, processors, memory, the slot and what may go in it, network ports, start-up drives, power supplies, the box, heat and dust.
- **Builds:** A shop with four small jobs, tills, cameras, stock and a spare, one to a sled. A radio site whose accelerator, timing card and network card must sit in one server, which needs the tall sled and is step 5.
- **Signature step:** `slots-traded-for-servers`
- **Question:** The box holds four flat sleds or two tall ones. Which filling has more card slots? A: four flat. B: two tall. C: the same. Answer: B.

## Tests that only this twin has

- Places add to 4 on every step, and a tall sled always counts for two.
- Slots are counted from the sleds that are fitted and never typed in.
- When a sled stops, the figures of every other sled stay as they were.
- No filling has both the most servers and the most slots.

## Open questions

- Whether all four sleds can run at full load on one power supply. If they cannot, the site loses more than a quarter on the day a supply fails, and step 4 is too kind.
- Whether the flat sled takes the hottest processors the tall one does. Dell's thermal table for it exists and was not read.
- How new it is. The page lists 4th generation processors, the manual also the 5th. Ask Dell how long it will be sold.
