# DCI-357 Dell 15 (DC15250) twin: one memory module is one channel, so the build Dell sells with a single 16 GB stick runs its graphics as "Intel UHD" on 41.6 GB/s instead of "Iris Xe" on 83.2 GB/s, and the graphics' ridge point doubles from 24 to 48 operations a byte (estimates for everything past Intel's and Dell's figures)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-16

## Summary

The **Dell 15 (DC15250)** is Dell's mainstream 15.6-inch laptop. On
dell.com's US store the build on sale (read 2026-12-16 at
`dell.com/en-us/shop/laptop-computers/spd/dell15laptopdc15250`) is
$1,099.99 with Add to Cart: Intel Core i7-1355U, **16 GB as 1 x 16 GB
DDR5**, a 54 Wh 4-cell battery and a 15.6-inch FHD 120 Hz panel. The page's
title says "Intel Iris XE Graphics"; its own spec list says "Intel UHD
Graphics". Both are right, and the difference is the lesson.

Intel's specification page for the i7-1355U lists the graphics as "Intel
Iris Xe Graphics (eligible)" with 96 execution units at up to 1.3 GHz, two
memory channels, DDR5 up to 5200 MT/s, and this footnote: to use the Iris Xe
brand "the system must be populated with 128-bit (dual channel) memory",
otherwise the system uses the Intel UHD brand. Intel's support article
000094617 says the same ("On the system with single-channel memory, Intel
Iris Xe Graphics will function as Intel UHD Graphics"), and Dell's
knowledge-base article 000203922 says it "happens when the computer is
shipped with one memory module" and that the fix is two modules.

One SO-DIMM is one 64-bit channel. The twin's one idea: **the second stick
is the graphics card.**

| | 1 x 16 GB (as sold) | 2 x 8 GB |
|---|---|---|
| Memory width | 64 bit | 128 bit |
| Peak bandwidth at 5200 MT/s | 41.6 GB/s | 83.2 GB/s |
| Graphics name | Intel UHD | Intel Iris Xe |
| Graphics peak FP32 (96 EU x 16 x 1.3 GHz) | 2.0 TFLOP/s | 2.0 TFLOP/s |
| Ridge point (FLOP per byte) | 48 | 24 |
| A game pass at 10 FLOP/byte | about 0.42 TFLOP/s | about 0.83 TFLOP/s |
| Panel scan-out (1920 x 1080 x 4 B x 120 Hz) | 1.0 GB/s, 2.4 % | 1.2 % |

Everything below the graphics name is arithmetic on Intel's numbers, and
the 10 FLOP/byte workload is illustrative. The module is rated 5600 MT/s on
dell.com, but the processor's ceiling is 5200, so the twin runs at 5200.

## Motivation

- The suite has no budget laptop, and no twin where one purchasing choice
  halves a subsystem. Shoppers see "Iris Xe" in a title and get UHD.
- `DellProPrecision5` teaches the opposite case: its LPCAMM2 module is
  dual-channel from one module, and its catalog says SO-DIMMs need two
  sticks. This twin is that sentence made into a machine.
- The roofline lesson of the GPU twin (spec_04) reappears on a real Dell
  product: halve the bandwidth and the ridge point moves right, so more
  work becomes memory-bound.

## Dell and Intel sources (re-read live before building)

- dell.com US product page for the DC15250 (above): price, Add to Cart, the
  one listed build. The page also showed "This action is not currently
  available due to a technical issue" beside the button when read.
- Dell 15 DC15250 Owner's Manual on dell.com support: the battery options
  (3-cell 41 Wh and 4-cell 54 Wh) were readable; **the memory, processor,
  graphics and power-adapter pages returned no data when read**, so the
  slot count, the supported module configurations and the adapter wattage
  are not confirmed. The twin must not state them until read.
- Dell KB 000203922, "Intel Iris Xe Graphics Shows As Intel UHD Graphics on
  a Dell Desktop or Laptop".
- Intel ARK, Core i7-1355U specifications; Intel support article 000094617.

## Current state

- No twin models the DC15250 or any single-channel laptop (`git grep
  DC15250` finds nothing on either branch).
- `DellProPrecision5/backend/app/catalog.py` and `anatomy.py` describe
  dual-channel from one LPCAMM2 module.
- `PhysicsClient` models laptop power and thermals, not memory width.
- `GPU/backend/app/engine.py` has the roofline (`analyze()`, ridge point)
  this twin can reuse in words, not code.

## Proposed design

- `python3 scripts/new_twin.py Dell15Laptop --template DellProPrecision5`.
- `backend/app/memory.py` (pure): `channels(modules)`,
  `peak_gbps(channels, mts)`, `graphics_brand(channels)` (Intel's rule),
  `attainable(flops_per_byte, peak_flops, gbps)`, `scanout_share(...)`.
- Trace phases: `boxed → boot → enumerate → brand → render → upgrade →
  reboot → render2 → done`. `enumerate` reads one module at 5200 MT/s;
  `brand` shows the driver naming UHD; `render` runs the illustrative game
  pass memory-bound; `upgrade` adds a second module; `render2` doubles the
  attainable rate.
- Hero counter `bandwidthLeftOnTheTable` in GB/s: 41.6 with one module, 0
  with two. Signature tour step `second-stick-is-the-graphics-card`.
- `BoardView` draws two SO-DIMM sockets only once the manual confirms two;
  until then the anatomy says "slot count not confirmed".

## Implementation steps

1. Re-read the dell.com page live and the owner's manual memory, GPU and
   power-adapter pages (or the PDF). Record slot count and every listed
   memory configuration in `sources.json` with the retrieval date.
2. Scaffold with `new_twin.py`; replace every template claim the
   placeholder tests flag.
3. Write `memory.py` with tests pinning 41.6 / 83.2 GB/s, 48 / 24 FLOP/B,
   the brand rule, and `scanout_share` 0.024 / 0.012.
4. Write the engine and anatomy; `bandwidthLeftOnTheTable` must be computed
   from `memory.py`, never typed.
5. Catalog: the two memory layouts, the two batteries Dell lists, the
   processor. Use cases: a student build, a light gaming build, an
   upgrade.
6. Cross-link from `DellProPrecision5`'s memory catalog entry.

## Acceptance criteria

- Every Dell or Intel figure carries a source and date; every derived
  figure is labelled as derived or illustrative.
- `graphics_brand(1) == "Intel UHD Graphics"` and `graphics_brand(2) ==
  "Intel Iris Xe Graphics"`, tested.
- The trace's attainable rate exactly doubles from `render` to `render2` for
  a workload below the single-channel ridge, and is unchanged for one above
  48 FLOP/B (tested).
- No slot count, configuration list or adapter wattage appears until read
  from Dell.

## Effort estimate

L (about 1.5 days): a new twin from a template, a small pure model, the
usual catalog, tour and leveled prose, and a sourcing pass on manual pages
that did not load the first time.

## Risks

- Dell may change the listed build or add a 2 x 8 GB option; the twin
  should key off configurations, not the one build.
- "Function as UHD" is a brand rule; the execution units are unchanged.
  The twin must not say the graphics lose units, only bandwidth.
- The i7-1355U is 13th generation; if Dell moves the DC15250 to a newer
  processor the rule may differ (Intel Arc branding has its own rule).
  Re-check ARK for whatever processor is on sale.

## Status history

- 2026-12-16: Proposed (catalog run, 04:00 ET slot, started from the
  channel). dell.com product page read 2026-12-16; Intel ARK stored copy
  retrieved 2026-12-15; Intel and Dell support articles read 2026-12-16.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
