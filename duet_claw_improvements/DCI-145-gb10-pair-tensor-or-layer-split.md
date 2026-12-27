# DCI-145 Split by tensor or by layer on the Pro Max GB10 pair: tensor splitting nearly doubles one stream's speed only if each crossing costs under about 200 µs, and two streams through the layer split match it with no tight sync at all

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`DellProMaxGB10` runs a model too big for one box by splitting it **by
layer**: each token runs through the first unit's 71 GB, crosses the
cable, runs through the second's 70 GB, and comes back. Its README is
honest that this adds capacity and no speed for one stream, and notes in
passing that "tensor-parallel runtimes exchange far more and can run both
units at once". The twin never shows that alternative.

This item adds it, with the twin's own constants (273 GB/s, 60 % achieved,
6 GB read per unit per token, 16 kB activations, 0.5 ms per crossing for
the layer split, 14 GB/s measured per port):

- **Layer split:** the units read in turn, so a token costs
  (6 + 6) / 163.8 GB/s + 2 crossings ≈ 73.3 + 1.0 ms ⇒ **13.5 tokens/s**
  (the twin's figure).
- **Tensor split:** both units read their half of every layer at once,
  6 / 163.8 GB/s ≈ 36.6 ms, but every layer ends with two all-reduces
  across the cable, 2 × L crossings per token. With L ≈ 94 layers (an
  estimate for a 235-billion-parameter mixture-of-experts of this shape):

| Cost per crossing | Tensor split, one stream |
|---|---|
| 500 µs (the twin's layer-split wake-up cost) | 7.6 tokens/s, slower than the layer split |
| 100 µs | 18.0 tokens/s |
| 20 µs | 24.6 tokens/s |
| 10 µs (an RDMA-class estimate) | 25.8 tokens/s |

  The break-even is about **199 µs per crossing**: below it the tensor
  split wins for one stream, above it the layer split does. The memory it
  saves (36.7 ms a token) is spread over 188 crossings, so the answer
  depends on the cable's latency, not its bandwidth; the bytes are still
  about 0.002 % of the port, as the README found.
- **Two streams through the layer split:** while unit 2 serves stream A,
  unit 1 serves stream B, so both boxes stay busy. Aggregate throughput
  becomes about 26.9 tokens/s with each stream still at 13.5, the tensor
  split's best aggregate, with only two loose crossings per token instead
  of 188 tight ones. (This assumes each stream reads its own experts, the
  mixture-of-experts worst case; shared reads would favour batching more.)

So the twin's advice becomes a decision with two inputs: one user who
wants speed and a low-latency transport ⇒ tensor split; several users or
an ordinary TCP path ⇒ layer split with two or more streams.

## Motivation

- "The pair is slower per token" is the twin's lesson; readers will ask
  whether it has to be. The answer is "it depends on per-crossing
  latency, and here is the line", which is a better lesson than either
  "yes" or "no".
- It ties to existing catalog items on pace and synchronisation
  (DCI-012, DCI-040) without duplicating them: those are many-GPU training
  steps; this is two-box inference decode over one cable.
- The GB10 twin appears nowhere in the catalog.

## Current state

- `DellProMaxGB10/backend/app/engine.py`: `seconds_per_token(read_gb_per_unit,
  crossings)` sums the units' memory time (sequential) and adds
  `crossings × (wire + CROSSING_OVERHEAD_S)`; `BIG_READ_GB = [6.0, 6.0]`,
  `CROSSINGS_PER_TOKEN = 2`, `CROSSING_OVERHEAD_S = 0.0005`,
  `PORT_MEASURED_GBYTES_PER_S = 14.0`; `PAIR_TPS` ≈ 13.5.
- README "Where research changed the brief" lists the three reasons the
  pair is slower and mentions tensor-parallel runtimes only in passing.

## Proposed design

- New pure functions in `engine.py` (or `split.py`):
  - `tensor_seconds_per_token(read_gb_per_unit, layers, crossing_s,
    xfer_kb)` = max(read) / achieved BW + 2 · layers · (crossing_s +
    xfer_kb / port rate).
  - `break_even_crossing_s(...)`: solves equality with the layer split.
  - `layer_split_throughput(streams)`: per-stream rate and aggregate, with
    the round time max(streams × stage time, one token's full time).
- Constants: `LAYERS = 94` (estimate), `TP_CROSSING_S = 10e-6`
  (estimate, with a range of 5 to 500 µs swept).
- A scenario `split-choice` after `steady`: the same model run tensor-
  split at two crossing costs and layer-split with two streams; fields
  `split_mode`, `streams`, `tokens_per_second` (per stream),
  `aggregate_tokens_per_second`, `crossings_per_token`.
- Counters show both rates; a small line chart of tensor-split rate
  against crossing cost with the break-even marked (shared `TraceViz` if
  it fits, else a static SVG in `PairCounters`).

## Implementation steps

1. Write the three functions with tests pinning: layer split 13.5 tok/s,
   tensor split 25.8 tok/s at 10 µs and 7.6 at 500 µs, break-even 199 µs
   ± 2, two-stream aggregate 26.9.
2. Add the scenario and fields; keep the existing trace's numbers and
   golden digest unchanged.
3. Copy at three reading levels, with every estimate labelled and the
   community measurement the README cites kept as the anchor for the
   layer split.

## Acceptance criteria

- The four pinned numbers reproduce from the engine.
- The existing trace's `tokens_per_second` values are unchanged.
- The copy states that LAYERS and the tensor-split crossing cost are
  estimates and that no Dell or NVIDIA source gives a tensor-split rate
  for this pair.

## Effort estimate

M (about 4 hours): closed-form arithmetic on constants the twin already
has, one scenario, one chart.

## Risks

- Real tensor-parallel runtimes overlap communication with compute, which
  moves the break-even up; the model is the no-overlap bound and should
  say so.
- Mixture-of-experts routing makes per-unit reads uneven under a tensor
  split; using the twin's even 6 + 6 GB is a simplification to state.

## Status history

- 2026-12-09: Proposed (00:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing split.py and SplitChoice.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
