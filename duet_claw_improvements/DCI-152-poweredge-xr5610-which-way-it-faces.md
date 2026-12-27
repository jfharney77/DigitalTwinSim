# DCI-152 PowerEdge XR5610 twin: the 1U short-depth edge server you order facing one way for good, where the same GPU is good to 50 °C cabled from the front and 40 °C cabled from the back

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-09

## Summary

The PowerEdge XR5610 is Dell's single-socket, 1U, short-depth rugged edge
server (telecom cabinets, factory floors, ships). Dell sells it in two
chassis that differ in which side the cables, power supplies and service
access are on: **front accessed** and **rear accessed**. Dell's technical
guide says the two "cannot be converted" into each other and that their
power supplies are keyed and not interchangeable. Its thermal restriction
matrix then gives the two chassis different ceilings for the *same* parts:
an NVIDIA A2 or L4 is supported to 50 °C in the front-accessed box and to
40 °C in the rear-accessed one. So the server's 55 °C "Edge2" rating
belongs to a build *and* an orientation, and the orientation is decided
once, at order time.

This item adds a `DellPowerEdgeXR5610/` twin whose one idea is **which
way it faces is a thermal choice you make on the order form**. Its rule
engine answers "what is the highest ambient this build may run in, in
this chassis, at this altitude, and which part sets it?", on top of
DCI-110's shared thermal-restriction matrix type.

It is a different lesson from DCI-107 (XR7620: full-length GPUs set a 2U
box's ceiling). Here the box is 1U with only 75 W single-width cards, and
the part that binds changes with the chassis direction, not with the
card's size.

## Motivation

- No twin on either branch models the XR5610. It appears only as an
  example endpoint in `DellNativeEdge/backend/app/catalog.py` and its
  `CLAUDE.md` (checked 2026-12-09 with `git grep` on both branches and the
  catalog).
- Edge buyers pick front or rear access for cabinet reasons (a wall-mount
  telco rack, a cabinet open only at the front). The matrix shows the
  pick also moves ceilings by up to 10 °C, and a reader cannot change it
  later. That is a lesson none of the server twins teaches: every other
  server twin is one airflow direction.
- The −48 V DC supplies (Dell lists 800 W and 1,100 W −48 V DC units) make
  this the repo's first server twin fed from a telecom DC plant, which
  `PhysicsRackPower` and `DellPowerEdgeXR8720t` can refer to.

## Current state

What Dell's own pages say (read 2026-12-09):

- dell.com UK product page "PowerEdge XR5610" (stored copy retrieved
  2026-11-11, metadata "Last Refreshed on 11/10/2026", Contact Sales, no
  price): one 4th Generation Intel Xeon Scalable processor, up to 32
  cores; eight DDR5 DIMM slots, up to 4800 MT/s, 1 TB RDIMM; up to four
  2.5-inch SATA, SAS or NVMe SSDs, 61 TB; up to two PCIe Gen5 x16 slots;
  accelerators "Up to 2 x 75 W (single-width, full-height, half-length)";
  PSUs 1800 W and 1400 W, 1100 W and 800 W AC or 240 V DC units, and
  1100 W and 800 W −48 V DC units; height 42.8 mm; rear-accessed depth
  463 mm without bezel, front-accessed 472.7 mm; "Optional bezel or
  security bezel with dust filter".
- PowerEdge XR5610 Technical Guide, Rev. A02, December 2024: operating
  categories "ASHRAE A2/A3/A4 and Edge1 (50°C) and Edge2 (55°C)"; Edge
  continuous range −5 to 55 °C; "Maximum temperature is reduced by
  1°C/80 m … above 900 m"; no cold start below 5 °C; front- and
  rear-accessed configurations "cannot be converted"; front and rear PSUs
  keyed and not interchangeable; check and change the bezel filter every
  three months; the front-accessed bezel has a pressure sensor that says
  when to replace the filter; up to six cold-swap fans.
- The same guide's thermal restriction matrix (Appendix A, Tables 37 to
  42, front and rear), as read on 2026-12-09 through a summarising fetch,
  not copied cell by cell:
  - GPUs: A2 and L4 to 50 °C front accessed, 40 °C rear accessed; neither
    at 55 °C.
  - Drives: 2.5-inch NVMe SSDs to 35 °C in both chassis; SAS SSDs to
    45 °C; rear-accessed BOSS-N1 M.2 NVMe to 35 °C.
  - Memory: 96 GB and 128 GB RDIMMs only at 35 °C; 16, 32 and 64 GB at
    every level to 55 °C.
  - Optics: 70 °C-rated transceivers to 35 °C, 85 °C-rated to 45 °C
    (rear).
  - OCP cards: 35 °C in the rear chassis; non-Dell PCIe and OCP cards not
    supported.
  - PSUs: redundant pair required above 50 °C.
  - Processors: per-SKU heat sink (STD to HPR) by ambient; some parts not
    supported at 55 °C in the rear chassis.
