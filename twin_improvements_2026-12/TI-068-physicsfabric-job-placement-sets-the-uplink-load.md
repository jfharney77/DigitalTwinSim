# TI-068 PhysicsFabric: Where the scheduler puts a job decides how much of it crosses the spine, from nothing to most of it
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Oversubscription only bites on traffic that leaves its leaf. The simulator treats all demand as leaving. Add job size and placement, so the same job can be free or ruinous depending on where its endpoints sit.

## Current state
- `PhysicsFabric/backend/app/engine.py`: for the fabric products, `fair = demand / leaves / spines_alive`. Every gigabit of demand is carried on uplinks.
- `Workload` has a pattern, a demand and flow counts; it has no job size or placement.
- DCI-048 models hash imbalance among uplinks; DCI-038 and DCI-139 model buffers. None changes how much traffic reaches the uplinks.

## Proposed design
- Optional `Workload.job_endpoints` and `placement: "packed" | "spread"`, absent by default.
- For an all-to-all job, each endpoint's remote share is `1 − (same-leaf peers) / (job − 1)`.
- Uplink demand per leaf = endpoints on that leaf × send rate × remote share.
- With 16 endpoints a leaf, 4 leaves, 400 Gb/s senders and two 800 Gb/s uplinks:

| Job | Packed | Spread over 4 leaves |
|---|---|---|
| 16 endpoints, per leaf uplink | 0 (0%) | 1,280 Gb/s (80%) |
| 64 endpoints (whole fabric) | 4,876 Gb/s (305%) | same |

- A guided scenario `placement`: run the 16-endpoint job packed, then spread, and read the uplinks and pauses.
- A build-panel control; the map lights which leaves hold the job.
- With the fields absent, every existing answer is byte-identical.

## Implementation steps
1. Add the two fields with the absent-value serializer already used for buffer fields.
2. Compute `leaf_uplink_demand(cfg, wl)`; feed it to the existing link math, using the busiest leaf.
3. Add the scenario and panel; units in `twinkit` spec and export.
4. Tests; golden unchanged for existing presets.

## Acceptance criteria
- A packed job no larger than one leaf puts 0 on every uplink.
- Spread load is never below packed load.
- A job filling the fabric gives equal results for both placements.
- The table values are reproduced within 1 Gb/s.
- Unset fields leave all presets and labs unchanged.

## Sources to confirm
- The arithmetic needs no source. Rail-optimised wiring, which changes which peers count as local, is not modelled; name it.
- Sender rate, job sizes and uniform all-to-all traffic are illustrative.
- Real collectives use rings and trees whose remote share differs from all-to-all; say the figure is for all-to-all.

## Risks
- Uneven job sizes across leaves make one leaf busiest; define it as the maximum and test an uneven case.
- Overlap with the existing demand slider: when a job is set, demand is derived and the slider must show as inactive.
