# IMP-165 PhysicsRackPower: fill each phase strip to its share of the breaker, with the 80% and trip lines on the map

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `PhysicsRackPower/frontend/src/components/RackView.tsx`, its tests

## Problem
The rack elevation draws three tall phase strips, 10 by 48 map units each, in the middle of the picture. `RackView.tsx` paints a strip solid in its phase colour whenever it carries any watts. A phase at 5% of its breaker and a phase at 98% look the same except for a small watt figure at the foot (`e2e/artifacts/PhysicsRackPower/simulator.png`). The lesson of the app, how close each breaker is to its limit, appears only in the side panel, where `PhaseMeters.tsx` has small bars with an 80% notch. Clicking a slot moves its load to another phase, so the reader acts on the map and has to look away from it to see the result.

## Proposed change
Make each strip a vertical gauge. The outline is the breaker's rating and the fill rises from the bottom to `phaseAPct`, `phaseBPct` or `phaseCPct`. Two ticks cross all three strips at the same height: 80%, labelled "80% continuous", and 100%, labelled "rating". The scale runs to 125% so an overloaded phase is seen above its line; anything higher is clipped with an arrow and the number. A tripped strip is empty, hatched and says TRIP, as it does now in words.

With two PDUs, each half strip fills to that PDU's own `phasePct` and a thin outline shows `failoverPct`, the level it would reach alone.

## Implementation steps
1. Add a pure `stripFill(pct, box)` helper returning height, clip flag and tick positions.
2. Draw the fill and ticks inside the region group, under the name and watt labels.
3. Use the label halo already in this file, because text now crosses a fill edge.
4. Repeat for the split strips from `state.feeds`.
5. Add unit tests for 0, 80, 100 and 140%.

## Acceptance criteria
- Fill height is proportional to the trace percentage, to 0.1 map units.
- The 80% and 100% ticks line up across the three strips.
- In `scenario-second-feed` the failover outline passes the rating line when `failoverPct` is above 100.
- A trip is recognisable without colour.
- `scripts/smoke.sh PhysicsRackPower` and its `--keyboard` run pass; no golden changes.

## Risks
The side bars then say the same thing twice; keep them, since they hold the amps. DCI-026 and DCI-113 use the same panel but not this map. Check label contrast where the fill edge crosses a name.
