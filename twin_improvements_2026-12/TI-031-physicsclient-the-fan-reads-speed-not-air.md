# TI-031 PhysicsClient: a dust-clogged laptop spins its fans at the right speed and moves less air, so it gets louder first and slower afterwards
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
A fan tachometer reports rotation, not airflow. A mat of dust on the fins lowers the air moved at any speed. While there is speed in hand the controller hides it by spinning faster: getting the same air through 80 percent flow needs 1.25 times the speed, which by the fan law the twin already uses is 50 x log10(1.25) = 4.8 dB louder. At full speed there is nothing left and the sustained budget falls. The repair is cleaning, not a new part.

## Current state
- `PhysicsClient/backend/app/engine.py`: `thermal_budget_w()` is 140 + 0.55 x TGP, scaled by performance mode and on-lap (217 W for the default build). The die model divides by `0.35 + 0.65 x rpm`.
- `fan_noise_dba()` uses `52 + 50 log10(speed)`.
- Obstruction exists only as `on_lap` (blocked intake, factor 0.7). Nothing ages. No dust field or event.

## Proposed design
- `Environment.dust_pct` (0 to 60, default 0, `exclude_if` when 0) and a `clean-filter` event.
- Airflow factor a = 1 - dust/100. It multiplies the cooling term in the die model and scales the budget by a^n, with n a named estimate (0.8 for turbulent forced convection).
- Summary gains "extra dB for the same watts" and "sustained watts lost", computed by comparing with a dust-0 run of the same scenario.
- Preset `dusty-after-two-years`: AAA load, 30 percent, cleaned at mid-run.
- UI: a dust slider, hatched fins on `DeviceView`, and a strip chart where rpm and relative airflow separate.

## Implementation steps
1. Cite the convection exponent from a heat-transfer text.
2. Add field, event, constant, preset and Explain entry; tests; leveled prose.
3. Confirm Dell's support guidance on cleaning vents and cite it.

## Acceptance criteria
- `dust_pct = 0` gives byte-identical traces and golden digests.
- Below full speed, die temperature matches the clean run within the controller's band while rpm is higher.
- At full load sustained watts fall monotonically with dust.
- The noise rise for equal airflow at 20 percent loss is 4.85 dB within 0.1.
- The clean event restores the clean run's steady state.

## Sources to confirm
- The exponent and any rate of dust build-up are estimates; the twin should not claim months to reach a percentage.
- The fan law constant is the twin's existing cited or estimated `K`.

## Risks
- A real clog also changes the pressure curve, not only flow; keep to one factor and say so.
- Interaction with the PI fan loop (DCI-098) needs the property tests run with dust drawn too.
