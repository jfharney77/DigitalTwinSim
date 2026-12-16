# TI-043 DellIR7000: when a branch leaks, cut the bay's power before closing its valve
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin proves the loop tight before heat arrives and then never shows a leak. Add one at full
load, with the two possible orders of response.

## Current state
- `DellIR7000/backend/app/engine.py`: eight phases from `off` to `steady`, ending at 264 kW
  (240 liquid, 24 air) and 395 L/min.
- `anatomy.py` draws rope leak sensors and `catalog.py` lists drip trays. There is no
  `scenarios.py` and no failure route.

## Proposed design
`GET /api/thermal?scenario=branch-leak&order=power-first|valve-first`.
Steps: steady; rope sensor under bay 3 wets; respond; bay isolated; three bays carry on.
- `power-first`: bay load goes to zero, pumps keep flow while the plates cool, then valves close.
- `valve-first`: flow stops with about 60 kW on the plates (240 / 4). With an estimated 26 kJ/K of
  copper and trapped coolant the plates rise about 2.3 K/s, so a 25 K margin lasts about 11 s and
  the trays trip themselves.
State: add `bayPlateC`, `isolatedBays`, `coolantLostL`. The heat balance stays exact on every
step, with heat into the plate's own mass shown as `storedWatts` during the valve-first transient:
`liquid + air + stored == load`.
After isolation the load is about 198 kW and flow falls in proportion at the same 10 K rise.

UI: the leaking branch lit red on the cooling map, a plate temperature bar, order toggle.
`#scenario=branch-leak`. Default trace byte-identical.

## Implementation steps
1. Add `scenarios.py` (pure) with both orders and the plate node.
2. Add `GET /api/scenarios` and the 404 rule the other failure twins follow.
3. Five-level prose; frontend toggle and `smoke.json` routes.
4. Add the Learn "When it goes wrong" stop only after the numbers are pinned.

## Acceptance criteria
- `liquidWatts + airWatts + storedWatts == itLoadWatts` on every step, integers.
- In `power-first` no plate temperature ever exceeds its steady value.
- In `valve-first` the trip time equals margin x capacity / power.
- The other three bays' load and flow per bay are unchanged.
- Flow before heat still holds: no bay has load without flow except in the valve-first transient.

## Sources to confirm
- Whether the PowerCool loop or iDRAC sequences power-off on a leak signal: read Dell's IR7000 and
  leak-detection material and state the finding; do not assume automation.
- Plate mass, trapped coolant, margin and lost volume are estimates.

## Risks
- DCI-123 (slow leak by tank pressure) and DCI-108 (ride-through) are on PhysicsCDU; this one is
  about response order in the narrative rack and must not copy their models.
- Flashing and two-phase behaviour in a stagnant plate are not modelled; say so.
