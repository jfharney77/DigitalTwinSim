# DCI-198 Cap or count in NvidiaGraceCPU's 20 kW rack: a voltage-frequency power model and a roofline under a fixed budget, where the right cap is always the highest frequency at which the chosen node count fits (a staircase, not a smooth optimum), memory-bound work gains 45 % from 48 capped nodes for free while compute-bound work gains 7 % at 28 % more cost per unit, and whether compute and memory overlap decides which side of the line a real code falls on

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-10

## Summary

The Grace twin fills a 20,000 W rack with 600 W nodes and gets 33, against
27 if the same memory sat in DIMM slots. It runs every node at full power.
Operators of power-bound rooms do the opposite: they cap each node and
buy more of them. Whether that pays depends on three things the twin
already has the pieces for: how core watts fall with frequency (faster
than speed, because voltage falls too), whether the work is limited by
the cores or by the 1,000 GB/s of LPDDR5X, and whether node count is
limited by power, by slots or by money. This item builds that model,
proves where the optimum sits, and shows that the answer flips between
two defensible models of how compute and memory overlap. That last
point is why it is deep reasoning: the arithmetic is easy, the honest
conclusion is not.

## The model

Node power at core frequency f (GHz), with the twin's ledger split:

  P(f) = P_static + D · (f / f_max) · (V(f) / V_max)² + 32 W · u(f) + 100 W

- P_static = 90 W (the twin's `IDLE_CORES_WATTS`), D = 468 − 90 = 378 W,
  so P_cores(3.0 GHz) = 468 W as in the twin.
- V(f) linear from V_min = 0.65 V at f_min = 1.5 GHz to V_max = 0.90 V at
  f_max = 3.0 GHz (**estimates**; Grace's real V/f table is not public in
  what the twin has read).
- u(f) = bandwidth used / 1,000 GB/s; memory watts are the twin's
  32 mW per GB/s.
- Rest of node 100 W (the twin's `REST_WATTS["load"]`), held fixed.

Per-node throughput, normalized so a compute-bound node at f_max does 1:

- **Roofline (full overlap):** X(f) = min(f / f_max, m), where m is the
  throughput the memory system allows (m < 1 memory-bound at f_max).
- **Additive (no overlap):** X(f) = 1 / (f_max / f + 1 / m).

Rack: N nodes, N ≤ slots S, N · P(f) ≤ B = 20,000 W; throughput T = N · X.

### Three results to prove in the spec

1. **The staircase.** For fixed N, T rises with f and so does P, so the
   best f is the largest feasible one: f_N = min(f_max, P⁻¹(B / N)). The
   search is over N, not f, and the optimum is a corner of the budget,
   never interior. (Proof: X non-decreasing, P strictly increasing.)
2. **Memory-bound flatness.** Under the roofline, if m · f_max ≤ f_min the
   node loses nothing at any cap, so capping is free; under the additive
   model it always loses something. The two models bracket real codes.
3. **Energy per unit of work** P(f) / X(f) has an interior minimum for
   compute-bound work (static and rest watts amortize over speed) and is
   minimized at f_min for roofline memory-bound work.

## Results (scratch script, deterministic; all constants above are estimates; S = 48 slots, estimate)

Compute-bound (m = 2.0), roofline: memory half used at f_max, node 584 W.

| N | f_N (GHz) | Node W | Rack W | T | Annual cost per T* |
|---|---|---|---|---|---|
| 34 | 3.000 | 584.0 | 19,856 | 34.00 | best |
| 36 | 2.893 | 555.6 | 20,000 | 34.71 | |
| 40 | 2.667 | 500.0 | 20,000 | 35.55 | |
| 44 | 2.462 | 454.5 | 20,000 | 36.11 | |
| 48 | 2.273 | 416.7 | 20,000 | 36.37 | +28 % vs 34 at f_max |

Memory-bound (m = 0.4), roofline: node 600 W at f_max as in the twin.

| N | f_N (GHz) | Node W | T | Annual cost per T* |
|---|---|---|---|---|
| 33 | 3.000 | 600.0 | 13.20 | 22,562 |
| 40 | 2.587 | 500.0 | 16.00 | 22,135 |
| 48 | 2.163 | 416.7 | **19.20 (+45 %)** | 21,779 (−3.5 %) |

\* Cost per unit of throughput with an illustrative $8,000 per node-year
(capital spread over five years) and $1.71 per watt-year (0.15 $/kWh,
PUE 1.3).

- **Compute-bound:** 48 capped nodes do 7.0 % more work than 34 at full
  speed for 41 % more nodes; filling slots pays only if a node costs less
  than about $183 a year, so in practice never. The energy-optimal
  frequency is 2.19 GHz.
- **Memory-bound, roofline:** capping is free, so 48 nodes do 45 % more
  work and every unit costs less. A fixed fleet of 33 can instead run at
  1.5 GHz with no loss: 10,579 W instead of 19,800 W, about $15,750 a year.
- **Memory-bound, additive model:** the same 48 nodes gain 32 %, and cost
  per unit rises 6 %; capping wins only below about $2,285 per node-year.
  **The verdict flips with the overlap model**, so the planner must take
  the overlap from a measurement (a frequency sweep of the real code) and
  never assume it.

## Data model

- `twinkit/capcount.py` (pure): `VfCurve`, `node_power(f, m, overlap)`,
  `node_throughput(f, m, overlap)`, `f_for_count(N, budget)`,
  `plan(budget, slots, m, overlap, node_cost, energy_price) -> list[Row]`.
- NvidiaGraceCPU: optional `capPlan` on the rack step only; default trace
  and golden digest unchanged.

## Implementation steps

1. Read NVIDIA's Grace performance-tuning and power-management guides for
   the real frequency range, the power-capping interface and any
   published V/f or power-versus-frequency curve; replace the estimates
   or keep them labelled.
2. Write `GraceCPU/spec_cap_or_count.md` with the three proofs above, a
   worked derivation of f_N, and the break-even node cost in closed form.
3. Write an independent `tools/grace_capcount_tables.py` (bisection on
   f_N, grid check at 0.001 GHz) that reproduces both tables; pin them.
4. Implement `capcount.py` with tests: staircase monotone in N; ridge
   flatness under roofline; additive always loses at lower f; ledgers
   close (`coresWatts + memoryWatts + restWatts == nodeWatts`) at every
   f_N; rack watts never exceed 20,000.
5. Add `/api/capplan` and a panel with the overlap switch shown first.

## Acceptance criteria

- The two tables reproduced by two independent scripts to the printed
  precision.
- The overlap model is a visible input; the panel never shows a verdict
  without naming it.
- Existing trace, counters and the 33 / 27 node result unchanged.

## Effort estimate with reasoning

XL, deep reasoning: three proofs, two throughput models, a cost model and
an independent reproduction, each easy to get subtly wrong (the 584 W
compute-bound node, the integer budget corner, the break-even sign).
Expect 400k to 700k tokens of derivation and checking.

## Risks

- Every constant in V(f), slots and prices is an estimate; the
  conclusions are about shape and sign, and the copy must say so.
- Lower core clocks can lower achieved memory bandwidth on real chips
  (fabric clocks, prefetch); the roofline result is an upper bound.
- "Rest of node" watts may fall with fan speed at lower power; held fixed
  here.

## Status history

- 2026-12-10: Proposed (20:00 ET slot). Node ledger (468 + 32 + 100 W),
  20,000 W budget and 33 nodes from the twin on `add-ai-factory-twins`
  5a22ed8; tables from a deterministic scratch script. First intelligence
  item for NvidiaGraceCPU.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
