# TI-106 DellPowerEdgeR760xd2: with rear disks fitted at 35 C, one dead fan leaves a disk over its limit even at full speed

- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin names the part that sets the fans with all six working. The operator's question is what a fan failure does. The answer depends on
the order form: the same failure is absorbed without the rear module and not with it.

## Current state
`DellPowerEdgeR760xd2/backend/app/engine.py`: `FANS = 6` feeds `m_cp_for` and `settle(build)`; there is no failed-fan input.
Recomputed with the module's own functions and FANS set to 5 (estimate, all constants as shipped): default build at 35 C is
`over-limit` at 100 % with the rear disk at 60.3 C against 60 C; the same build at 25 C settles at 72 % (was 62 %); without the rear
module at 35 C it settles at 50 % (was 46 %). With four fans the rear disk reaches 65.4 C.

## Proposed design
Engine: `fans_alive` (default 6, range 4 to 6) passed through `zones`, `settle` and `simulate`; no module global. Default calls are
byte-identical. The flow scales with alive fans, with a stated simplification that a dead fan neither blocks nor back-flows.
Scenario on the existing trace: after `fans-settle`, `fan-fails` and `fans-resettle`, only when `fan=fail` is requested.
API: `?fail=1` on `/api/airflow`, 404 for other values; a `marginK` per protected part on the summary.
UI: a "fail one fan" toggle; the air-path drawing greys one fan and marks the part over limit with text and hatching.
Planner line: "rear module fitted: keeps running with a fan out up to N C room", found by bisection over room temperature.

## Implementation steps
1. Thread `fans_alive` through; keep calibration tests at 6.
2. Two steps, route parameter, toggle, digest for the new variant.
3. Prose at five levels, explicitly labelled as the twin's airflow and not a Dell limit.
4. Check the manual for what Dell says about running with a failed fan and quote it beside the result.

## Acceptance criteria
- With `fail` absent, every digest is unchanged.
- Default build, one fan failed: `over-limit`, binding part `rear-disk`.
- `rear=false`, same failure: settled below 100 % with every part under limit.
- Disk temperatures never fall when fans are removed at full duty.
- The planner's N satisfies the limit and N + 1 does not.

## Sources to confirm
- R760xd2 ISM on fan redundancy and how long a system may run with a failed fan. Not read for this spec.
- The 0.3 K excess is inside the model's error: word it as "no margin left", and show the four-fan case as the clear one.

## Risks
- A lumped flow model has no per-zone effect; a real dead fan starves the disks behind it more. State that the result is optimistic.
- Readers may take it as a Dell support statement. Keep it under the estimate label.
