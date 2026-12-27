# DCI-032 PowerEdge R960 twin: four sockets, one memory, and most of it is remote

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Model the Dell PowerEdge R960, Dell's four-socket 4U rack server, as a
scale-up memory twin. The lesson is the opposite end of the R9810 twin's "one
socket, so nothing to cross": with four processors sharing one 16 TB memory
image, a thread that is not placed with its data reaches a remote socket for
most of its accesses. The twin plays a large in-memory database being loaded
and queried twice, once with memory interleaved across all four sockets and
once with NUMA-aware placement, and its counters show the local share of
accesses, the average access latency and the usable memory bandwidth per
socket.

## Motivation

- Every server twin on both branches is one or two sockets: `DellPowerEdgeR770`,
  `R7725`, `R9825` (two-socket), `R9810` (one-socket), `T560`, the XE GPU
  servers. Four-socket servers appear only as a word in
  `DellPowerEdgeMX7000/` and `DellDataLakehouse/`. The R960 is named nowhere
  on either branch (searched `add-ai-factory-twins` head `41255e5` and `main`
  head `651374e`).
- Scale-up memory is a real buying reason that no twin teaches: a large
  in-memory database needs terabytes in one address space, and the price of
  that address space is non-uniform memory access.
- DCI-002 (R6715) and DCI-027 (R570) cover the one-socket end. This item
  covers the other end, so the catalog spans one, two and four sockets.

## Confirmed on dell.com (read 2026-12-04)

Read the same day:

- Dell Canada product page, `https://www.dell.com/en-ca/shop/ipovw/poweredge-r960`
  (page "Last Refreshed on: 12/03/2026"). It shows **Contact Sales** and
  **View Tech Specs**, with no price and no configure or buy button: the
  product is listed and sold through sales, not the online store. Figures, as
  the page states them:
  - "4U rack server"; height 174.3 mm, width 482 mm, depth 883.195 mm with
    bezel; maximum weight 60.2 kg.
  - "Up to 4 x 4th Generation Intel Xeon Scalable processor with up to 60
    cores per processor and with optional Intel QuickAssist Technology";
    chipset Intel C741.
  - Memory: 64 DDR5 DIMM slots, RDIMM, "DIMM Speed Up to 4800 MT/s",
    "Maximum RAM RDIMM 16 TB".
  - Up to 12 PCIe Gen5 slots; accelerators "Up to 4 x 400 W DW".
  - Front bays: options from 8 to 32 × 2.5-inch SAS/SATA, up to 24 × 2.5-inch
    NVMe, or up to 16 × EDSFF E3.S Gen5 NVMe; PERC H965i, H755, H355,
    HBA355i internal, HBA355e external, S160 software RAID, BOSS-N1 boot.
  - Network: optional 1 GbE LOM card, optional OCP 3.0 card.
- Dell's Installation and Service Manual, processor specifications page
  (`dell.com/support/manuals/.../per960_ism_pub/processor-specifications`):
  read through a summary only, which says it lists 4th Gen Xeon Scalable "H"
  SKUs, up to four processors. **Re-read this page directly before
  building.**

Not found on the pages read, so **not to be invented**: the UPI link count and
topology between the four sockets, PSU wattages and count, supported GPU
models, and the memory speed at two DIMMs per channel. The manual's table of
contents has "Memory specifications" and "PSU specifications" pages; read them
and Dell's R960 technical guide to fill these in, and mark every number the
twin uses with its source in `sources.json`.

## Current state

- No R960 directory, catalog entry or mention on either branch.
- The nearest structure to copy is `DellPowerEdgeR9810/` (single socket,
  announced-not-shipping caveats) and `DellPowerEdgeR9825/` (two-socket
  consolidation trace). Both follow `ACTIVE_TWIN_SPEC.md`'s layout: pure
  `engine.py`, `anatomy.py`, `catalog.py`, `tour.py`, leveled prose, tests.
- A new twin is registered by adding a row to `scripts/gen_components.py`'s
  editorial table and a port in `ports.json`, then running
  `scripts/gen_components.py` and `scripts/gen_sources.py`. The Visual set
  (`aef1dbd`) added thumbnails, OG tags and posters that a new twin must also
  get (`gen_thumbnails.py`, `gen_og_tags.py`,
  `gen_posters.py`).

## Proposed design

**Derived arithmetic the trace rests on** (computed from Dell's figures plus
one stated assumption, all labelled "derived" in the twin):

