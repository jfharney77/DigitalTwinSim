# DCI-009 AI factory balancer for idle GPUs

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Add a balancer to the AI factory capstone: given a power budget and a cost
target, it searches storage bandwidth, fabric oversubscription, rack count and
checkpoint interval for the build that keeps GPU idle time lowest per dollar,
and explains which subsystem was the constraint at each step.

## Motivation

`PhysicsAIFactory` shows that GPUs sit idle because data did not arrive, and
its labs ask the learner to fix starvation by hand. What it does not show is
the shape of the trade-off: where the next dollar or megawatt does the most
good, and that the answer moves (storage first, then fabric, then checkpoint
cadence). A balancer that traces its own search makes the bottleneck
relocation visible and gives learners a reference answer to check their lab
work against.

## Current state

- `PhysicsAIFactory/backend/app/models.py`: `FactoryConfig` with
  `ComputeBlock` (racks, gpus_per_rack, gpu_peak_w), `FabricBlock` (type,
  oversubscription), `DataBlock` (storage_gbps), `FacilityBlock` (mw_budget,
  cooling), `ResilienceBlock` (checkpoint_interval_min, restart_min,
  gpu_mtbf_h) and `CostBlock`.
- The trace's hero number is `gpu_idle_data_pct`.
- `PhysicsAIFactory/backend/app/labs.py`: graded labs on starvation
  (for example "GPU idle due to data never above 1%").
- `NvidiaRunAI/` schedules jobs onto a GPU pool; it balances work across
  GPUs, not the factory's build. No overlap.

## Proposed design

- **Pure function** `balance(config, job, objective, budget) -> BalanceResult`
  in `PhysicsAIFactory/backend/app/balance.py`, calling the existing pure
  `simulate`.
- **Search:** greedy marginal-gain steps (each step tries one increment per
  knob and keeps the best tokens per dollar), then a local exhaustive check
  around the result. Checkpoint interval is seeded from the Young/Daly
  optimum `sqrt(2 · checkpoint_cost · MTBF_cluster)` and then refined.
- **Constraints:** `mw_budget` and the existing validation rules in
  `validation.py`.
- **Output:** the path of steps with the constraint named at each one (data,
  fabric, power, failures), the final config, and its idle percentage and
  $/token proxy.
- **Lab safety:** the balancer is hidden while a lab is open, so it does not
  hand out graded answers.

## Implementation steps

1. Write `balance.py` with tests.
2. Endpoint `POST /api/balance`.
3. Frontend: "Balance this factory" button and a step list beside the strip
   charts.
4. Copy for each reading level, naming the constraint in plain words.

## Acceptance criteria

- Pure and deterministic.
- Never returns a config that fails `validation.py` or exceeds the power
  budget.
- From the `starved` preset, the first step raises storage bandwidth.
- The result's idle percentage is no worse than the starting config's, and the
  local check proves no single-knob neighbour is better.
- Checkpoint interval lands within 20% of Young/Daly for the cluster's MTBF.

## Effort estimate with reasoning

L (1 to 2 days). The simulation exists and is pure; the work is the search, a
clear step narrative, and the guard around labs.

## Risks

- Greedy search can stop at a local optimum. The local exhaustive check and an
  honest "best found" label cover it.
- Could undercut the labs; the hide-during-lab rule addresses that.

## Status history

- 2026-12-04: Proposed. Rebuilt from a scheduled run that could not save its
  files.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsAIFactory/backend/app/balance.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Hidden while labs are open.
