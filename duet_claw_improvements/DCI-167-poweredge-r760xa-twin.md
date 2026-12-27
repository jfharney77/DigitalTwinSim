# DCI-167 PowerEdge R760xa twin: four double-width GPUs at the front of a 2U box, so the processors breathe the GPUs' exhaust, and each pair of GPUs belongs to one processor

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-09

## Summary

A new twin, `DellPowerEdgeR760xa/`, for the Dell PowerEdge R760xa: a 2U,
two-socket, air-cooled server whose GPU risers sit at the **front** of the
chassis. Dell's Installation and Service Manual labels the double-width
GPU configuration "Front FH DW": riser RF1A (slots 36 and 38) hangs off
processor 1 and RF2A (slots 31 and 33) off processor 2, for up to four
double-width cards (NVIDIA H100, A100, A40 and similar, Intel PVC, AMD
MI210). A single-width configuration ("Front FH SW", risers RF1B and RF2B)
takes up to 12 NVIDIA A2 or 10 Intel ATS-M cards.

The one idea: **the GPUs breathe first.** In most GPU servers the cards sit
behind the processors or in their own airflow zone. Here the cards take the
coldest air in the room, and whatever they heat is what the processors and
memory behind them get. The twin's hero counter is
`processorInletAboveRoomC`, the temperature rise the GPUs add to the air
the processors breathe, computed from the GPU watts and the airflow
through the GPU zone. The second lesson is affinity: each GPU pair is wired
to one processor's PCIe lanes, so a job that spreads across all four cards
crosses the processor-to-processor link for half of its peer traffic
unless a GPU bridge is fitted (the manual lists configurations "with or
without GPU bridge").

## Motivation

The repo models the R760 twice (`DellPowerEdgeR760/`,
`DellPowerEdgeR760Thermal/`) but never the R760xa, which is the variant
Dell sells for PCIe GPUs in 2U. Neither existing R760 twin carries GPUs at
the intake. The XE7740 (DCI-037, implemented) is a 4U box with its own GPU
zone; the R760xa is the opposite trade, density in 2U paid for with
preheated processors. "R760xa" appears nowhere on `main` or
`add-ai-factory-twins`.

## Current state

- No `DellPowerEdgeR760xa/` directory; `git grep -i "R760xa"` finds
  nothing on either branch.
- `DellPowerEdgeR760Thermal/` has a per-part thermal model with
  recirculation and fan control that this twin should reuse rather than
  copy (`twinkit/` helpers where they exist).
- `scripts/new_twin.py <Name> --template <Twin>` creates a new twin; the
  R760 twin is the closest template.

## Sources (read 2026-12-09)

- dell.com US product page, "Dell PowerEdge R760xa Rack Server"
  (`dell.com/en-us/shop/dell-poweredge-servers/new-poweredge-r760xa-rack-server/spd/poweredge-r760xa/pe_r760xa_16902_vi_vp`):
  2U rack server, "high-performance air-cooled", up to 2 × 5th Generation
  Intel Xeon Scalable with up to 64 cores each, up to 12 PCIe slots, front
  bays "up to 6 x 2.5-inch NVMe" or "up to 8 x 2.5-inch SAS/SATA/NVMe",
  hot-swap redundant 2800 W Titanium (200 to 240 VAC or 240 HVDC) or
  2400 W Platinum (100 to 240 VAC or 240 HVDC) supplies. "Contact Sales",
  no price shown. The page also mentions a direct liquid cooling
  configuration without details.
- Dell PowerEdge R760xa Installation and Service Manual, "Expansion card
  installation guidelines" (dell.com support, stored copy 2026-10-22):
  the riser, slot and processor mapping and the maximum card counts above;
  wattage given only for Intel PVC (300 W) and ATS-M (75 W); "The
  expansion-card slots are not hot-swappable."
- Same manual, "Front view of the system": 6 × 2.5-inch, 8 × 2.5-inch
  NVMe/SAS4 or 6 × E3.S drive configurations, control panels at both ears.

Not yet read and needed before any figure is used: the manual's "Thermal
restriction matrix" and "Thermal air restrictions" (per-GPU ambient and
processor TDP limits), the system layout drawing (to confirm the exact
order of GPU cage, fans and processors front to back), and the PSU
low-line derating.

