# IMP-090 Give the scenario apps lower bounds: negative watts and zero capacity are accepted

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** L (1-2 days)
- **Scope:** `Physics*/backend/app/models.py`, `DellPowerEdgeR760Thermal/backend/app/models.py`

## Problem
Many numeric inputs have no bound, and the engines compute whatever they are given. Observed with `TestClient`:

- `DellPowerEdgeR760Thermal` with `cpuTdpW: -1000` answers 200 with `steadyDcW: -174.7` and `steadyCpuTempC: -69.83`.
- `PhysicsXR` with the same input answers 200 with -63.8 W and -37.5 °C.
- `PhysicsClient` accepts `batteryWh: -70`; `PhysicsRackPower` accepts `breakerAmps: -30` and trips all three phases.
- `PhysicsClient` `batteryWh: 0`, `PhysicsRackPower` `breakerAmps: 0` and `psuCapacityW: 0` on PhysicsXR and R760Thermal answer 500.

These bodies also arrive from `#run=` shared links, whose own comment (`packages/twin-ui/src/shareLink.ts`) says the server model is what accepts or refuses them.

## Proposed change
Add `Field` bounds for physical possibility only: power and counts at least zero, capacities and ratings above zero. Do not turn catalogue rules into bounds. Several models deliberately let an unsupported configuration run so that the validation panel can explain it (`cpu_tdp_w` "must be in PLATFORM_TDP_TIERS (a rule)"), and that behaviour stays.

## Implementation steps
1. List every unbounded numeric input across the 17 apps with a short script over the pydantic models.
2. Add `ge`/`gt` and generous `le` values, with a comment where the limit is a choice.
3. Add a shared Hypothesis property in `twinkit/proptest.py`: any body the model accepts yields no 500 and no negative `*_w`, `*_wh` or `*_amps` output.
4. Rebuild the frontends' sliders only if a bound is tighter than a slider's range.

## Acceptance criteria
- Each request listed above answers 422 naming the field.
- Every preset, guided scenario and lab solution is still accepted.
- `python3 scripts/golden.py --check` and `scripts/check_budgets.py` pass.

## Risks
`PhysicsCompute/backend/app/models.py` records that zero is the only bound the physics gives for some fields; an overly tight `le` could reject a regression case in `tests/regressions/`. Some outputs may legitimately be negative (battery flow), so the property must name its fields with care.
