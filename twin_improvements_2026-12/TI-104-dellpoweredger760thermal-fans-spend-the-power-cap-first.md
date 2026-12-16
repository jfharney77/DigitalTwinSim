# TI-104 DellPowerEdgeR760Thermal: under a power cap the fans are paid first, so a warm aisle takes speed from the processors

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Operators cap a server's watts to fit a rack budget. The cap is met by slowing processors and GPUs, while fans take whatever the
temperature asks. So the same cap gives less compute in a warm aisle, although nothing about the workload changed.

## Current state
`DellPowerEdgeR760Thermal/backend/app/engine.py` clamps CPU and GPU only for die temperature (`cpu_clamp`, `gpu_clamp`, around the
throttle block) and overcurrent. There is no power cap in `ServerConfig` or `EventAction`.
Run today, max-CPU preset under the HPC workload at 900 s: inlet 22 C gives CPU 700 W, fans 63.1 W, wall 1,195 W; inlet 35 C gives
CPU 700 W, fans 150 W (100 %), wall 1,286 W. The fans' extra 87 W would have to come out of a 1,195 W cap: about an eighth of CPU power
(estimate).

## Proposed design
Engine: optional `power_cap_w` on the scenario and a `set-power-cap` event. A second clamp, `cap_clamp`, steps down while wall watts
exceed the cap and up with hysteresis, multiplying into CPU and GPU power only; fans, drives and memory are never clamped. If the floor
clamp still exceeds the cap, log "cap cannot be met" and report the excess. Unset: byte-identical.
State: `capClampPct`, `capHeadroomW` in a `CappedSimState` subclass, following the hot-spare pattern.
UI: a cap slider, a line on the wall-power strip chart, a stacked bar "what the cap is spent on". Guided scenario `capped-in-july`: cap at
1,200 W, raise inlet to 35 C at t=300.

## Implementation steps
1. Add the clamp and the subclass; order it after thermal clamps.
2. Property test: power and heat balances hold under any cap.
3. Controls, chart line, scenario, Explain card with live values.
4. Confirm iDRAC's cap behaviour and record it in MODEL.md.

## Acceptance criteria
- With a cap above the run's peak, every field equals the uncapped run.
- At steady state, wall watts are at or under the cap, or the "cannot be met" log exists.
- At a fixed cap, CPU watts at 35 C inlet are lower than at 22 C.
- Fan speed is never lowered by the cap.
- All existing digests unchanged.

## Sources to confirm
- Dell iDRAC9 documentation on power capping: what it throttles, its response time, and its minimum cap. Not read for this spec.
- The clamp step size is an estimate.

## Risks
- A cap interacting with the fan loop and thermal clamp can oscillate; test with both fan controllers.
- Real capping steps processor power states, so compute lost is not linear in watts. Report watts, not performance.
