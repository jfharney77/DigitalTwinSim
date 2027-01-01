# DellPowerEdgeXR8610t

A twin of PowerEdge XR8610t. Its one idea: **A half-height server sled for the 2U XR8000 box: four fit where two tall ones did, with the same processor socket and memory slots, and two of its three card slots are what it gave up.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeXR8610t.md`](../product_specs/DellPowerEdgeXR8610t.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeXR8610t        # backend :8206, frontend :5379
```

Trace endpoint: `GET /api/sleds` (7 steps, the last 5 of them the act, `sleds`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `slots-traded-for-servers` (`#tour/slots-traded-for-servers`); the beat before it, `half-gone`, carries the question.

## The act

Four places in the box, in places. The rows add to the last column on every step.

| Step | Label | Working | Stopped | Empty | In the box |
|---|---|---|---|---|---|
| 2 | Two tall sleds | 4 | 0 | 0 | 4 |
| 3 | One of the two stops | 2 | 2 | 0 | 4 |
| 4 | Four flat sleds | 4 | 0 | 0 | 4 |
| 5 | One of the four stops | 3 | 1 | 0 | 4 |
| 6 | One tall and two flat | 4 | 0 | 0 | 4 |

Under the map the reader sets "Sleds in the box" (7 choices) and "What stops" (2 choices) and "Cards that must share a server" (3 choices). The page looks up one of 42 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **A flat sled:** 5 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/poweredge-xr8610t/pexr8610t_ism_pub/system-configurations-front-view-for-poweredge-xr8610t?guid=guid-96501511-2c50-46fa-af4a-4ba45ebc2dad&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/pexr8610t_ism_pub/images/GUID-7DF09D23-8E20-4885-B913-841DAA7D0428-low.jpg).
- **The box with two tall sleds:** 6 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-gb/oth-xr8000r/xr8000r_ism_pub/system-configurations-front-view-for-poweredge-xr8000r?guid=guid-97f8c8a5-5a60-4ae4-b262-6277098fe0b7&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/xr8000r_ism_pub/images/GUID-122297B9-726A-41C7-B4DB-BCB00948C9A2-low.png).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- The flat sled, XR8610t: one processor with up to 32 cores, eight memory slots with up to 512 GB, one x16 slot for a card of up to 45 W, no accelerator listed. Two 25 Gb/s ports are an option. It starts from two small drives on a card. [Dell PowerEdge XR8610t product page](https://www.dell.com/en-us/shop/ipovw/poweredge-xr8610t), read 2026-12-29.
- The box takes four flat sleds, or two tall ones, or one tall and two flat. The flat sled is rated for -5 to 55 °C. Only the tall one can have a heater, for -20 to 65 °C. [Dell PowerEdge XR8000 Technical Guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr8000-technical-guide.pdf), read 2026-12-29.
- One slot in the flat sled, up to three in the tall one, the XR8620t. Up to four fans in the flat sled and eight in the tall one. "Compute, power, sleds and chassis are serviceable separately." [Dell PowerEdge XR8000 spec sheet](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr8000-spec-sheet.pdf), read 2026-12-29.
- The box is 2U high and 430 mm deep. Its power supplies are 1,400 or 1,800 W for the mains, listed as hot-swap and redundant, or 800 to 1,400 W for -48 to -60 V. [Dell PowerEdge XR8000r product page](https://www.dell.com/en-us/shop/ipovw/poweredge-xr8000r), read 2026-12-29.
- The parts on the front of the flat sled, twelve callouts. [Dell PowerEdge XR8610t Installation and Service Manual, front view](https://www.dell.com/support/manuals/en-us/poweredge-xr8610t/pexr8610t_ism_pub/system-configurations-front-view-for-poweredge-xr8610t?guid=guid-96501511-2c50-46fa-af4a-4ba45ebc2dad&lang=en-us), read 2026-12-29.
- The front of the box with two tall sleds and two supplies. [Dell PowerEdge XR8000r Installation and Service Manual, front view](https://www.dell.com/support/manuals/en-gb/oth-xr8000r/xr8000r_ism_pub/system-configurations-front-view-for-poweredge-xr8000r?guid=guid-97f8c8a5-5a60-4ae4-b262-6277098fe0b7&lang=en-us), read 2026-12-29.

**Read elsewhere**

- Both sleds take the same processors, up to 205 W, and the same memory. [Dell PowerEdge XR8620t technical guide, at a dealer](https://www.highendcompute.com.au/datasheets/poweredge-xr8620t-compute-sled.pdf), read 2026-12-29.
- NVIDIA's L4 card draws up to 72 W, too much for a 45 W slot. [NVIDIA L4](https://www.nvidia.com/en-us/data-center/l4/), read 2026-12-30.
- Smaller cards exist: NVIDIA's A2 can be set to 40 W. Dell lists none for this sled. [NVIDIA A2](https://www.nvidia.com/en-us/data-center/products/a2/), read 2026-12-30.

**Worked out from those**

- Four flat sleds: 128 cores, 2 TB and 4 slots. Two tall ones: 64 cores, 1 TB and 6 slots. One tall and two flat: 96 cores, 1.5 TB and 5 slots.
- When one sled stops, the others go on. Each has its own processor, memory, drives and fans, and only the supplies are shared, so this follows. Dell's pages say that sleds are serviced separately and do not say in so many words that the others keep running meanwhile.

**Chosen for this example**

- The sites, what runs on them and which sled stops.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Whether a sled can be pulled while the others run was looked for again and not found in so many words. The twin marks it as worked out and shows a sled that stops, not one that is pulled.
- The flat sled has no heater and stops at -5 to 55 °C, while the tall one reaches -20 to 65. The spec did not have this; it is part of the price now.
- Whether one supply can carry four sleds at full load was not found. The twin says so where it speaks of the supplies.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- four places on every step and a tall sled counts twice
- slots are counted from the sleds
- a fault costs half or a quarter
- after one fault both boxes have three slots
- a stopped sled leaves the others as they were
- no filling has both the most servers and the most slots
- no number of flat sleds puts three cards in one server

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
