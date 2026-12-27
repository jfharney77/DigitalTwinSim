# DCI-358 When SHARP pays and who gets it, in DellQuantumX800: an α–β–γ model of ring, recursive halving-doubling and in-network all-reduce turns the trace's flat 1,600 → 2,900 into a function of endpoints and message size (SHARP's edge is 2.0x on large buckets and 7 to 16x on 64 KiB ones at 512 to 4,096 endpoints), shows the twin's 1.81x fits only about 8 endpoints, and allocates the switches' limited aggregation trees by an exact search that beats "biggest job first" by 48 % in a three-job example (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-16

## Summary

DellQuantumX800's `sharp` step is the twin's second idea: the switches do
the all-reduce arithmetic, so `fabricTbps` falls (36 → 22) while
`allreduceGbps` rises (1,600 → 2,900). Both numbers are typed. The trace
cannot say how the gain depends on how many endpoints take part or how big
each all-reduce is, cannot say when SHARP stops mattering, and treats SHARP
as free for everyone, when a switch can hold only a limited number of
aggregation trees at once.

This item replaces the typed pair with a model and a scheduler:

1. A cost model for three algorithms on the twin's fat tree, in the
   standard α–β–γ form (Thakur, Rabenseifner and Gropp, 2005), plus
   SHARP's in-network form.
2. The selector NCCL-style libraries effectively run: pick the cheapest
   available algorithm for (p, n).
3. An allocator for SHARP trees across jobs, where each switch has a
   capacity and a job needs a tree slot on every switch its endpoints
   span. Greedy fails; the problem is a small multidimensional knapsack,
   solved exactly for the sizes the twin draws.

## Motivation

- 2,900 Gb/s is above one 800 Gb/s port, and the trace never says what it
  is measuring (per GPU, per node with several NICs, or bus bandwidth).
  The model forces a unit.
- The twin's lesson, "raw traffic falls while effective throughput rises",
  is true, but its size is the interesting part: the large-message limit
  is a factor of 2(p − 1)/p, and the small-message gain is a latency gain
  that grows with p. Neither is visible.
- SHARP is a shared resource. Which jobs get trees is a real operator
  decision, and the obvious rule is wrong.

## Current state

- `DellQuantumX800/backend/app/engine.py` (`add-ai-factory-twins`
  `5f368ec`): `collective` step `fabric_tbps=36`, `allreduce_gbps=1600`;
  `sharp` step `fabric_tbps=22`, `allreduce_gbps=2900`; `burst` 38 / 2,600;
  `steady` 30 / 2,900. `SPINE_PERCENT_PER_TBPS = (16, 9)`.
- Invariant in `backend/tests`: `fabricTbps` strictly falls and
  `allreduceGbps` strictly rises at `sharp`.
- DCI-250 derives the credit fill from cable length in the same twin;
  DCI-230 times an all-reduce inside one XE9680 chassis (NVLink then
  NICs). Neither models algorithm choice or SHARP allocation.
- `DellQuantumX800/backend/app/catalog.py` mentions ring or tree
  all-reduce on the endpoints as the alternative to SHARP, in prose.

## Proposed design

### 1. Notation

- p endpoints (one 800 Gb/s port each), n bytes per all-reduce.
- B = 100 GB/s line rate per direction; η = 0.95 protocol efficiency
  (estimate); β = 1 / (η B) seconds per byte.
- α_e = 2.0 µs endpoint cost per message (estimate); α_h = 0.5 µs per
  switch hop (estimate); α_r = 0.3 µs reduction pipeline per switch level
  (estimate).
- γ = 1 / (3 TB/s): the GPU's own reduction cost per byte (estimate,
  memory-bound add).
- Fat tree of radix 72 per leaf downlink side (Q3400 has 144 ports; half
  down is an assumption). h(p) = 1 switch for p ≤ 72, 3 (leaf, spine, leaf)
  otherwise. SHARP tree depth d(p) = smallest d with 72^d ≥ p.

### 2. Costs

Ring (reduce-scatter then all-gather):

T_ring = 2(p − 1)·a + 2·((p − 1)/p)·n·β + ((p − 1)/p)·n·γ, with
a = α_e + h(p)·α_h.

Recursive halving-doubling (Rabenseifner; p a power of two):

