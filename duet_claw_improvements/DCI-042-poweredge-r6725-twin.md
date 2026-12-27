# DCI-042 PowerEdge R6725 twin: two 500 W processors in 1U, and the processor you pick decides whether the box needs liquid

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-05

## Summary

Add a `DellPowerEdgeR6725/` twin for Dell's 1U, two-socket AMD EPYC 9005
rack server. Its one idea: in 1U the processor choice is also the cooling
choice. Dell's own configurator ships a heatsink rated "CPU less than or
equal to 240W", offers EPYC parts up to 500 W in the same chassis, and its
manual says Direct Liquid Cooling is "for required CPU SKU and/or
configurations". The twin walks one order from the processor pick to a
cooling verdict (air at a given ASHRAE class, or DLC required) and then
runs the box, showing the heat that air must carry in a 1U height against the
same heat in the R7725's 2U. It is the first twin in the repo where a
purchase-time pick moves the box from air to liquid.

## Motivation

- The repo models the R7725 (2U, same processors, `DellPowerEdgeR7725`,
  about CXL memory), the R760 thermal map (2U Intel, air only, with
  heatsink validation in `validation.py`) and liquid racks (XE9712,
  IR7000, XE8812), but no box where *one server* crosses from air to liquid
  because of the processor bin. That is the decision a buyer actually meets
  on this product's configurator.
- 1U halves the fan diameter and heatsink height of 2U while the processors
  stay the same, so the R6725 against the R7725 is the cleanest
  like-for-like the catalog can offer for "what does height buy".
- The R6725 is named in the repo only in `DellPERC13`'s support lists
  (`anatomy.py` line 60, `catalog.py` line 311). No twin, catalog item or
  `future_enhancements/` spec models it; DCI-002 is the one-socket R6715 and
  its lesson is the second DIMM per channel, not cooling.

## Confirmed on dell.com (read 2026-12-05)

Sources, each read the same day:

- Dell UK product page, `https://www.dell.com/en-uk/shop/ipovw/poweredge-r6725`:
  "Starting at £26,926.21" (£22,438.51 excluding VAT) with an "Add to
  Basket" button, so it is a current, orderable product. Its configurator
  lists processors from "AMD EPYC 9015 3.60GHz, 8C/16T ... (125W)" to
  "AMD EPYC 9965 2.25GHz, 192C/384T, 384M Cache (500W)", with the 9755 at
  500 W and the 9475F at 400 W; Processor Thermal Configuration "Heatsink
  for 2 CPU Configuration (CPU less than or equal to 240W)"; environment
  options "ASHRAE A2, 35C", "ASHRAE A3, 40C" and "ASHRAE A4, 45C" at no
  charge; "6400MT/s RDIMMs" from 16 GB to 128 GB; "Dual, Fully Redundant
  (1+1), Hot-Plug MHS Power Supply, 1100W MM (100-240Vac) Titanium" as the
  default PSU, with 800 W, 1500 W and 1400 W -48 VDC options; "PowerEdge 1U
  High Performance Silver Fan"; OCP 3.0 NIC; riser configurations of 2 or 3
  x16 low-profile Gen5 slots. Part of this page was read through a summary
  (iDRAC10 tiers); those rows are marked to re-read.
- Dell Installation and Service Manual, "System configurations and
  features": "1U server", "Two 5th Generation AMD EPYC 9005 Series
  processors with up to 192 Zen5 cores per processor", "24 DIMM slots",
  "Optional Direct Liquid Cooling (DLC for required CPU SKU and/or
  configurations", "Two redundant AC or DC power supply units", drive
  options from 4 × 3.5-inch to "Up to 20 x EDSFF E3.S Gen5 NVMe + Rear 2 x
  EDSFF E3.S Gen5 NVMe".
- Same manual, memory page: "24, 288-pin, One DIMM Per Channel" at
  "6400 MT/s (1 DPC)". GPU page: "Up to 3 x 75 W single-width GPUs".
  Environmental page (read through a summary, re-read before pinning): A2
  10 to 35 °C, A3 5 to 40 °C, A4 5 to 45 °C at or below 900 m, derating
  1 °C per 300 m above that.
- Dell InfoHub, "PowerEdge 17th Generation Rack Server Portfolio": "TDPs up
  to 500W" for the R6715/R6725/R7715/R7725 family.

### What the pages do not settle (never invent these)