- 64 slots across 4 sockets is 16 DIMMs per socket. 4th Gen Xeon Scalable has
  8 DDR5 channels per socket (assumption to confirm in Dell's technical
  guide), so this is 2 DIMMs per channel.
- Peak memory bandwidth per socket at 4800 MT/s: 8 channels × 4800 MT/s × 8
  bytes = 307.2 GB/s; four sockets, 1,228.8 GB/s. If Dell's memory page
  gives a lower speed at 2 DIMMs per channel, both numbers scale with it,
  and the twin must use Dell's figure.
- 16 TB over 4 sockets is 4 TB local to each.

**NUMA model (illustrative, the shape is the content).** Two placement
policies over one workload of `T` threads spread evenly across sockets:

- *Interleaved:* pages striped across all four sockets, so a thread's access
  is local with probability `1/4` and remote with `3/4`.
- *NUMA-aware:* each thread's working set allocated on its own socket, so the
  local fraction is `1 − s`, where `s` is the workload's shared-data fraction
  (a scenario input; default 0.1).

Average latency `L = p_local · L_local + (1 − p_local) · L_remote`, with
`L_remote / L_local` a stated, labelled ratio (default 1.7, illustrative,
until Dell's or Intel's figure is found). Usable bandwidth per socket is
limited by the local channels for local traffic and by the socket
interconnect for remote traffic; the twin models the interconnect as one
capacity number per socket pair and leaves its value labelled "illustrative"
until the UPI topology is confirmed. The worked default, which the tests pin:
interleaved `p_local = 0.25` gives `L = 1.525 · L_local`; NUMA-aware with
`s = 0.1` gives `p_local = 0.9` and `L = 1.07 · L_local`.

**Trace** (about ten steps): power-on and memory training of 64 DIMMs (the
long step, with no invented time, only "longest of the trace"); the database
loads 12 TB; the query phase runs interleaved; the same phase runs
NUMA-aware; a socket is taken offline for service and the twin shows that a
quarter of memory goes with it. Counters: local share, average latency
multiple, bandwidth per socket, memory used of 16 TB, sockets online.

**Anatomy:** a 4U map with four sockets, sixteen DIMM slots per socket drawn
as two rows per channel, the 12 PCIe slots, the front bay options and the
socket-to-socket links drawn as "topology to confirm" until sourced.

## Implementation steps

1. Read Dell's R960 technical guide and the manual's memory and PSU pages;
   write `DellPowerEdgeR960/sources.json` with every figure and its URL.
2. Copy `DellPowerEdgeR9825/`'s structure into `DellPowerEdgeR960/` and
   register it with `scripts/gen_components.py`.
3. Write `engine.py`: the pure NUMA functions above and the trace, with the
   repo's purity check.
4. Tests: the derived arithmetic (16 per socket, 307.2 GB/s per socket at
   4800 MT/s, 4 TB local), latency identities for both policies, memory used
   never above 16 TB, sockets-offline removes exactly a quarter.
5. `anatomy.py`, `catalog.py` (only Dell's options), `tour.py`, leveled text.
6. Frontend from the twin-ui shell; thumbnails, OG tags, poster; smoke light
   and dark.

## Acceptance criteria

- Every hardware figure in the twin traces to a Dell page in `sources.json`;
  `scripts/gen_sources.py --check` passes.
- No UPI, PSU or GPU-model figure appears unless sourced; until then the
  anatomy labels them "to confirm".
- The latency and local-share tests above pass, and the interleaved and
  NUMA-aware runs differ only in placement.
- The twin is registered, built and passes `scripts/smoke.sh` light and dark.

## Effort estimate with reasoning

**L (1 to 2 days).** A new twin follows a well-worn scaffold, but this one
needs a careful source pass (three Dell documents, one of which was only seen
through a summary) and a new kind of model (NUMA placement) with its own
tests and leveled explanations at five reading levels.

## Risks

- **Not in the online store.** Dell sells it through sales only. The twin
  should not quote a price.
- **Generation.** The page lists 4th Gen Xeon only. If Dell refreshes the
  R960 or replaces it, the twin must follow; add it to the watch list
  `future_enhancements/43` proposes.
- **Invented latency.** The remote-to-local ratio is the number most likely
  to be made up. Keep it labelled illustrative unless a Dell or Intel figure
  is found.

## Status history

- 2026-12-04: Proposed. Dell Canada product page read the same day; the
  manual's processor page seen through a summary only.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerEdgeR960/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Bus rate is 281.6 GB/s per socket at two DIMMs per channel, not 307.2. Socket-link topology marked "to confirm".