T_rhd = 2·log2(p)·a + 2·((p − 1)/p)·n·β + ((p − 1)/p)·n·γ.

SHARP streaming aggregation: every endpoint sends n up and receives the
reduced n down at the same time on its full-duplex port, and the switches
add:

T_sharp = α_e + 2·d(p)·α_h + d(p)·α_r + n·β.

Lemma 1 (large-message limit). As n → ∞, T_ring / T_sharp and
T_rhd / T_sharp both tend to 2(p − 1)/p + ((p − 1)/p)·γ/β, which is
1.75 + 0.03 at p = 8 and 2.03 at p = 4,096. SHARP's bandwidth gain never
exceeds about 2: it removes the second pass, not the first.

Lemma 2 (half-bandwidth sizes). The message size at which an algorithm's
latency equals its bandwidth term is n½ = latency / (bandwidth per byte).
For the ring, n½ = p·a/β: about 14.5 MiB at 64 endpoints, 162 MiB at 512,
1.3 GiB at 4,096. For SHARP it is about 300 to 430 KiB regardless of p,
because d(p) grows by one per factor of 72. So at scale the ring is
latency-bound for every bucket size a training job actually uses, and
recursive halving-doubling is the right host algorithm below SHARP.

### 3. Worked table (estimates; scratch prototype of the formulas above)

| p | n | Ring µs | RHD µs | SHARP µs | Ring / SHARP | RHD / SHARP |
|---|---|---|---|---|---|---|
| 8 | 64 KiB | 36.2 | 16.2 | 4.0 | 9.1 | 4.1 |
| 8 | 64 MiB | 1,290.8 | 1,270.8 | 709.7 | 1.82 | 1.79 |
| 8 | 1 GiB | 20,127.6 | 20,107.6 | 11,305.8 | 1.78 | 1.78 |
| 64 | 1 MiB | 337.1 | 52.1 | 14.3 | 23.5 | 3.6 |
| 64 | 1 GiB | 22,919.2 | 22,634.2 | 11,305.8 | 2.03 | 2.00 |
| 512 | 64 KiB | 3,578.4 | 64.4 | 5.3 | 676 | 12.2 |
| 512 | 64 MiB | 5,009.4 | 1,495.4 | 711.0 | 7.0 | 2.10 |
| 4,096 | 64 KiB | 28,666.4 | 85.4 | 5.3 | 5,419 | 16.1 |
| 4,096 | 1 GiB | 51,622.4 | 23,041.4 | 11,307.1 | 4.6 | 2.04 |

The twin's ratio is 2,900 / 1,600 = 1.8125. Searching (p, n) over
p ∈ {8 … 64} and n from 1 KB to 100 GB with these constants, the ratio
against the ring equals 1.8125 only at p = 8 and n ≈ 75 MiB; for p ≥ 10 it
never falls below 1.83. So the trace's numbers describe a small job with
large buckets. The rebuilt trace states p and n and derives the pair.

### 4. Selector

`select(p, n, sharp_available) = argmin over {ring, rhd (if p is a power of
two), sharp (if available)} of T`. Return the algorithm and all three
times, so the UI can show what was passed over.

### 5. Allocating SHARP trees

