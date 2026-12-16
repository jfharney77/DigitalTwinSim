# TI-055 PhysicsData: A health score must say whether it is the worst component or the average, and today the console's "worst" is a weighted average and its "mean" is made up
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The console prints "health (worst · mean)". Neither number is what its label says. Fix both, and let the difference between them carry the lesson that a composed score hides a sick component.

## Current state
- `PhysicsData/backend/app/engine.py` computes three risks (`cap_risk`, `perf_risk`, `conf_risk`), then
  `worst = 100 - (cap_risk*wC + perf_risk*wP + conf_risk*wK) / wsum`. That is 100 minus the weighted mean risk.
- `mean_score = (worst + 100.0) / 2.0`: halfway between that number and 100. It is not a mean of any components.
- `frontend/src/components/Instruments.tsx` shows them as `health (worst · mean)`; `models.py` names them `health_score_worst` and `health_score_mean`.
- With weights 40/40/20 and an undetected gray link (perf risk 40), the console shows 84 · 92. The performance component alone is 60.
- `physics_specs/06-data-and-observability.md` asks for a composed score the reader can re-weight to see that "scores are opinions". Today, raising a sick component's weight moves "worst", which a true worst-of would never do.
- Also: `status_green = True` is a constant, so `deviceStatusAllGreen` stays true after the array reaches 100% (`capacity_outage`).

## Proposed design
- Component scores: `capacity = 100 - cap_risk`, `performance = 100 - perf_risk`, `config = 100 - conf_risk`.
- `health_score_worst = min(components)`; no weights.
- `health_score_mean = 100 - weighted mean risk` (today's "worst" value).
- Add `health_components: dict[str, float]` to `SimState` and print the three under the tile, naming the one that set the worst.
- `region_load["fleet"]` and `region_load["console"]` keep their current formulas unless the owner prefers them driven by the new values; keeping them avoids a second change to the map.
- `device_status_all_green` becomes false once `array_fill >= 100`. The injected gray and fan faults stay green, which is the point of the flag.
- Traces change on purpose (two numbers, one new field). Accept the golden digest with the reason "health worst/mean were mislabelled".

## Implementation steps
1. Compute the three component scores in `engine.py`; redefine the two fields.
2. Extend `models.py` and `frontend/src/types.ts`; add the component line to `Instruments.tsx`.
3. Fix the green flag at 100% fill.
4. Add or correct the explain entry so it gives both formulas.
5. Add a guided-scenario note on the gray-link run: mean 92, worst 60.
6. `python3 scripts/golden.py --accept PhysicsData`; refresh the frontend fixtures that `test_frontend_fixture.py` pins.

## Acceptance criteria
- For every tick, `worst == min(components)` and `worst <= mean`.
- Changing any weight leaves every `health_score_worst` unchanged.
- Gray injected and undetected at default weights: worst 60, mean 84.
- A run that reaches 100% fill reports `deviceStatusAllGreen == false` from that tick.
- A gray-only run keeps the flag true throughout.
- All three labs grade as before.

## Sources to confirm
- No external source is needed: the fix makes labels match arithmetic.
- The risk magnitudes (40, 20, 30) and the 70% capacity knee are the twin's estimates and stay labelled so.
- Whether Dell AIOps composes its health score as worst-component or weighted deduction is not checked here; confirm before any sentence says how the product does it.

## Risks
- Saved `#run=` links and CSV exports carry the old column meanings. State the change in the README.
- A lab or Learn pin may quote a health number; search before accepting.
