# DCI-122 PowerEdge R7625 twin: the two-socket server sold with one socket filled, where Riser Config 9's three slots, half the memory channels and no GPU are what the empty socket costs

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

The Dell PowerEdge R7625 is a 2U, two-socket AMD EPYC 9004 server that
dell.com still sells. Its starting configuration is a single 200 W EPYC
9124 in the 12 × 3.5-inch chassis with "Riser Config 9". Dell's technical
guide shows what that one-socket start means: of the sixteen riser
configurations in Table 13, Config 9 is the only one for one processor,
and it wires three slots (two x8 and one x16, 32 lanes) all to processor
1; the 24 DIMM slots are 12 per socket, so half are unusable; and GPUs are
"not supported on 12x3.5-inch configurations". The second socket is what
unlocks up to eight slots, all 24 channels and, in another chassis, up to
two double-wide 300 W or six single-wide 75 W accelerators. A third
constraint comes from the room: in ASHRAE A3 and A4, processors above
200 W and all GPUs are unsupported, which leaves 3 of the guide's 19
processors.

The twin is a rule-driven build explorer: the reader starts from Dell's
default build and adds the second processor, a different chassis, a riser
configuration, accelerators and a room class, and the twin says which
rules allow or block each step, with Dell's own table row behind every
verdict.

## Motivation

- No twin on either branch models the R7625 ("R7625" appears nowhere on
  `main`, `add-ai-factory-twins` or in this catalog). The repo has the
  R7725 (its EPYC 9005 successor, whose lesson is CXL memory beyond the
  slots) and the R7615 (DCI-112, a one-socket design). The R7625 adds the
  lesson neither has: an empty socket in a two-socket board is not just
  fewer cores. It takes slots, memory channels and accelerator options
  with it, because each is wired to a specific processor.
- It is a common purchase pattern (buy one socket now, add one later), and
  Dell's own riser table is the ground truth for what that costs.
- Every rule comes straight from one Dell table, so the twin can be
  built without a single invented figure.

## Current state

- **On dell.com (checked 2026-12-08).** The US product page for the
  PowerEdge R7625 (stored copy generated 12/04/26, retrieved 2026-12-04)
  shows "Starting at $12,198.99" with Add to Cart. Default build: AMD EPYC
  9124 3.0 GHz, 16C/32T, 64M cache (200 W), DDR5-4800; 64 GB RDIMM 5600
  MT/s dual rank (6400 MT/s RDIMMs offered at $0.00); "3.5" Chassis with
  up to 12 SAS3/SATA Drives, 1CPU, LP Adapter PERC 11"; "Riser Config 9,
  2 x8 FH + 1 x16 LP"; single 800 W mixed-mode PSU (1+0), redundant
  options from 800 W to 3200 W; processor options up to the EPYC 9754
  (128C, 360 W). Chassis options listed: up to 8 × 2.5", 12 × 3.5",
  16 × 2.5", 24 × 2.5" and EDSFF. The page lists no GPU option, only an
  NVIDIA BlueField-2 DPU.
- **Dell PowerEdge R7625 Technical Guide, Rev. A07, July 2026** (Dell
  Technologies asset PDF, read 2026-12-08, first 100,000 of 113,863
  characters):
  - Memory: "up to 24 DIMMs (12 per socket), with up to 6 TB of memory and
    speeds of up to 4800 MT/s"; "Up to 12 channels with 1 DPC per CPU".
  - Interconnect: "xGMI 32GT/sec"; "up to 128 lanes with PCI Express 5 on
    Dell platforms" (AMD's figure is "up to 160 I/O lanes with 2P"). The
    number of xGMI links is not stated.
  - Accelerators: "Up to two double wide 300W, or six single wide 75W";
    "GPU is not supported on 12x3.5-inch configurations and system
    configurations with rear module installed."
  - Table 3 lists 19 EPYC 9004 processors from 200 W (9124, 9224, 9254) to
    400 W (9684X), every one at 4800 MT/s (1 DPC). The guide does not
    mention EPYC 9005.
  - Table 13, PCIe riser configurations, slots per processor (x8 CPU 1,
    x16 CPU 1, x8 CPU 2, x16 CPU 2): Config 9 (R1B + R2A, 1 CPU) is
    2, 1, 0, 0. Every other configuration needs two processors; the widest
    by slot count are Configs 2 and 3 (2, 1, 4, 1: eight slots, 80 lanes)
    and the widest by lanes is Config 5 (0, 3, 0, 3: six x16 slots, 96
    lanes). Configs 6, 7, 10 and 11 are the only ones that allow rear
    storage.
  - ASHRAE A3 and A4 restrictions: "CPU TDP greater than 200W are not
    supported" and "Both SW and DW GPGPU/FPGA are not supported". Some
    high-TDP rows read "Requires LC", and several GPU rows give 30 °C
    rather than 35 °C; the table's layout made these rows hard to read and
    they are marked to re-read below.
- **Inconsistencies to carry into the twin, not hide.** The guide's
  feature table says "4 x PCIe Gen5 slots" and "8 x PCIe Gen4 slots" next
  to "up to eight PCIe slots"; dell.com sells 5600 and 6400 MT/s RDIMMs
  while every processor it lists runs memory at 4800 MT/s per Table 3.
- **What the repo has to build on.** `DellPowerEdgeR7725` (two-socket, same
  2U family, 24 slots), `DellPowerEdgeR6715` and DCI-112's planned
  `DellPowerEdgeR7615` rule engine, and DCI-110's planned shared
  thermal-restriction type in `twinkit`.