- Open question: the processor table lists a Xeon Silver 4514Y, which is
  a 5th Generation part, while the product page says 4th Generation only.
  The twin must show both statements and not pick one.

In the repo: DCI-110 (Approved) defines the shared restriction-matrix
type with a source on every cell, and DCI-107 (Approved) puts the XR7620
on it. `scripts/new_twin.py` (future enhancement 50) scaffolds a twin.

## Proposed design

- `DellPowerEdgeXR5610/backend/app/rules.py` on DCI-110's matrix type:
  one matrix per chassis (`front`, `rear`), every cell carrying its table
  number and row. Functions:
  - `ceiling(build, chassis) → (limit_c, binding_parts)`: the lowest
    supported ambient over every part in the build, and the parts that
    hit it.
  - `site_ceiling(build, chassis, altitude_m) → limit_c − max(0,
    (altitude_m − 900) / 80)` for the Edge classes, with the A2 to A4
    derating kept separate if the guide gives a different slope.
  - `orientation_cost(build) → ceiling(front) − ceiling(rear)`, the
    lesson's number, with the binding part for each.
- Worked builds to pin (values to be re-checked from the PDF cell by
  cell before pinning):
  - Telco build: 32-core part, 4 × 64 GB, SAS SSDs, 1100 W −48 V DC pair,
    no GPU: 55 °C in either chassis if the processor row allows it.
  - Inference build: same plus two L4: 50 °C front, 40 °C rear
    (orientation cost 10 °C, the GPU binds in both).
  - NVMe build: any build with 2.5-inch NVMe: 35 °C in either chassis;
    the drive binds and orientation costs nothing.
  - Altitude: the inference build front accessed at 1,700 m: 50 − 10 =
    40 °C, the same as the rear chassis at sea level.
- Trace (the generator's pattern, `rules` first): order (pick chassis),
  rack (front or rear cabling drawn), power on (−48 V DC feed), warm
  cabinet (ambient climbs past each part's line), filter (the front
  bezel's pressure sensor asks for a change), hero counter
  `partsRunningAboveTheirLine`, which exists to be 0, and
  `orientationCostC` beside it.
- Map (`ChassisView`): a 1U top view with the service side highlighted,
  arrows for airflow, and each part ringed with its ceiling for the
  chosen chassis; a toggle redraws the same parts for the other chassis.

## Implementation steps

1. Re-read the technical guide's Tables 37 to 42 from the PDF (not a
   summary) and the installation and service manual's thermal matrix and
   PSU pages; record each cell's source. Settle the 4514Y question.
2. Re-read the dell.com page live (US or UK) for processor list and PSU
   options; record the date read.
3. Scaffold `DellPowerEdgeXR5610/` with `scripts/new_twin.py`.
4. Write `rules.py` on DCI-110's type with the four builds pinned and a
   property test: adding a part never raises the ceiling.
5. Engine, trace, `ChassisView`, catalog (both chassis, PSU list), use
   cases (telco cabinet, factory floor, ship), tour.
6. Register the twin in the landing page, `components.json` and
   `ports.json`; run the repo's invariant and golden tests.

## Acceptance criteria

- Every number in the twin carries a Dell source (page and date, or
  guide table and row) or is labelled an estimate.
- `ceiling` reproduces the four pinned builds, and the inference build's
  orientation cost is 10 °C with the GPU binding in both chassis.
- `partsRunningAboveTheirLine` is 0 on every step of the default trace
  and positive in a test that runs the rear chassis above 40 °C with L4s.
- The 4th and 5th Generation statements both appear as an open question.
- No change to any other twin's trace digest.

## Effort estimate

L, 1 to 2 days. The rule engine is small once DCI-110's type exists;
most of the time is the cell-by-cell transcription of six tables, the
scaffold, the map and the tour. Build after DCI-110 and DCI-107 so the
type and an edge-server example exist.

## Risks

- The matrix was read through a summary today; individual cells (for
  example which processors lose 55 °C in the rear chassis) must come from
  the PDF before anything is pinned.
- Dell may revise the matrix in a later guide revision; record the
  revision on every cell so a change shows in review.
- If DCI-110 slips, this twin would need its own matrix code; do not
  start it before DCI-110 lands.

## Status history

- 2026-12-09: Proposed (08:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
