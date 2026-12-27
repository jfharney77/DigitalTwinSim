# TI-037 DellPowerEdgeXR9700: a heater in a sealed box at -40 °C only works if the warm parts are insulated from the shell
- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The cold start is computed as if the box lost no heat while it warms. The shell is in -40 °C air.
Add the leak from the warmed mass to the shell. It decides whether the preheat takes 18 minutes,
45 minutes, or never ends.

## Current state
- `DellPowerEdgeXR9700/backend/app/engine.py`, `preheat_seconds()`: time = `WARMED_MASS_J_PER_K`
  (3600 J/K) x rise / warming watts. `_PREHEAT` is 8 + 6 + 120 = 134 W, so 40 K takes 1,075 s.
- With the pump off `heat_ledger()` sends every watt to `warming`; nothing leaves to ambient.
- The same file's shell balance (`weather.py`) does model exchange with the air, for the hot step only.

## Proposed design
Engine: one first-order node, `C dT/dt = P - G (T - T_air)`, with `G` the leak from the warmed
mass to the shell in W/K. Closed form: `t = -(C/G) ln(1 - G*rise/P)`; no time exists when
`G >= P/rise`. With C = 3600 J/K, P = 134 W, rise = 40 K:

| G (W/K) | preheat |
|---|---|
| 0 (today) | 1,075 s |
| 1 | 1,276 s |
| 2 | 1,636 s |
| 3 | 2,711 s |
| 3.35 or more | never |

State: add `leakWatts` (0 off the preheat step) so the ledger reads
`heater + standby = stored + leaked`. API: `GET /api/coldstart?leak=&ambient=&heater=` returning the
curve and the verdict. UI: a small panel under the trace with a leak slider and the temperature
climbing to 0 °C or flattening below it.

The default trace keeps G = 0 and stays byte-identical. The preheat step's prose gains one sentence
saying the figure is the lossless floor and pointing at the panel.

## Implementation steps
1. Add `coldstart.py` (pure) with the closed form and the curve.
2. Add the endpoint and a Pydantic response; level the prose with `L(...)` at 1, 3, 5.
3. Add `ColdStartPanel.tsx` and a `#scenario=coldstart` route, following the weather panel.
4. Correct the `WARMED_MASS_J_PER_K` comment: 3600 J/K is about 4 kg of aluminium, not the whole box.
5. Update the README invariant about preheat duration.

## Acceptance criteria
- At G = 0 the panel returns 1,075 s, equal to the trace's preheat step.
- Preheat time rises monotonically with G and is null at and above P/rise.
- Stored plus leaked energy equals heater plus standby energy within 1 J.
- A colder start or a weaker heater lowers the limiting G.
- `scripts/golden.py --check` passes for the default trace.

## Sources to confirm
- Dell publishes no heater power, warmed mass or internal thermal resistance. All are estimates.
- The trade report cited in the README gives about 18 kg and an "intelligent heater module".
  Reopen it before quoting either on the new panel.

## Risks
- A reader may take "never" as a claim about the product. The panel must say Dell rates the box to
  -40 °C, so the real design has a small enough leak; the model shows why that matters.
- A single node ignores the board warming faster than the plate and coolant.