- **Which processors need DLC, and at which ASHRAE class.** The manual
  links a "thermal restriction matrix" and "thermal air restrictions" page
  that were not read. The twin's verdict table must come from that matrix;
  until it is read, the twin may only say "≤ 240 W: the standard heatsink
  (Dell's configurator); above: see the matrix".
- **Maximum memory.** The memory table's last row reads "6.14 GB" for
  24 × 256 GB, almost certainly 6.14 TB; the twin states the slot count and
  DIMM sizes and computes the product, and flags the typo in
  `VERIFICATION.md` rather than quoting it.
- **The 1800 W PSU.** The manual's PSU page (summary) lists it; the UK store
  does not. Use only store-listed PSUs until the manual page is re-read.
- **Fan count and the DLC loop's own operating range.** Not stated in what
  was read.

## Current state

- No `DellPowerEdgeR6725/` on either branch. Scaffold from
  `DellPowerEdgeR7725/` (same processor family, same 24-slot 1 DPC board
  description, same `twinkit` pattern: `anatomy.py`, `catalog.py`,
  `engine.py`, `tour.py`, `usecases.py`, `viz.py`, `sources.json`).
- `DellPowerEdgeR760Thermal/backend/app/validation.py` already encodes
  heatsink and fan-tier rules for an air-cooled 2U ("heatsink >165 W ...
  are errors"); the R6725 engine should reuse its rule-table shape, not its
  numbers.
- `DellPERC13` lists the R6725 as a host; add the cross-link both ways
  (spec_30-style cross-navigation, `crossrefs.json`).
- `components.json`, `ports.json` and the root CLAUDE.md table need the new
  row; `scripts/gen_root_pytest.py` picks the tests up.

## Proposed design

### The trace: `GET /api/cooling`

One order, from configurator to steady state. Phases:

1. `pick-cpu`: two processors chosen (default the 9755, 500 W, so the story
   ends in liquid; a `?cpu=` parameter takes any store-listed SKU).
2. `thermal-config`: the verdict from the matrix: `air-standard`
   (≤ 240 W, Dell's own line), `air-restricted` (if the matrix allows some
   bins on air at A2 only), or `dlc-required`.
3. `ambient-class`: A2/A3/A4 chosen; a pick the matrix forbids is shown as
   the configurator would refuse it, never silently allowed.
4. `power-on` and `load`: package power ramps to TDP.
5. `steady`: the heat split.

Signature step id: `cpu-picks-the-coolant`.

### The one computed number: heat per unit of air

For an air-cooled verdict, the air the box must move:

```
Q_air [W]    = 2 * P_cpu + P_mem + P_drives + P_other     (illustrative except P_cpu)
V_dot [m³/s] = Q_air / (rho_air * c_p * dT_air)
```

with `rho_air = 1.2 kg/m³`, `c_p = 1005 J/(kg·K)` and an illustrative
allowed inlet-to-exhaust rise. The twin shows `V_dot` per unit of frontal
area for 1U against 2U (the same `Q_air` through half the face), which is the
mechanism behind Dell's 240 W line. For a DLC verdict, the cold plates take
the processors' heat (`P_cpu` to liquid) and the counters show what is left
for the fans; the liquid fraction is the twin's reading, labelled as such.

Invariants (pinned in `tests/test_engine.py`):

- `heat_to_liquid + heat_to_air == system_watts` on every step.
- `dlc_required` is true iff the picked SKU is above the matrix's air limit
  for the picked ASHRAE class (table-driven, from `sources.json`).
- The 240 W line is a constant quoted from the store, with its URL.
- Memory capacity = 24 × DIMM size; never more than one DIMM per channel.

### Catalog

Processor bins, thermal configuration, ASHRAE class, PSU, drive chassis
(the eight layouts from the manual), riser, GPU (up to 3 × 75 W,
single-width, the L4 as the store's example), OCP NIC, iDRAC10 tier.

## Implementation steps

1. Re-open the manual's thermal restriction matrix and thermal air
   restrictions pages; transcribe the SKU × ASHRAE class table into
   `sources.json` with page URLs. Re-read the environmental and PSU pages
   directly (they were read through a summary).
2. Scaffold `DellPowerEdgeR6725/` from `DellPowerEdgeR7725/`; replace the
   memory engine with the cooling engine above.
3. Anatomy: a 1U top view (two sockets, 24 DIMMs, front drive cage, fan
   wall, rear PSUs and risers), with optional cold-plate and manifold
   regions shown when the verdict is DLC.
4. Tests for the invariants, purity (AST check), reading levels, viz.
5. Frontend from the twin template; smoke routes; course stop in `Learn/`
   next to the R7725 stop ("same processors, half the height").
6. `VERIFICATION.md` with every quoted row and the three open questions.

## Acceptance criteria

- `GET /api/cooling` returns a deterministic trace whose `thermal-config`
  verdict for every store-listed SKU matches the transcribed matrix.
- The 9015 (125 W) ends on air at A2; the 9965 (500 W) ends with DLC
  required (or with whatever the matrix says, if it differs; the test pins
  the matrix, not this spec).
- Every number on the page is either sourced in `sources.json` or labelled
  illustrative.
- Root pytest, the twin's build and `smoke --twin DellPowerEdgeR6725` pass.

## Effort estimate with reasoning

L (1 to 2 days). The scaffold and pattern exist (R7725 is a close sibling).
The time goes to reading Dell's thermal matrix accurately, the engine and its
table-driven verdicts, the 1U anatomy and the course stop.

## Risks

- The thermal matrix may be long and conditional (drive chassis, GPUs and
  ambient class all interact). Keep the twin to processor × ASHRAE class and
  say what it leaves out.
- The UK store is the one that answered; the US page may price or list
  differently. Quote the region with each figure.

## Status history

- 2026-12-05: Proposed. Confirmed on dell.com the same day.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerEdgeR6725/`, `VERIFICATION.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Dell's tables disagree in 16 cells; two sold processors have no thermal row and are refused. No course stop.
