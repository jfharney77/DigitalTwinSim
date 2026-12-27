# DCI-192 PowerEdge XE8640 twin: four 700 W H100 GPUs cooled by liquid that never leaves the box, so every watt still exits as air, on 3+1 power supplies of 2,800 W with 8,400 W usable

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-10

## Summary

The Dell PowerEdge XE8640 is a 4U, two-socket Xeon server with an NVIDIA
HGX H100 four-GPU baseboard (four 80 GB, 700 W SXM GPUs). Dell cools the
processors with air and the GPUs with what it calls liquid-assisted air
cooling (LAAC): a closed liquid loop on each GPU carries the heat to a
radiator in front of the fans, and no facility water is needed. The twin's
one idea: **liquid inside, air out.** The liquid moves 2,800 W of GPU heat
a few centimetres; the room still has to remove all of it as air. A heat
ledger on every step makes that exact: `liquidLoopWatts` is the GPU heat
the closed loops carry, `airWatts == itWatts` always, and
`facilityWaterWatts` exists to be 0.

## Sources read (this slot)

- **dell.com US product page**, "PowerEdge XE8640 Rack Server", stored copy
  retrieved 2026-09-30 (page metadata "Last Refreshed on: 09/19/2026"),
  Contact Sales, no price. Lists: two 4th Gen Xeon Scalable processors up
  to 56 cores; 32 DDR5 RDIMM slots, 4800 MT/s, maximum 4 TB; "4 NVIDIA HGX
  H100 80GB 700W SXM5 GPUs, fully interconnected with NVIDIA NVLink
  technology"; up to 8 × 2.5-inch NVMe, 122.88 TB; up to 4 PCIe Gen5 x16
  slots; 2,800 W Titanium 200 to 240 VAC or 240 HVDC redundant PSUs; up to
  6 standard fans in the mid tray and up to 5 high-performance gold fans
  at the front; air cooling for processors and liquid-assisted air cooling
  for the GPUs, "no facility water required"; 4U, 174.3 mm high, 481.91 mm
  wide, 865.54 mm deep without bezel; 61.4 kg.
- **PowerEdge XE8640 Technical Guide, Rev. A05, December 2024**
  (delltechnologies.com): 4th Gen (up to 56 cores) and 5th Gen (up to 64
  cores) Xeon, TDPs 185 W to 350 W; memory 4800 MT/s (4th Gen), 5600 MT/s
  (5th Gen), 4400 MT/s at 2 DPC, maximum 6 TB (4th Gen) or 4 TB (5th Gen);
  four PCIe Gen5 x16 FHHL slots on risers R1A (CPU1) and R4A (CPU2); four
  hot-plug PSUs in **3+1** redundancy, 2,800 W Titanium (200 to 240 VAC or
  240 VDC) or 3,200 W Titanium (277 VAC or 336 VDC), the 2,800 W 54 V unit
  needing a C21-to-C20 cord; GPUs on "LAAC" ("Close liquid cooling" in the
  acoustics table), N+1 redundancy for fans or pumps; ASHRAE A2, 10 to
  35 °C up to 900 m, then 1 °C lower per 300 m; the thermal restriction
  matrix supports every configuration at 35 °C without degradation.

## What the twin can say from Dell's figures

| Quantity | Value | Source |
|---|---|---|
| GPU heat into the closed loops | 4 × 700 W = 2,800 W | product page |
| Usable PSU capacity at 3+1 (2,800 W units) | 3 × 2,800 W = 8,400 W | guide, PSU section |
| Processor TDP ceiling | 2 × 350 W = 700 W | guide, CPU table |
| Facility water | 0 W | product page |
| Inlet limit at 1,500 m | 35 − (600 / 300) = 33 °C | guide, A2 derate |

Everything else in the power budget (memory, fans, pumps, drives, NICs,
board) is an **illustrative estimate** and must be labelled so: about
1,350 W, giving roughly 4,850 W at full load, 58 % of the usable PSU
capacity. At an illustrative 15 K air rise, 4,850 W needs about
0.28 m³/s (590 CFM) of air through the box.

## Open conflicts to record, not resolve by guessing

1. **Memory maximum:** the product page says 4 TB with 4th Gen processors;
   the guide says 6 TB with 4th Gen and 4 TB with 5th Gen.
2. **Processor generation:** the product page lists 4th Gen only; the
   guide adds 5th Gen.
