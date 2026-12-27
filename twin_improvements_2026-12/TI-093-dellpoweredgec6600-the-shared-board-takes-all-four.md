# TI-093 DellPowerEdgeC6600: a sled fault takes one server, a fault in what they share takes four

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin proves neighbours never notice each other. The buyer's other question is what happens when the thing they share breaks.
A failure scenario with two repairs answers it: a fan is swapped with all four sleds running; the power distribution board is swapped
with all four sleds off.

## Current state
`DellPowerEdgeC6600/backend/app/engine.py` scripts one story: sled 3 faults, is pulled, is replaced. `count_disturbed` and
`neighboursDisturbed` stay 0. The anatomy already has `psu-1`, `psu-2`, `power-dist` and `cm-board`, and no step ever fails one.
The twin has no `?scenario=`. DCI-196 draws the fan bar and supply load on the existing trace only.

## Proposed design
Engine: `simulate(scenario=None)`; None returns today's trace byte-identical. Scenario `shared-part-fails`:
1. four sleds running; 2. one supply fails, the other carries 1,034 W of 2,400 W, nothing changes; 3. supply replaced;
4. the power distribution board faults and all four sleds lose power; 5. chassis pulled or powered down for service;
6. board replaced; 7. four staggered boots again.
New hero counter `serversDownForOneRepair`, computed from `sled_phases`: 0 for the supply, 4 for the board. The existing
`sharedBeyondPlant` stays 0, which is the point: the plant is exactly the list of parts that can take all four.
API: `GET /api/poweron?scenario=shared-part-fails`, `GET /api/scenarios`, 404 for unknown ids, `#scenario=` in the UI.
Comparison line on the last step: the same board fault on four separate 1U servers takes one of them.

## Implementation steps
1. Confirm in Dell's service manual which parts are hot-swappable and which need the whole chassis off; build the script from that list only.
2. Add the scenario rows and the counter; keep `_script()` untouched.
3. Routes, scenario picker, smoke manifest entry, golden digest.
4. Prose at five levels; add the module stop in `Learn/course.js` if wanted.

## Acceptance criteria
- Default trace digest unchanged.
- On the supply-failure step `sledsInOs == 4` and every `sledWatts` equals the running step.
- On the board-fault step `sledsInOs == 0` and `serversDownForOneRepair == 4`.
- Every lit region exists; the scenario passes `assert_trace_invariants`.
- A test ties each "hot-swap" or "power off first" claim to a line in `sources.json`.

## Sources to confirm
- Dell PowerEdge C6600 Installation and Service Manual: the procedures for power distribution board, midplane, chassis management board,
  fan and PSU. Not read for this spec. If the board can be serviced live, the scenario must say so and drop the claim.
- Repair durations would be estimates and should be left as ordering only.

## Risks
- A board fault is rare; say no failure rate is published and give none.
- A chassis management board fault may not stop the sleds at all. Treat it as a separate step only if the manual says what it does.