Derived figures (simple arithmetic, recomputed in the spec's test):
memory bandwidth per socket 12 × 4800 MT/s × 8 B = 460.8 GB/s, so 460.8
GB/s with one processor and 921.6 GB/s with two; Config 9 gives 32 lanes,
Configs 2 and 3 80, Config 5 96, all inside Dell's 128.

## Proposed design

A new twin, `DellPowerEdgeR7625`, scaffolded from `DellPowerEdgeR7725`.

1. **`backend/app/rules.py`** holds four sourced tables as data: Table 3
   (processor, cores, default TDP, cTDP range, max memory speed), Table 13
   (config, risers, CPUs, PERC, rear storage, slot counts per processor),
   the chassis list from dell.com, and the restriction rows (A3/A4: TDP ≤
   200 W, no GPU; GPU not on 12 × 3.5-inch or with a rear module). Each
   row carries its source (`guide:Table13`, `dell.com:2026-12-04`). Rows
   marked to re-read carry `verified=False` and the UI shows them as
   "reading".
2. **`verdict(build) -> list[Finding]`**, pure: each finding names the rule,
   the row and whether it allows or blocks. `Build` is processors (1 or
   2), processor model, chassis, riser config, accelerators (none, DW 300
   W × n, SW 75 W × n), rear module (yes/no), ASHRAE class.
3. **The trace is a build, not a boot**: `default` (Dell's starting build)
   → `add-gpu` (blocked: 12 × 3.5-inch, and Config 9 has no full-height
   x16 slot, see Risks) → `second-socket` (Config 9 is no longer the only
   choice; 12 more channels) → `chassis` (24 × 2.5-inch) → `riser`
   (Config 5) → `gpus` (two DW 300 W allowed) → `room` (A3: the GPUs are
   blocked, the 200 W processor stays) → `cpu-up` (9654 at 360 W: blocked
   in A3, allowed in A2).
4. **Counters**: `socketsFilled`, `dimmSlotsUsable` (12 or 24),
   `memoryBandwidthGbps` (460.8 or 921.6), `slotsWired` and `lanesWired`
   per processor, `gpusAllowed`, `processorsAllowedInRoom` (19 in A2, 3 in
   A3/A4), and `blockingRules` (the hero: which Dell rows stop this build).
5. **Map**: a top view with two sockets, 12 DIMM slots beside each, the
   four riser positions coloured by the processor they are wired to, and
   the front cage; an empty socket greys out its DIMMs and risers.

## Implementation steps

1. Re-read the technical guide's last 13,863 characters and the thermal
   restriction table from the PDF itself (the 30 °C GPU rows and "Requires
   LC" rows), and the Installation and Service Manual's system-board and
   riser pages for which slots each riser position wires to which
   processor and whether Config 9's x16 slot can take a full-height card.
2. Re-check the dell.com page live for the price, the default build and
   whether any GPU or EPYC 9005 option has appeared.
3. Write `rules.py` with the four tables and `verdict()`, and tests: Config
   9 is the only one-CPU row; Config 9 wires 32 lanes, all to CPU 1; no
   configuration exceeds 128 lanes; in A3 exactly the three 200 W
   processors pass; a GPU on 12 × 3.5-inch is blocked whatever the riser;
   a GPU with rear storage (Configs 6, 7, 10, 11) is blocked.
4. Scaffold the twin with `scripts/new_twin.py` from `DellPowerEdgeR7725`,
   wire the eight-step trace, the counters and the map; add the anatomy,
   catalog, use cases (buy-one-socket-now, GPU inference node, warm
   edge room) and tour.
5. Register the twin in the landing page and the cross-twin fact check
   (DCI-015) with the R7725's shared figures (24 slots, 6 TB).

## Acceptance criteria

- Every number the twin shows traces to a row with a source, and rows not
  yet re-read are labelled as such in the UI.
- The default build reproduces dell.com's starting configuration and
  reports exactly three wired slots, 12 usable DIMM slots, 460.8 GB/s and
  zero GPUs allowed.
- Adding the second processor changes `dimmSlotsUsable` to 24 and
  `memoryBandwidthGbps` to 921.6 and makes 15 more riser configurations
  selectable; moving to A3 reduces the allowed processors to 3 and the
  allowed GPUs to 0.
- `test_engine.py`'s shared invariants, determinism and purity checks
  pass; golden digest recorded.

## Effort estimate

L (1 to 2 days): the rule tables are already transcribed above, but the
riser-to-slot wiring and the thermal rows need a careful read of two PDFs,
and a new twin carries its anatomy, catalog, use cases and tour.

## Risks

- The full-height question: dell.com describes Config 9 as "2 x8 FH + 1
  x16 LP", so its only x16 slot is low profile and a double-wide GPU would
  not fit even in another chassis. That is an inference from the slot
  description; the manual must confirm it before the twin says so.
- The guide covers EPYC 9004 only. If dell.com begins offering EPYC 9005
  in the R7625, the processor table and memory speed rule change.
- The A3/A4 rule may be stated against default TDP or configured TDP;
  the 200 W parts have a cTDP up to 240 W, so the rule's basis must be
  read before the twin lets a reader raise cTDP in A3.
- Twin fatigue: the repo already has many PowerEdge rule twins. Its one idea
  (the socket owns the slots) should stay the headline so it does not
  repeat the R7615's GPU-versus-drives lesson.

## Status history

- 2026-12-08: Proposed (catalog update 2026-12-08 08:00 ET).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