Data: switches S with capacity c_s (aggregation trees they can hold at
once; an estimate until NVIDIA's figure for the Q3400 is found). Jobs J,
each with footprint F_j ⊆ S (every leaf its endpoints sit under, plus the
spines its tree uses), all-reduces per training step k_j, and saving per
step w_j = k_j·(min(T_ring, T_rhd) − T_sharp). Choose x_j ∈ {0, 1} to

maximise Σ w_j·x_j subject to Σ_{j : s ∈ F_j} x_j ≤ c_s for every s.

This is a multidimensional 0/1 knapsack (NP-hard in general). The twin
draws at most a few jobs, so solve it exactly by enumeration (2^J subsets,
J ≤ 16) and keep a greedy-by-saving answer beside it to show the gap.

Worked example (estimates): four leaves with c = 1, one spine with c = 2.
Job A: 256 endpoints on all four leaves, 64 MiB buckets, 16 per step,
w = 12.39 ms. Jobs B and C: 128 endpoints on two leaves each, 64 MiB, 12 per
step, w = 9.14 ms each. Greedy by saving takes A and blocks every leaf:
12.39 ms saved per step. The exact answer takes B and C: 18.29 ms, 48 %
more. Ranking by saving per switch slot (A 2.48 ms, B and C 3.05 ms each,
counting the spine as a slot) happens to find the right answer here, but
it is still a heuristic; the test suite keeps a case where it fails.

### 6. Data model

```python
class FabricConstants(CamelModel):  # all estimates, each with a source note
    line_gbps: int = 800; efficiency: float = 0.95
    alpha_endpoint_us: float = 2.0; alpha_hop_us: float = 0.5
    alpha_reduce_us: float = 0.3; gamma_tb_per_s: float = 3.0
    leaf_down_ports: int = 72

class CollectiveCost(CamelModel):
    p: int; bytes: int
    ring_us: float; rhd_us: float | None; sharp_us: float | None
    chosen: Literal["ring", "rhd", "sharp"]

class SharpJob(CamelModel):
    id: str; endpoints: int; bucket_bytes: int; per_step: int
    footprint: list[str]; saving_ms_per_step: float

class SharpAllocation(CamelModel):
    capacity: dict[str, int]; chosen: list[str]
    saved_ms_per_step: float; greedy_chosen: list[str]; greedy_saved_ms: float
```

All pure, in `DellQuantumX800/backend/app/collective.py`.

## Implementation steps

1. Look for NVIDIA's published figures for Q3400 port-to-port latency,
   SHARP v4 aggregation limits (trees per switch, maximum message size for
   low-latency versus streaming aggregation) and ConnectX-8 message rate.
   Replace each estimate that has a source; label the rest.
2. Write `DellQuantumX800/docs/spec_collective.md` with Lemmas 1 and 2
   proved, the table, and the knapsack formulation.
3. Write `tools/collective_tables.py`, an independent implementation that
   regenerates the table; then `collective.py`, tested against it to 0.1 %.
4. Check the closed forms against a small discrete-event simulation of a
   ring and of a two-level SHARP tree with chunked pipelining (seeded),
   within 3 % above 1 MiB.
5. Add `allreduceUnit` and `endpoints`/`bucketBytes` to the trace header;
   derive `allreduce_gbps` on `collective` and `sharp` from the model at
   the stated (p, n), keeping the strict rise invariant. Re-pin the golden.
6. Serve `collective` (the table for the stated p across sizes) and
   `sharpAllocation` (the three-job example) on `FabricResponse`.
7. One sentence on the `sharp` step and the catalog's SHARP entry: "about
   2x for big buckets, far more for small ones, if the job gets a tree".

## Acceptance criteria

- Lemma 1's limit and Lemma 2's n½ are asserted numerically for p ∈ {8,
  64, 512, 4,096}.
- The table above is reproduced to the printed precision from the stated
  constants.
- The trace's SHARP ratio is computed, and the twin names p, n and the
  unit of `allreduceGbps`.
- The allocator's exact answer is never worse than greedy, and the test
  set contains one case where greedy-by-saving and one where
  greedy-by-ratio are strictly worse.
- `fabricTbps` still falls and `allreduceGbps` still rises at `sharp`.

## Effort estimate

XL, deep reasoning: the proofs and the independent table are the easy
part. Finding which SHARP limits NVIDIA publishes for Quantum-X800,
reconciling the trace's unit, building and agreeing a discrete-event
check, and keeping every golden digest honest will take several long
verification passes (several hundred thousand tokens).

## Risks

- Every constant here is an estimate. The ratios are robust to them (the
  2(p − 1)/p limit has none of them), but the absolute microseconds are
  not, and the twin must say so.
- Real libraries use more algorithms (double binary trees, hierarchical
  NVLink-then-network). Name them in the catalog, model only the three.
- SHARP capacity per switch may not be published. If not, keep c_s as a
  labelled teaching value and say so on the allocation table.
- Recursive halving-doubling assumes p is a power of two and a
  non-blocking fabric; on an oversubscribed spine its long-distance steps
  contend and the ring can win. Note it; do not model contention here.

## Status history

- 2026-12-16: Proposed (catalog run, 04:00 ET slot, started from the
  channel). Every figure in the tables comes from a scratch prototype of
  the formulas above with the stated estimated constants; trace values
  read from the engine at `add-ai-factory-twins` `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
