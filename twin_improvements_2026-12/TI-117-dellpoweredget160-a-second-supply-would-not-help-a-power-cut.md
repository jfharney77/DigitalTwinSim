# TI-117 DellPowerEdgeT160: the single point the counter leaves out is the wall, and no spare part on the shelf shortens a power cut
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin's year has a failed supply, a failed drive and a hot closet. It has no
power cut, the fault a branch office is most likely to notice. The mirror, the
spare supply and the second T160 on the same socket do nothing for it. A UPS does,
for as long as its battery lasts, and it turns a hard stop into a clean shutdown.

## Current state
- `DellPowerEdgeT160/backend/app/engine.py`: `exposed_points()` lists parts of the
  server; `_SCRIPT` is a fixed 14-step year. No mains event. A search of
  `engine.py`, `catalog.py` and `usecases.py` finds no UPS.
- `wall_watts_for()` already gives the draw a UPS would have to carry.

## Proposed design
- Scenario `power-cut`: `working -> cut -> (on-battery -> clean-shutdown | dead) ->
  power-returns -> recovered`, parameters cut length in minutes and UPS usable
  Wh (0 = none).
- Pure `ride_through_minutes(usable_wh, wall_watts)`; outcome is `rode-through`,
  `shut-down-cleanly` or `stopped-hard`.
- After a hard stop with the S160 mirror, show a consistency check as a state
  only if a Dell document describes it; otherwise "state unknown".
- Table across the six builds plus "with UPS": downtime hours for a 2 minute and a
  4 hour cut. The spare-supply and second-server rows equal the plain build.
- Hero counter unchanged; add the line "outside the chassis: the socket".
- `GET /api/office?scenario=`, `/api/scenarios`.

## Implementation steps
1. Read Dell's S160 and iDRAC material on behaviour after unexpected power loss
   and on the AC power recovery BIOS setting (whether it restarts unaided).
2. Scenario, table, route, digests, UI picker, tests.

## Acceptance criteria
- Default digest unchanged.
- With 0 Wh, every build is down for at least the cut length.
- With a battery covering the cut, downtime is 0; otherwise it starts when the
  battery empties, less the shutdown.
- Spare-supply and second-server rows have the same downtime as the traced build.

## Sources to confirm
Battery energy, UPS efficiency, shutdown and boot times are estimates and marked
in `CONSTANTS`. No UPS model or price is named. Wall watts come from the twin's
illustrative DC loads.

## Risks
A UPS battery is itself a part that fails with age; say so and do not model a
runtime curve from nothing.
