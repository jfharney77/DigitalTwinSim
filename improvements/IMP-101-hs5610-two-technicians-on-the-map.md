# IMP-101 DellPowerEdgeHS5610: put both technicians on the map, so the reader sees one walk to the hot aisle while the other stays in front

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeHS5610/frontend`

## Problem
The twin compares where two technicians stand, and the map cannot say which is which. In `e2e/artifacts/DellPowerEdgeHS5610/step-8.png` the rear-I/O technician is in the hot aisle and the cold-aisle one is in front, so both aisle bars light the same yellow, along with both supplies and both rail brackets. `ServerView.tsx` receives only `active`, a set of region ids. The trace already holds the answer in `rear.techLocation` and `cold.techLocation` (`hot`, `cold` or `away`), with `hotAisleEntries` for each, but those reach only the telemetry column. The two rail brackets, the part that makes the difference, also print no name: the label "Rail bracket 1" does not fit a 5 by 9 block in either direction under the component's own size rule.

## Proposed change
Two markers stand in the aisle bars: a square for the rear-I/O build and a circle for the cold-aisle build, each with a short name beside it. A marker sits in the aisle its `techLocation` names. When the value is `away`, it is drawn hollow outside the rack outline.

Beside each marker is a row of small ticks, one for each `hotAisleEntries` so far. At the last service step the square has three ticks and the circle has one. The aisle itself prints the air the person stands in, from `techAirC`, with "or more" for the hot aisle as the telemetry does.

Name the brackets "Rail" on the map and keep the full name in the tooltip and the accessible label.

## Implementation steps
1. Add an optional `technicians` prop to `ServerView.tsx`, built in `App.tsx` from `state.rear` and `state.cold`.
2. Write a pure helper that maps location and entries to marker position and tick count, and unit-test it on all 11 steps.
3. Shift the aisle labels so the markers never cover them.
4. In the `psu-fails` scenario draw its three sides (`rear`, `walk`, `stay`) with a third shape.
5. Add the two positions to the map's text description.

## Acceptance criteria
- On every step each marker is in the aisle its `techLocation` names.
- Tick counts equal `rearEntries` and `coldEntries`.
- The two markers differ in shape, and both are named in text.
- Both rail brackets show a label at 1440 px.
- `scripts/smoke.sh DellPowerEdgeHS5610` passes and anatomy geometry is unchanged.

## Risks
A shorter bracket label set in `anatomy.py` would change the golden digest; a display-only alias in the renderer avoids that. A slide of the marker between aisles must be dropped under reduced motion. I read `psu-fails` in the models, not on screen.
