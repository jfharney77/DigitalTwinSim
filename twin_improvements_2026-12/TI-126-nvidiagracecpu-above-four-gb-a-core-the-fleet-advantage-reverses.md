# TI-126 NvidiaGraceCPU: Grace's extra nodes stop helping when a job needs more than about 4 GB a core
- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin's rack result is 33 nodes against 27: 4,752 cores against 3,888. That
assumes every core can be given work. A job that needs g GB per core can use only
min(144, 480 / g) cores on a Grace node, while the slotted comparison node can be
given more memory. At 3.33 GB a core the Grace node is full; above 480 x 33 /
3,888 = 4.07 GB a core the rack does less than the DIMM rack. Capacity fixed for
life is what turns a power advantage into a disadvantage.

## Current state
- `NvidiaGraceCPU/backend/app/engine.py`: `MEMORY_GB = 480`, `upgradable_gb()`,
  `nodes_within_budget()`; the rack is sized on power only.
- `catalog.py` lists 240, 480 and 960 GB with GB per core in prose.
- `capplan.py` (DCI-198) varies clock, not memory per core.

## Proposed design
- Pure `capacity.py`: `usable_cores(node_gb, g)` and `rack_cores(g, config)` for
  Grace 240/480/960 and the DIMM node at a chosen fitted capacity.
- A chart of usable rack cores against GB per core with the crossover marked, and
  a slider for the reader's job.
- The DIMM node's extra capacity costs watts: an estimated W per added GB slider
  reduces its node count, moving the crossover.
- `GET /api/capacity`; `/api/watts` unchanged.

## Implementation steps
1. Confirm the capacity options and the bandwidth of each from NVIDIA's datasheet.
2. Module and tests; node counts from `nodes_within_budget`.
3. Route, chart, leveled copy, golden digest for the new route.

## Acceptance criteria
- At 3 GB a core: 4,752 Grace against 3,888.
- Crossover for 480 GB at 4.07 GB a core with 0 W per added GB.
- At 960 GB Grace keeps 4,752 cores up to 6.67 GB a core (node watts held).
- The DIMM node's usable cores never exceed 144 per node.
- Trace digest unchanged.

## Sources to confirm
Capacity options and the 960 GB bandwidth (NVIDIA; the catalog already quotes
them). Holding node watts equal across 240, 480 and 960 GB, and the DIMM watts per
GB, are estimates. The DIMM node is the twin's yardstick, not a product.

## Risks
The DDR5 rack rests on NVIDIA's one-fifth power claim and the crossover inherits
it. Print it as "in this model". Whole-GB rounding of cores per node should be a
floor, stated, so hand checks match.