3. **Baseboard label:** the page says SXM5; the guide's slot priority
   table labels the baseboard "SXM4".
4. **NVLink topology:** Dell says "fully interconnected"; the guide gives
   no link count or bandwidth per GPU pair. Read NVIDIA's HGX H100 4-GPU
   documentation before drawing any per-pair figure.

## Motivation

The repo has liquid-cooled GPU twins whose heat leaves in facility water
(XE9712, XE9785L, Vera Rubin), air-cooled ones (XE7740), an eight-GPU HGX
twin whose lesson is the NVLink domain (XE9680), and an outdoor sealed box
(XR9700) with an internal loop. None shows the middle
case that confuses buyers most: a server sold as "liquid-cooled" that
needs no water and puts its whole load into the hot aisle. The XE8640 is
named nowhere on either branch (checked `git grep -i xe8640` on both).

## Current state

- No `DellPowerEdgeXE8640/` directory; `scripts/new_twin.py` exists for
  scaffolding.
- Closest templates: `DellPowerEdgeXE9680/` (air-cooled HGX, chassis map)
  and `DellPowerEdgeXR9700/` (closed internal liquid loop in its anatomy).
- `twinkit` already has heat-ledger helpers used by the liquid rack twins.

## Proposed design

- **Trace:** a power-on and load sequence: AC on; PSUs to 3+1; fans and
  GPU pumps spin up (pump check before GPUs are released); CPUs POST; GPU
  baseboard enumerated; GPUs to load; steady state. Fields:
  `itWatts`, `gpuWatts`, `liquidLoopWatts`, `airWatts`,
  `facilityWaterWatts` (always 0), `psuUsableWatts` (8,400),
  `psuHeadroomWatts`, `pumpsRunning` (4, illustrative one per GPU),
  `inletLimitC` at the chosen altitude.
- **Invariants:** `airWatts == itWatts` on every step;
  `liquidLoopWatts == gpuWatts`; `facilityWaterWatts == 0`;
  `itWatts <= psuUsableWatts`.
- **Scenario `pump-out`:** one GPU loop's pump stops; the guide says the
  design allows N+1 for fans or pumps, so the twin shows the loop's heat
  still reaching the radiator (illustrative) and makes no throughput claim
  Dell does not make.
- **Map:** chassis top view; four GPU cold plates with short loops to a
  front radiator bank; airflow arrows front to back; a ghost "facility
  water" pair of pipes outside the chassis, struck through.

## Implementation steps

1. Re-read the US product page live and the technical guide's thermal,
   PSU and system-board sections; download NVIDIA's HGX H100 4-GPU
   documentation for the NVLink statement.
2. `scripts/new_twin.py DellPowerEdgeXE8640 --template
   DellPowerEdgeXE9680`; replace the engine with the ledger above; mark
   every non-Dell watt as illustrative in code comments and copy.
3. `sources.json` entries for the page and the guide with `howRead` and
   `dateAccessed`; the four conflicts in `README.md`.
4. Tests for the four invariants, the 8,400 W and 33 °C-at-1,500 m figures,
   and golden digests.
5. Anatomy with credited images only (Dell spec-sheet renders), catalog,
   use cases (training node vs inference node), tour.

## Acceptance criteria

- The four invariants hold on every step of the default trace and the
  `pump-out` scenario.
- Every Dell figure in the twin cites the page or the guide; the four open
  conflicts are listed, not silently resolved.
- No per-pair NVLink bandwidth appears unless NVIDIA's own document gives
  it.
- Builds and smoke tests pass like the other twins.

## Effort estimate with reasoning

L: a full twin from the scaffold (engine, anatomy, catalog, tour, tests),
with modest physics (a ledger and a derate), plus careful sourcing of four
conflicts. About 1.5 days.

## Risks

- The XE8640 is an older platform (Rev. A05 is December 2024); if Dell
  withdraws the page, the twin must say "as listed on dell.com on the date
  read".
- Readers may read "liquid" as "needs a CDU"; the copy must say no facility
  water, as Dell does.
- Pump count per GPU is not stated by Dell; keep it illustrative.

## Status history

- 2026-12-10: Proposed (16:00 ET slot). Product confirmed on dell.com's US
  page (stored copy retrieved 2026-09-30, refreshed 09/19/2026, Contact
  Sales) and in the technical guide Rev. A05 (December 2024); budget beyond
  Dell's GPU, CPU and PSU figures is illustrative.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
