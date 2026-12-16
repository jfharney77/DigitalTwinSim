# TI-094 DellPowerEdgeHS5610: cold-aisle service wins on a DIMM swap and pays for it on a power supply swap

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The only repair in the twin is one where both builds power the server down, so the cold-aisle build can only look better.
A power supply is hot-swappable and sits at the back. With front-side service the operator must choose between walking into the hot aisle
anyway or taking the server down to avoid it. A rear-I/O server swaps it live.

## Current state
`DellPowerEdgeHS5610/backend/app/engine.py` `_story()` has eleven beats: install, DIMM alert, service, restore. It ends rear 3 hot-aisle
entries, cold 1. `README.md` says PSU redundancy modes are not modelled, and records Dell's sentence that the rails do not allow
in-rack service or hot-swapping of internal components.

## Proposed design
Engine: `simulate(scenario=None)`; None is byte-identical. Scenario `psu-fails`, both builds, plus a third column for the cold-aisle
build's two options:
- rear-I/O: one hot-aisle entry, server stays powered on the other supply, downtime 0.
- cold-aisle, walk round: one hot-aisle entry, downtime 0, the advantage is gone for this repair.
- cold-aisle, stay in front: zero entries, shut down, slide out to reach the supply, downtime = power-off to power-on.
Counters are summed from the acts as today: `hotAisleEntries` and `downtimeMinutes`. The energy-balance line is unchanged.
A final planner row takes two inputs the reader sets, DIMM faults and PSU faults per 100 servers per year, and shows entries and downtime
for the three policies. No default failure rate is presented as data: the fields start at 1 and 1 and say they are the reader's.

## Implementation steps
1. Confirm from the manual whether the PSU can be pulled with the power pass-through bracket fitted, and from which side.
2. Add the scenario beats and a `downtimeMinutes` total to `BuildState` in the scenario response only.
3. Routes (`?scenario=psu-fails`, `/api/scenarios`, 404), picker, smoke entry, digest.
4. Prose at five levels.

## Acceptance criteria
- Default digest unchanged.
- Rear-I/O: the server is powered on every step of the PSU scenario.
- Stay-in-front: zero hot-aisle entries and `downtimeMinutes > 0`; walk-round: one entry and 0 downtime.
- With PSU faults set to 0 the planner reproduces today's DIMM-only comparison (cold aisle never worse).
- No state is powered while slid out (the existing invariant).

## Sources to confirm
- Dell HS5610 Installation and Service Manual, "Removing a power supply unit", and the cold-aisle article (already cited) on PSU service.
  Not read for this spec; if the bracket lets the PSU be pulled from the front, the finding flips and the scenario must say that.
- All minutes are estimates, as today.

## Risks
- The claim hangs on one mechanical fact (step 1). Do not build before it is read.
- One PSU carrying the load assumes a redundant pair sized for it; state the assumption.
