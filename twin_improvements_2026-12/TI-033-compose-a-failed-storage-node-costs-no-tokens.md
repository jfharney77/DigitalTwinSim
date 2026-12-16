# TI-033 compose: the storage-to-GPU seam cannot show a failed storage node, because the Exascale engine's bandwidth ignores the failure
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
C3 carries PhysicsStorage's delivered read bandwidth into PhysicsCompute, so a storage failure should show up as idle GPUs. It cannot. For the `exascale` product, `fail-node` logs "Node lost" and starts a rebuild, but pool capacity is computed from the configured unit counts, so delivered IOPS and `gpu_idle_due_to_data_pct` do not move. I ran the chain's own `EXASCALE` scenario for 73 hours with and without a `fail-node` at hour 48: the distribution of idle percentages was identical (34 ticks at 4.0, 27 at 37.4, 6 at 18.2, 6 at 48.9).

## Current state
- `PhysicsStorage/backend/app/engine.py`: `fail-node` does `units -= 1`; `pool_capacities_k(cfg)` reads `cfg.lightning_units`, `file_units`, `object_units`, `block_units`; `iops_capacity_k` returns their sum for exascale and never uses `units`.
- The flash model's `usable_now` also uses `cfg.units`.
- `compose/presets.py` `storage-feed` injects no failure. `couplings/c3*.py` reduces the run to distinct operating points and measures each for 600 s, so hours lost over the storage run are not totalled.

## Proposed design
- Engine: keep live counts per pool; `fail-node` takes an optional pool (default the largest share, `lightning`) and removes one unit from it. `pool_capacities_k` accepts the live counts. `add-nodes` likewise.
- compose: a new preset `storage-feed-node-loss`, and a C3 field on each point, `gpuHoursOverStorageRun` = idle fraction x GPUs x utilisation x hours at that point.
- A headline line: GPU-hours lost with the failure minus without.
- Existing presets inject no failure, so their traces stay byte-identical.

## Implementation steps
1. Failing test first: exascale capacity after `fail-node` is lower.
2. Implement live pool counts; run PhysicsStorage, compose, Learn and golden checks.
3. Add the preset, the weighted total and leveled prose.

## Acceptance criteria
- After one lightning node fails, lightning capacity is exactly (n-1)/n of before.
- With demand above capacity, `gpu_idle_due_to_data_pct` rises; with ample headroom it does not.
- Both C3 seams still hold on the new preset.
- The weighted GPU-hours equal the sum over ticks of the storage trace within rounding.
- PhysicsStorage default and non-exascale traces are unchanged.

## Sources to confirm
- Per-node IOPS constants are the engine's existing ones. Which pool a node belongs to is a modelling choice to state.
- Whether a lost Lightning node removes its full share of bandwidth depends on the file system's redundancy; do not claim Dell behaviour.

## Risks
- A lab or course answer may rest on today's behaviour (`tests/test_labs.py` injects `fail-node`); check which product it uses.
- One node of 16 costs 6 percent of one pool, which may sit under the headroom; choose the preset's demand so the effect is visible and say it was chosen.
