# DCI-270 Which mixture-of-experts imbalance DellPowerEdgeXE9785L's switchless mesh punishes: a hot expert costs the mesh nothing a switch of the same bandwidth would not, but a hot pair puts the traffic on one 76.8 GB/s link, so an all-to-all where each GPU sends half its tokens to one peer takes 4.2 times as long, and 7 times when it sends all of them (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

`DellPowerEdgeXE9785L` wires eight MI355X GPUs in a full mesh of 28
Infinity Fabric links, 153.6 GB/s each (76.8 GB/s each way), 1,075.2 GB/s
per GPU. Its honest trade is in the README: "a pair talking alone gets
one link, a seventh of the GPU's" bandwidth, and DCI-166 (Approved)
draws which collectives light which links. Mixture-of-experts models
send tokens GPU to GPU in an all-to-all at every MoE layer, and their
traffic is never uniform. This item asks which kind of unevenness the
mesh pays for.

Model one all-to-all where each GPU holds B bytes of tokens, keeps the
share routed to its own experts and sends the rest. On the mesh every
directed pair has its own 76.8 GB/s link, so the time is the largest
directed pair's bytes / 76.8 GB/s. The comparison is a **hypothetical
switch with the same per-GPU bandwidth** (537.6 GB/s each way), where the
time is the larger of the busiest sender's and the busiest receiver's
bytes / 537.6 GB/s. With B = 1 GB and a fraction s of every GPU's tokens
skewed and the rest uniform:

| Skew s | Hot pair: each GPU sends s to a different peer (a permutation) | | Hot expert: every GPU sends s to the same GPU | |
|---|---|---|---|---|
| | Mesh | Same-bandwidth switch | Mesh | Same-bandwidth switch |
| 0 (uniform) | 1.63 ms | 1.63 ms | 1.63 ms | 1.63 ms |
| 0.10 | 2.77 ms | 1.65 ms (×1.68) | 2.77 ms | 2.77 ms (×1.00) |
| 0.25 | 4.48 ms | 1.69 ms (×2.66) | 4.48 ms | 4.48 ms (×1.00) |
| 0.50 | 7.32 ms | 1.74 ms (×4.20) | 7.32 ms | 7.32 ms (×1.00) |
| 1.00 | 13.02 ms | 1.86 ms (×7.00) | 13.02 ms | 13.02 ms (×1.00) |

- **A hot expert costs the same on both:** the hot GPU receives on all
  seven of its links at once, which is exactly its whole port; a switch
  cannot deliver faster into one GPU than its port.
- **A hot pair is the mesh's weakness:** a sender with most of its tokens
  for one peer has one link to that peer, a seventh of its bandwidth,
  while a switch would give that pair the whole port. The penalty climbs
  to the full 7× when every token goes to one peer.

So the twin's trade becomes a rule a reader can use: **on the mesh, place
experts so that no GPU's tokens concentrate on one other GPU**; balancing
load per GPU (the usual MoE auxiliary loss) is not enough, because a
permutation is perfectly balanced per GPU and still 4.2× slower at
s = 0.5.

## Motivation

- The mesh's trade is the twin's lesson, and MoE all-to-all is the
  workload such a node is most often bought for. The item turns "a pair
  alone gets a seventh" into which real traffic patterns trigger it.
- The result is counterintuitive in both directions (hot experts are
  harmless here, perfectly balanced traffic can be slow), which makes it
  a good tour question.
- It does not repeat existing items: DCI-166 draws collectives (pair,
  ring, seven rings) on `NodeView`; DCI-208 (Approved) is token dropping
  from router skew in the GPU twin, about expert capacity, not links;
  DCI-048 (Implemented) is ECMP hashing in a switched fabric.

## Current state

- `DellPowerEdgeXE9785L/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`): `LINKS_PER_GPU = 7`, `LINK_GBPS = 153.6` (bidirectional,
  per link), `MESH_LINKS = 28`, `GPU_FABRIC_GBPS = 1,075.2`;
  `pair_gbps` and `gpu_fabric_gbps` on the power-on trace (the `mesh`
  step's prose states the pair trade).
- No traffic matrix, no collective timing beyond the pair and GPU
  totals.

## Proposed design

- `backend/app/alltoall.py` (pure):
  - `traffic(kind, s, bytes_per_gpu)` returns an 8 × 8 matrix for
    `uniform`, `permutation` (GPU i's skew to GPU (i + 1) mod 8) and
    `hot_expert` (all skew to GPU 1).
  - `mesh_seconds(T)` = max over i ≠ j of T[i][j] / (LINK_GBPS / 2).
  - `switch_seconds(T)` = max(max row sum, max column sum, off-diagonal) /
    (GPU_FABRIC_GBPS / 2); labelled as a hypothetical switch of equal
    per-GPU bandwidth, not the XE9680's NVSwitch.
  - `table(bytes_per_gpu=1e9)` for the five skews above.
- `/api/alltoall?kind=…&s=…` beside the unchanged trace.
- Frontend: a small panel with an 8 × 8 heat grid of the traffic matrix,
  the slowest link ringed, and the two times; it can reuse DCI-166's
  link highlighting once that lands.

## Implementation steps

1. Look in AMD's MI355X and Infinity Fabric material and Dell's XE9785L
   pages for per-direction link rates and any all-to-all guidance;
   confirm 76.8 GB/s each way or correct the constant's reading.
2. Write `alltoall.py` and `tests/test_alltoall.py` pinning the ten
   times above (B = 1 GB), that uniform traffic is equal on both, that
   hot-expert ratios are 1.00 at every s, and that the permutation ratio
   is 7.00 at s = 1.
3. Add the endpoint and the panel.
4. Tour question on the `mesh` step: "Every GPU sends half its tokens to
   one neighbour, each to a different one. The load per GPU is perfectly
   even. Why is it four times slower?"

## Acceptance criteria

- Times come from the engine's `LINK_GBPS` and `GPU_FABRIC_GBPS`; no new
  bandwidth constant.
- The table matches to the digits above; the switch is named as
  hypothetical everywhere it appears.
- The power-on trace's golden digest is unchanged.

## Effort estimate with reasoning

M (about 3 to 4 hours): one pure module over an 8 × 8 matrix, closed
forms, a small grid panel and tests.

## Risks

- Real all-to-all implementations can relay through a third GPU to use
  idle links (two hops), which would cut the permutation penalty at the
  cost of extra traffic; the twin should name that and may add it as a
  third column later.
- The per-direction rate assumes the 153.6 GB/s figure is the sum of
  both directions, as the twin's own comment says.
- B = 1 GB is a scale; ratios do not depend on it.

## Status history

- 2026-12-13: Proposed (04:00 ET slot). Constants read from
  `DellPowerEdgeXE9785L/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`); times from a scratch calculation of the formulas above.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
