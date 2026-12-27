# DCI-274 Is DellPowerEdgeR570's first-fit packing the fewest servers? A lower bound on every scenario proves it is in all 36, but only with two bounds: the volume bound (total demand over one server's capacity) is tight in 28, and the eight inference scenarios on 800 W supplies need a second one, because no two 380 W services fit in one server's 650 W, so six servers is the minimum, not the volume bound's four

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

`DellPowerEdgeR570` packs a workload fleet onto R570s with first-fit
decreasing (FFD) and records which resource opened each server. Its
README calls the packing "illustrative first-fit decreasing, not a
buyer's sizing tool", and the page cannot say whether the server count it
shows is the fewest possible. FFD is a heuristic; in general it can use
more bins than necessary.

This item adds a **lower bound** to every scenario and a counter
`serversAboveBound` that is the FFD count minus the bound. A zero means
the count shown is provably the fewest. A scratch run of the engine's
rules over all 36 scenarios (three fleets × four processors × three
power builds) gives:

- **Volume bound** L1 = max over resources r of ⌈Σ demand_r / capacity_r⌉
  (cores, memory, accelerator positions, and watts with the 150 W empty
  draw taken off each server's budget). FFD equals L1 in 28 of 36.
- In the other 8 (the inference fleet on either 800 W build, all four
  processors), FFD opens 6 servers and L1 says 4: the volume of watts,
  6 × 380 + 3 × 15 = 2,325 W over 650 W per server, rounds up to 4.
- **Big-item bound** L2: workloads that take more than half of one
  server's budget in any one resource cannot share a server with each
  other. Each 380 W inference service needs more than 325 W of a 650 W
  budget, so the six services need six servers. L2 = 6 = FFD.

So with max(L1, L2) the counter is zero on all 36 scenarios: FFD is
optimal for every fleet the twin ships. The lesson for the page is about
the bound, not the heuristic: **the watts budget makes the inference
fleet a packing of large items, where the sum of demand says nothing
about the server count.** On the 1,500 W build the budget is 1,350 W,
three services fit per server, and the count drops to 2 = L1.

## Motivation

The twin's lesson is "the binding constraint moves". A reader who sees
six servers for six inference services will reasonably ask whether a
cleverer packing would do with fewer. The honest answer needs a bound,
and the bound teaches the second half of the binding-constraint story:
a constraint can bind by size (one item per bin) rather than by total.
The check also protects the twin: if a future fleet makes FFD
suboptimal, the counter goes positive and the page says so instead of
implying an optimum.

## Current state

- `DellPowerEdgeR570/backend/app/engine.py`: `core_limit` (cores ×
  overcommit, 100 %), `memory_limit` (1,024 or 4,096 GB),
  `watt_limit` (one supply's rating), `ACCELERATOR_SLOTS = 3`,
  `dominant_share`, `packing_order` (dominant share descending, ties by
  name), first fit over open servers in order; `Server.free()`.
- `DellPowerEdgeR570/backend/app/presets.py`: `BASE_WATTS = 150`,
  processors (144, 96 E-cores; 86, 64 P-cores), power builds (single
  800, redundant 800, redundant 1,500), fleets `memory-heavy`,
  `core-heavy`, `inference`.
- No bound, no optimality claim, no counter.

## Proposed design

`DellPowerEdgeR570/backend/app/bounds.py` (pure):

```python
def volume_bound(s: Scenario) -> tuple[int, OpenedBy]:
    """max over resources of ceil(total demand / per-server capacity),
    with the resource that attains it."""

def big_item_bound(s: Scenario) -> tuple[int, OpenedBy]:
    """For each resource r, count workloads with demand_r > cap_r / 2;
    no two of them can share a server, so the count is a lower bound.
    Report the largest count and its resource."""

def lower_bound(s: Scenario) -> Bound:   # max of the two, with the reason
```

Response additions: `bound` (servers, which bound, which resource),
`serversAboveBound` (FFD − bound, ≥ 0, asserted), and a sentence on the
final step: "Six servers is the fewest: no two inference services fit
under one 800 W supply's 650 W budget."

Table the spec pins (FFD / L1 / L2 on the single-800 build; the
redundant-800 rows are identical because the budget is one supply's
rating):

| Fleet | 144E | 96E | 86P | 64P |
|---|---|---|---|---|
| memory-heavy | 4 / 4 / — | 4 / 4 / — | 3 / 3 / — | 4 / 4 / — |
| core-heavy | 2 / 2 / — | 3 / 3 / — | 4 / 4 / — | 5 / 5 / — |
| inference | 6 / 4 / 6 | 6 / 4 / 6 | 6 / 4 / 6 | 6 / 4 / 6 |

On redundant-1500, inference packs into 2 servers on every processor,
equal to L1 (the accelerator bound, 6 cards over 3 positions, and the
watts bound both give 2).

## Implementation steps

1. Write `bounds.py` and `tests/test_bounds.py`: the bound is ≤ the FFD
   count on all 36 scenarios; equal on all 36; the inference/800 rows
   name the watts big-item bound; a constructed fleet where FFD is known
   to exceed the optimum (the textbook 6-item example scaled to cores)
   gives a positive `serversAboveBound`, so the counter is computed, not
   typed.
2. Add `bound` and `serversAboveBound` to the pack response and the
   final step's narration at all five levels.
3. Frontend: one line in `PackCounters.tsx` ("fewest possible: 6, proven
   by the watts per service") and a marker on `ComparisonTable.tsx`.
4. Tour beat after the power-loss step: `six-is-the-fewest`.

## Acceptance criteria

- `serversAboveBound == 0` for all 36 shipped scenarios.
- For inference on 800 W, `bound.kind == "big-item"`, `bound.resource
  == "power"`, `bound.servers == 6`; L1 reported alongside as 4.
- The constructed counterexample yields a positive gap.
- The README's "illustrative first-fit decreasing" line gains "and
  proved optimal for these fleets by a lower bound".

## Effort estimate with reasoning

M (about 4 to 5 hours): two short functions and their tests; the
counterexample needs care so that it is a real FFD failure under the
twin's own tie-breaking order.

## Risks

- The proof is per scenario. A user-made fleet (if the twin gains
  custom fleets) may show a gap; that is the point of the counter, but
  the copy must not promise optimality in general.
- Multi-resource packing lower bounds are weaker than single-resource
  ones; the spec keeps to the two simple bounds rather than an LP
  relaxation, which would need a solver.

## Status history

- 2026-12-13: Proposed (08:00 ET slot). FFD counts and both bounds from
  a scratch re-implementation of the engine's packing rules (dominant
  share order, first fit, 150 W base, one supply's rating) over the 36
  scenarios in `presets.py` at `add-ai-factory-twins` (`5f368ec`); to be
  confirmed against the engine's own output when built.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
