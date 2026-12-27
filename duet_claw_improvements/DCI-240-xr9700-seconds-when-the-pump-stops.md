# DCI-240 Seconds to the limit when DellPowerEdgeXR9700's pump stops: on the hottest rated afternoon the twin's 2.3 K of headroom lasts about 8 to 33 seconds (depending on how much coolant the plate can draw on without flow), against about 4 to 5 minutes on a 20 °C day, so only the processor's own thermal throttle is fast enough in summer, and shedding sectors at once stretches it to about 30 seconds to 3 minutes (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

DellPowerEdgeXR9700 has one exit for heat: a pumped coolant loop to an
exchanger on the outer face. The twin shows the pump off only before
boot (preheat, where the heater warms a lumped 3,600 J/K of board,
plate and coolant), and never asks what happens if the pump stops while
the box is carrying its load. In a sealed box there is no fan to fall
back on, so the answer is a clock: how long until the silicon reaches
the limit, and who can act inside that time.

A two-node model built from the twin's own constants (`R_PLATE_K_PER_W
= 0.08`, `WARMED_MASS_J_PER_K = 3,600`, `SILICON_LIMIT_C = 95`) plus
two labelled assumptions (a processor-and-plate heat capacity of
150 J/K, so a 12 s time constant through the plate; and natural
convection to the shell negligible over minutes):

With the pump stopped, the coolant node warms at P / C, and the silicon
follows it with lag τ = C_si·R_plate: T_si(t) − T_si(0) =
(P / C)·(t − τ(1 − e^(−t/τ))). Two values of C bracket the answer: the
whole lumped 3,600 J/K (as if the still coolant mixed perfectly, the
optimistic end) and 400 J/K (only the coolant and metal in the plate
itself, the pessimistic end).

| Step | Headroom | Load | C = 3,600 J/K | C = 400 J/K |
|---|---|---|---|---|
| hotday (46 °C + sun) | 2.3 K | 390 W | 32.5 s | 8.4 s |
| evening (30 °C) | 26.3 K | 390 W | 255 s | 38.5 s |
| load (20 °C) | 30.8 K | 385 W | 300 s | 43.7 s |

If the processor drops at once from 240 W to its boot level of 110 W
(fewer sectors on air), the plate step falls by 10.4 K and the load to
260 W, and the hot afternoon's time stretches to about 188 s (3,600 J/K)
or 29 s (400 J/K).

The lesson for the twin: in summer the time is seconds, so a
management controller polling a pump tachometer cannot save the
sectors; the processor's own throttle saves the silicon, and the
controller's job is to shed sectors cleanly before the throttle does it
badly. On a mild day there are minutes, and a planned shed works.

## Motivation

- A sealed box trades dust and rain for a single heat path. The twin
  shows the trade's daily cost (DCI-236's staircase, DCI-188's sun) but
  not its failure cost, which is the question a buyer would ask.
- The answer depends on the weather by a factor of about ten, which
  makes the twin's main lesson (margin follows the weather) concrete in
  seconds.
- The model reuses constants the engine already has and adds two
  labelled ones, so it stays in the twin's "illustrative, honest"
  register.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeXR9700/backend/app/engine.py`: `heat_ledger()`,
  `loop_point()`, `silicon_c()`, `max_ambient_c()`, `preheat_seconds()`
  (energy = heat capacity × rise, pump off) and the budgets `_LOAD`
  (385 W) and `_HOT` (390 W). Pump-off handling exists only for the
  cold start.
- `PowerOnState` has `pumpPercent` and `headroomC`; no time-to-limit.
- No failure scenario exists in this twin.

## Proposed design

1. **`ridethrough.py`** (pure): `seconds_to_limit(headroom, watts,
   c_bulk, c_si=150, r_plate=R_PLATE_K_PER_W, shed_watts=0)` solving the
   two-node response numerically (bisection on the closed form), and
   `bracket(step)` returning the pair for C = 3,600 and 400 J/K.
   Constants in one block, each marked "twin's" or "assumption".
2. **New field** `pumpStopSeconds: [low, high]` on every pump-on step,
   so the counters can show "if the pump stopped now: 8 to 33 s".
3. **Scenario `pump-stop`**: from `hotday`, the pump stops; steps at 0,
   10, 30 and 60 s show silicon climbing, the throttle engaging when
   the limit is reached (silicon held at 95 °C by cutting processor
   watts, sectors falling), and a second branch where sectors are shed
   at 5 s. The default trace is unchanged.
4. **Copy**: say which constants are assumptions, and that Dell
   publishes nothing about the pump's redundancy or failure behaviour.

## Implementation steps

1. Write `ridethrough.py` and its tests, pinning the six table values
   (to 0.5 s) and the two shed values, plus properties: time grows
   with headroom and with C, and falls with watts.
2. Add `pumpStopSeconds` to `PowerOnState` with a golden re-pin, and
   the counter in `PowerOnCounters.tsx`.
3. Add the `pump-stop` scenario with the throttle rule (processor
   watts cut to hold the limit), and a test that silicon never exceeds
   95 °C in it and that `sectorsOnAir` only falls.
4. Add a tour beat on `hotday`: "if the pump stopped now".

## Acceptance criteria

- The table values are reproduced by `ridethrough.py` and shown on
  their steps.
- In the scenario, silicon never exceeds the limit and the copy names
  the throttle, not the controller, as what holds it in summer.
- The default trace is byte-identical apart from the new field.
- Both assumed constants are labelled wherever a time is shown.

## Effort estimate with reasoning

M (about 4 to 5 hours): one small pure module with a closed form and
tests, one field, and one short scenario built from functions the
engine already has.

## Risks

- The 150 J/K and 400 J/K values are assumptions and move the low end
  the most; the bracket must stay a bracket, never a single number.
- Natural convection through a still loop and the shell is ignored;
  over minutes it would lengthen the mild-day times. Say so.
- If DCI-188 changes the hot-day headroom, the hot-day time changes
  with it; read headroom from the state.
- Dell may build in a second pump. The twin should not assume either
  way; the scenario is "if the loop stops", whatever the cause.

## Status history

- 2026-12-12: Proposed (04:00 ET slot). Constants and budgets read
  from `engine.py` on `add-ai-factory-twins` `5f368ec`; the times are
  this item's own estimates from a two-node model with two assumed
  heat capacities.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
