# DCI-177 PowerEdge R7725xd twin: 24 Gen5 NVMe drives and no RAID controller in a 2U AMD box, where the drives can read about three times faster than the network can carry, and the lanes they need do not fit Dell's "up to 128" without an answer to where they come from

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-10

## Summary

A new twin, `DellPowerEdgeR7725xd/`, for Dell's storage-dense two-socket AMD
EPYC 9005 server, the platform Dell names as the first host for its
software-defined storage (the repo's own `DellExascale` and `DellObjectScale`
twins say so in their copy, but no twin models the server itself).

The one idea: **the drives outrun the wire.** Twenty-four Gen5 x4 NVMe drives
have far more read bandwidth than the node's network slots can send, so for
a storage node the binding constraint is the network, not the flash, and the
spare drive bandwidth is what a rebuild or a scrub spends locally without
touching the wire. The trace follows one read-heavy client burst, then a
drive failure and its local rebuild, and keeps a ledger of GB/s at three
places: drives, PCIe, wire.

Hero counter: `driveToWireRatio` (computed, about 3.4 with the estimated drive
rate and Dell's 800 GbE figure). Supporting counters: `wireGbps`,
`driveReadGbps`, `rebuildGbpsOnWire` (exists to be 0 for a local rebuild of
erasure-coded data held on this node, and nonzero for a network rebuild).

## Motivation

- It is a current Dell product with no twin. `git grep R7725xd` finds it
  only in `DellExascale/backend/app/catalog.py`, `DellExascale/sources.json`,
  `DellObjectScale/README.md` and `DellObjectScale/backend/app/anatomy.py`,
  as the host those products run on. The catalog has never had it.
- It is a different story from the modeled `DellPowerEdgeR7725` (CXL memory
  outside the DIMM slots) and from DCI-067's lane-budget R670: here the
  question is the ratio of storage bandwidth to network bandwidth, which
  every software-defined storage twin in the repo assumes without drawing.

## Current state

- No `DellPowerEdgeR7725xd/` directory on `main` (head `651374e`) or
  `add-ai-factory-twins` (head `5a22ed8`).
- `DellPowerEdgeR7725/` is the nearest template (same processors, 2U, 24
  DIMM slots, `anatomy.py` with `e3s-nvme`, `fans`, `pcie-slots`,
  `ocp-nic`, `psus` regions).
- `DellExascale/backend/app/catalog.py` already quotes Dell describing the
  R7725xd "at up to 800 GbE per node"; that figure is reused here with its
  source, not re-typed.

### Sources read for this spec

- **dell.com US product page**, `www.dell.com/en-us/shop/ipovw/poweredge-r7725xd`
  (stored copy retrieved 2026-12-04, page metadata "Last Refreshed on:
  12/03/2026"): two 5th Generation AMD EPYC 9005 processors, "up to 192
  cores per processor"; 24 DDR5 RDIMM slots, up to 6400 MT/s, 3 TB maximum;
  front bays "24 x 2.5-inch U.2 Gen5 NVMe (SSD) and 40 x E3.S/L Gen5 NVMe",
  no mid or rear bays, BOSS-N1 DC-MHS boot; storage controllers N/A (no
  PERC); "Up to five PCIe slots (x16 connectors)" while listing six x16
  slots (2, 3, 4, 7, 8, 9); OCP NIC 3.0; 1500, 1800, 2400 or 3200 W
  Titanium supplies; 2U, 86.8 × 482.0 × 802.4 mm, up to 26.95 kg. No price;
  Contact Sales only.
- **PowerEdge R7725xd Technical Guide**, Rev. A03, June 2026: "Up to 128
  lanes of High Speed I/O" (not said whether per socket); xGMI3 up to
  32 Gbps, link count not given; Table 17 riser configurations 1, 3 and 4
  (4 "not available at product launch"); processors from 200 W (9255, 9335)
  to 500 W (9965, 9755), 500 W parts with the T-wing shroud and heat sink;
  Table 40: A2 10 to 35 °C (T-wing and HPR fan for CPUs over 401 W), A3
  5 to 40 °C (CPUs over 240 W not supported), A4 5 to 45 °C (over 195 W
  not supported); Table 43: the 24 × U.2 Gen5 configuration at 35 °C,
  "Six fan modules are required for a dual-processor system". The guide's
  internal-storage section lists only the 24 × U.2 configuration, and its
  last 12,553 characters were not read.

## Proposed design

`DellPowerEdgeR7725xd/backend/app/`:

- `bandwidth.py` (pure):
  - `gen5_link_gbps(lanes) = lanes × 32 GT/s × 128/130 / 8` = 15.75 GB/s for
    x4, 63.0 GB/s for x16 (PCIe 5.0 line rate and encoding, standard).
  - `drive_side_gbps(n, per_drive)` = `n × min(per_drive, link)`.
  - `wire_gbps(gbe)` = `gbe / 8` (800 GbE gives 100 GB/s).
  - `ratio()` = drive side / wire. With 24 drives at an estimated 14 GB/s
    sequential read (estimate; replace with a Dell-shipped Gen5 drive's
    datasheet), 336 GB/s against 100 GB/s: **3.36**. At the link ceiling
    (378 GB/s) it is 3.78. The 40 × E3.S layout gives 630 GB/s of links.
  - `rebuild_time_h(capacity_tb, rate_gbps)` for a local rebuild against a
    network one, with the rate as the drive-side headroom left after client
    reads, or the wire share left after client traffic.
- `lanes.py`: a lane ledger for the 24-drive build: 24 × x4 = 96 drive lanes,
  five x16 slots = 80, so 176 Gen5 lanes against the guide's "up to 128".
  The twin does **not** decide how Dell closes that gap (PCIe switches on
  the backplane, slots shared with drives, or 128 meaning per socket with
  fewer xGMI links). It records the three readings and refuses to draw a
  topology until a Dell block diagram or AMD's two-socket lane figure is
  cited, and the anatomy draws the backplane-to-processor path dashed until
  then.
- `engine.py`: phases `idle → client-burst → saturate → drive-fail →
  rebuild → steady`, each state carrying the three GB/s figures,
  `driveToWireRatio`, `rebuildGbpsOnWire` and `activeRegions`.
- `anatomy.py`: 24 front U.2 bays in one row ahead of six fans, two sockets,
  24 DIMMs, the riser slots with two 400 GbE NICs (illustrative, giving the
  800 GbE), OCP, BOSS, two PSUs; geometry tests that the drive row spans the
  front and nothing sits between the drives and the fans.

## Implementation steps

1. Read the technical guide's remaining 12,553 characters and look for a
   system block diagram and a statement of how the 24 drives attach;
   record what it says or that it says nothing.
2. Find AMD's EPYC 9005 two-socket PCIe lane figure on amd.com and a
   Gen5 U.2 drive that Dell ships in this server, with its sequential read
   rate.
3. `scripts/new_twin.py DellPowerEdgeR7725xd --template DellPowerEdgeR7725`.
4. Write `bandwidth.py` and `lanes.py` with tests: 15.75 GB/s per x4 link
   to two decimals, the 3.36 ratio under the stated estimate, 176 versus
   128 lanes flagged as unresolved.
5. Write the engine and the trace invariants: wire never above 100 GB/s;
   drive side never above 24 × 15.75; local rebuild puts 0 GB/s on the wire;
   network rebuild puts exactly its rate on the wire and reduces the client
   share by the same amount.
6. Anatomy, catalog, tour, use cases, golden digest, README with the
   sources above.

## Acceptance criteria

- Every hardware figure in the twin carries a source from the list above
  or is marked as an estimate in code and copy.
- `driveToWireRatio` is computed, not typed, and equals drive side / wire.
- The lane gap is shown as an open question, never as a drawn topology.
- The 24-drive layout is the default; the 40 × E3.S option is shown only as
  the product page's claim beside the guide's 24-drive-only storage section.
- Backend tests, frontend build and the repo's fact-consistency check
  (DCI-015) pass, and the 800 GbE figure matches `DellExascale`'s.

## Effort estimate with reasoning

L (1 to 2 days). Template copy from the R7725 twin, two small pure modules
with tests, a new engine and anatomy, and source reading that is not done
yet (block diagram, AMD lane count, drive datasheet).

## Risks

- **Dell's own pages disagree** (five or six x16 slots; 40 E3.S on the
  product page, only 24 U.2 in the guide's storage section). The twin says
  so rather than picking one silently.
- **Drive rate is an estimate.** The ratio moves with it, but stays above 3
  for any Gen5 drive above about 12.5 GB/s; below that, say so.
- **Overlap with DCI-067** (R670 lane budget). This item uses lanes only to
  ask where they come from; the lesson is bandwidth to the wire.

## Status history

- 2026-12-10: Proposed (04:00 ET slot). dell.com US page (stored copy
  2026-12-04, refreshed 12/03/2026) and the technical guide Rev. A03 read
  through a summarizer; ratio from the closed form with the drive rate as
  an estimate.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
