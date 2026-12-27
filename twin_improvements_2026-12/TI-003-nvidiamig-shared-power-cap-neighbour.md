# TI-003 NvidiaMIG: MIG walls off memory and SMs but not watts, so a hot neighbour can slow all four tenants

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The map draws one power budget crossing every instance and its region text says a neighbour can cost another instance clock speed. The engine cannot show it: delivery depends only on the tenant's own demand and size, and `neighboursDisturbed` is always 0 under MIG. Add a scenario where the counter leaves 0 and name the channel that did it.

## Current state
- `NvidiaMIG/backend/app/engine.py`: `allocate_mig` is `min(demand, size)` per instance. `gpu_watts_for` is `90 + 610 * delivered / 700`, so it reaches exactly 700 W only when every slice is busy and never exceeds it.
- `NvidiaMIG/backend/app/anatomy.py` (power region) states there is one budget and no per-instance limit.
- `scenarios.py` has `slice-and-fault` and `uncontained-memory-error`. Neither touches power.
- DCI-049, DCI-131 and DCI-134 cover placement, drawing and repartitioning.

## Proposed design
- Scenario `shared-power-cap`. Each tenant gets a `watts_per_unit` intensity relative to today's 610/700 (an estimate); default 1.0.
- Pure `clock_factor(delivered, intensity) = min(1, (700 - 90) / dynamic_watts)`. Deliveries are multiplied by it. Power scaling linearly with clock is conservative; say so.
- Story: all four busy at their sizes (700 units, 700 W), then tenant 2 switches to a heavier kernel at intensity 1.5. Dynamic demand is 697.1 W against 610, the factor is 0.875, and delivery becomes 175, 175, 175 and 87.5. Three neighbours each lose 12.5% without asking for anything new.
- Then the two remedies a tenant cannot apply alone: the operator moves the hot job to its own GPU, or accepts a lower guaranteed rate. No per-instance power limit exists to set.
- State fields: `clockFactor`, `dynamicWattsDemanded`, `disturbedBy: "power" | "reset" | null`.
- UI: the power strip fills to its cap and each lane shows its lost share hatched.
- Default trace unchanged.

## Implementation steps
1. Re-read the MIG User Guide on power and clocks before writing copy.
2. `clock_factor` and intensities in `engine.py`; thread them through `run_script` with defaults of 1.
3. Script the steps in `scenarios.py` with prose at five levels.
4. Lane hatching in the frontend; `#scenario=shared-power-cap`.

## Acceptance criteria
- Both existing traces are byte-identical.
- In the capped step `gpuWatts == 700` and `neighboursDisturbed == 3`.
- With every intensity 1.0 the factor is 1 at any load.
- Every tenant's delivery is scaled by the same factor.
- Removing the hot tenant restores the other three exactly.
- A test asserts `disturbedBy == "power"` only when the factor is below 1.

## Sources to confirm
- NVIDIA MIG User Guide: that clocks and power are GPU-wide.
- The 700 W H100 SXM limit is already cited by the twin. The intensities, the linear power-to-clock relation and the idle 90 W are estimates.

## Risks
- Real workloads may rarely hit the cap hard enough to matter. The copy must say the size of the effect depends on estimates and the existence of the shared budget does not.
- The hero counter's meaning changes in this scenario only; the tour stays on the default trace.
