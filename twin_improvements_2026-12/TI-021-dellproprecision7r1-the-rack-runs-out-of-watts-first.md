# TI-021 DellProPrecision7R1: a rack of 1U workstations runs out of power and cooling long before it runs out of units
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The R1 is 1U, so a 42U rack looks like 42 seats. The twin's own long job draws 504 W, so 42 of them draw 21.2 kW. On an 8 kW rack budget (estimate) 15 fit at full load; on 17.3 kW, 34. The move "workstation leaves the desk" hands the IT team a density problem the desk never had.

## Current state
- `DellProPrecision7R1/backend/app/engine.py` computes `rack_watts` per step from per-region loads (render: 125 CPU + 300 GPU + 16 + 14 + 40 + 6, about 504 W with vPro); idle after sign-out is 85 W.
- `seats.py` answers how many sessions a network link carries (DCI-225). `turbo.py` covers the processor's power limit (DCI-173). Nothing asks how many machines a rack or a circuit carries.
- Fans are a percentage; no heat-removal figure is shown.

## Proposed design
- New pure module `backend/app/rackfit.py`, reading watts from `simulate()` rather than retyping them.
- `fit(rack_u, budget_kw, share_rendering, redundancy)` returns machines that fit by space, by power and the smaller of the two, the binding limit, heat in kW, and BTU/h.
- `share_rendering` mixes the render step's watts with the interact step's, because an office does not run every long job at once; default 1.0 (breaker-safe view).
- Redundancy: with two feeds (A/B), each feed must carry the whole load alone, so the usable budget is one feed's rating times a stated continuous derating (estimate 0.8).
- API: `GET /api/rackfit`. UI: a rack column drawn with filled and empty units and one caption naming the binding limit, plus the three controls.
- Second line: machines left signed out overnight draw 85 W each; 15 of them are 1.3 kW with nobody working.

## Implementation steps
1. Write `rackfit.py` with tests; endpoint and model; leveled prose.
2. Add the rack drawing and `#rack` page; add to `smoke.json`.
3. Label the rack budgets as typical-office and data-hall examples (estimates).

## Acceptance criteria
- At 8 kW, full load, one feed: 15 machines, binding limit "power", 27 units empty.
- At 25 kW: 42 machines, binding limit "space".
- Raising watts per machine never raises the count.
- Heat equals electrical watts in; BTU/h is kW x 3412.14.
- `GET /api/session` is byte-identical.

## Sources to confirm
- Dell publishes the 800 W supply and the 300 W card; the other component watts are the twin's illustrative figures, so the 504 W is illustrative too and the panel must say it.
- Rack budgets and the 0.8 derating are estimates; a circuit-loading rule should be cited from an electrical code if named.
- A measured wall figure would be higher than DC component sums (supply losses); add an 0.92 efficiency estimate or say it is omitted.

## Risks
- The count is only as good as the illustrative watts. Let the reader override watts per machine.
- Overlap with PhysicsRackPower: link to it for phase balance and breakers, do not rebuild them.
