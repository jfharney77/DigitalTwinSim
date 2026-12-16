# TI-101 DellPowerEdgeR6715: the upgrade from 768 GB has a cheap path that loses bandwidth and a wasteful one that keeps it

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin fills an empty board. Owners start from a part-filled one and need more. Adding modules keeps the old ones and drops the bus
speed; replacing them keeps the speed and leaves a box of pulled DIMMs. A planner shows both for any start and target.

## Current state
`DellPowerEdgeR6715/backend/app/engine.py` has `evaluate(slots, dimm_gb)`, `slots_for(count)`, the module list and a static `contrast()`.
The trace never goes from one complete build to another. From 12 x 64 GB (768 GB, 499.2 GB/s): adding 4 gives 1,024 GB at 256.0 GB/s
(49 % less); adding 8 gives 1,280 GB at 320.0; adding 12 gives 1,536 GB at 384.0; replacing with 12 x 128 GB gives 1,536 GB at 499.2.

## Proposed design
Engine: pure `upgrades(count, dimm_gb, target_gb)` listing every Dell-allowed build that reaches the target, each with: modules kept,
bought, pulled, capacity, bus speed, bandwidth, whether it needs the HPR Silver fans (`needs_hpr_fans`). Mixing sizes stays refused.
Sort: highest bandwidth, then fewest bought. No prices.
API: `GET /api/upgrades?count=12&dimm=64&target=1024`, unknown combinations 404.
UI: a `#upgrade` section: start build, target slider, a scatter of options with bandwidth up and modules bought across, the existing slot
drawing for the chosen one with kept modules solid and new ones outlined.

## Implementation steps
1. Implement `upgrades` over `TWO_DPC_COUNTS` and `ONE_DPC_COUNTS` and every RDIMM.
2. Route, models, static handling.
3. UI and a use case "the VM host that needed 256 GB more".
4. Prose at three levels.

## Acceptance criteria
- For start 12 x 64 and target 1,024 the list contains 16 x 64 at 256.0 GB/s and 12 x 96 at 499.2 GB/s (1,152 GB).
- Every row is Dell-allowed per `evaluate` and uses one module size.
- "Kept" is 0 whenever the module size changes.
- A target above 6,144 GB returns an empty list with a sentence.
- `/api/populate` digest unchanged.

## Sources to confirm
- Already sourced: the matrix, counts and speeds. To confirm: that additions to a populated server follow the same order as a fresh
  fill (the manual's order implies it; the planner should say modules may have to move).
- Price and availability of module sizes are not modelled.

## Risks
- Peak bandwidth is not application throughput; a workload short of capacity gains from 256 GB/s with no swapping. Say so beside the chart.
- The 16 and 20 DIMM layouts are the twin's reading (README); carry that label.
