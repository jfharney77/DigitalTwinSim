# TI-098 DellPowerEdgeR570: the fleet that packs into four servers needs five to survive losing one

- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The sizing trace fills servers to 100 % of memory and the only fault it plays is a power feed. A buyer's first sizing question is what
happens when one server dies. With today's packing the answer is that its workloads have nowhere to go.

## Current state
`DellPowerEdgeR570/backend/app/engine.py`: first-fit decreasing, phases `fleet, pack, packed, fault, outcome`.
Default (memory-heavy, 144 E-cores): 4 servers; three hold exactly 1,024 of 1,024 GB and the fourth 768, so 256 GB is free fleet-wide.
Losing server 1 strands 768 GB of workloads. On the 86-P-core part, 3 servers each have 6 cores free: losing one strands almost all of it.
No scenario reserves a spare, and no memory is set aside for a host operating system.

## Proposed design
Engine: a pure `survive_one(scenario, placement)` that, for each server in turn, tries to place its workloads on the others (same fit rule)
and returns the homeless list; then `n_plus_one(scenario)` = the smallest server count at which every single loss re-places fully.
Two additive inputs with defaults that change nothing: `spare_policy` ("none" | "n+1") and `host_reserve_gb` (0).
API: `outcome` gains `homelessOnWorstLoss` and `serversForNPlusOne`; `/api/pack` comparison shows both per processor.
UI: on the packed step, click a server to fail it; homeless workloads show as a red list beside the rack.
The comparison table gains the column "to survive one", which is where the processor choice can change (expected: E-core 4 to 5, P-core 3 to 4).

## Implementation steps
1. Write `survive_one` and `n_plus_one` with tests, including a brute-force check on small fleets.
2. Add fields, table column, click-to-fail view.
3. Add `n+1` variants to the scenarios; keep the 36 existing ids byte-identical.
4. Prose at five levels, with the packing still labelled illustrative.

## Acceptance criteria
- With `spare_policy="n+1"`, every single-server loss places all placed workloads within every limit.
- One server fewer than `serversForNPlusOne` leaves at least one homeless workload for some loss.
- Default trace and digests for existing scenario ids unchanged apart from additive outcome fields.
- With `host_reserve_gb=0` placements equal today's.
- Hypothesis: `serversForNPlusOne >= server_count`.

## Sources to confirm
- None from Dell: this is packing arithmetic on figures already sourced. A host reserve value, if ever defaulted above 0, is an estimate.

## Risks
- First-fit re-placement is not optimal; report "this method cannot place" and check small cases by brute force.
- Real clusters restart and do not migrate from a dead host; say the check is for capacity, not downtime.