## Proposed design

Twin layout as every chassis twin: `backend/app/{models,anatomy,engine,
catalog,usecases,leveling,tour,main}.py`, frontend `ChassisView`,
controls, counters, anatomy page, catalog, use cases, tour.

Trace phases: `racked → power → post → gpuinit → load → sustained →
done`. State fields beyond the house pattern:

```python
gpu_watts: list[int]               # four cards, per the fitted card
cpu_watts: tuple[int, int]
gpu_zone_cfm: float                # from the thermal matrix or an estimate, labelled
processor_inlet_above_room_c: float  # hero counter: sum(gpu_watts)/(rho*cp*Q)
peer_bytes_cross_socket: float     # share of GPU peer traffic crossing UPI
gpu_bridge: bool
```

Physics, kept to what the sources support:

- `processor_inlet_above_room_c = P_gpu / (ρ · c_p · Q)`, with
  ρ·c_p ≈ 1,160 J/(m³·K) for room air. Illustration only until the
  thermal matrix is read: four 350 W cards (1,400 W) in 150 CFM
  (0.0708 m³/s) give about 17 K; the twin labels Q as an estimate unless
  Dell publishes it.
- Affinity: with cards 1-2 on processor 1 and 3-4 on processor 2, an
  all-to-all among four cards sends 4 of its 6 pair flows across the
  socket link without a bridge (pairs 1-3, 1-4, 2-3, 2-4); the bridge
  configuration keeps the bridged pairs off it. Counted, not timed.
- Supply check: GPU + processor + platform watts against one supply's
  rating, so the reader sees when redundancy is lost; low-line derating
  only once read from the manual.

Catalog: the DW and SW riser configurations as two choices with their
card lists exactly as the manual gives them; a `limits` line naming the
non-hot-swappable slots.

## Implementation steps

1. Read the manual's thermal restriction matrix, thermal air restrictions,
   system layout and PSU specifications; record each figure with section
   name in `sources.json`. Stop and mark estimates for anything not found.
2. `scripts/new_twin.py DellPowerEdgeR760xa --template DellPowerEdgeR760`,
   then run `scripts/gen_sources.py` and check the hand-written
   `sources.json` survived.
3. Anatomy: front drive ears, GPU cage with RF1A/RF2A (and RF1B/RF2B in
   the SW configuration), fan wall, processors, memory, rear risers R1V and
   R4T, supplies. Geometry test: every GPU region lies in front of every
   processor region in the airflow direction.
4. Engine and invariants: inlet rise ≥ 0 and zero before the GPUs draw;
   monotone in GPU watts; cross-socket pair count 4 of 6 without a bridge;
   no card in a slot the configuration does not have.
5. Frontend `ChassisView` with an airflow arrow tinted by the computed rise
   behind the GPU cage; counters; tour with a signature step
   `gpus-breathe-first`.
6. Register in `components.json`, ports, budgets, glossary, golden digests.

## Acceptance criteria

- Every product figure in the twin traces to the dell.com page or a named
  manual section; estimates are labelled in the UI.
- `processorInletAboveRoomC` equals the closed form on every step (test),
  is 0 until `gpuinit` and peaks in `sustained`.
- The DW and SW configurations show exactly the card counts the manual
  lists (4 DW; 12 A2 or 10 ATS-M SW).
- Root `pytest`, golden check, budgets and `npm run build` pass.

## Effort estimate with reasoning

L (1 to 2 days). A full twin from a template is about a day; reading the
thermal matrix and turning it into honest limits is most of the second.

## Risks

- The thermal matrix may give only allowed ambients, not airflow; then Q
  stays an estimate and the hero counter is illustrative, which the UI must
  say.
- The dell.com page gives the 5th Gen Xeon line but no TDP; processor watts
  come from Intel ARK per fitted SKU.
- The product could be refreshed by a 17G successor; the twin names the
  R760xa explicitly and the date the page was read.

## Status history

- 2026-12-09: Proposed (20:00 ET slot). dell.com product page and the
  manual's expansion-card and front-view sections read; "R760xa" matches
  nothing on either branch.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
