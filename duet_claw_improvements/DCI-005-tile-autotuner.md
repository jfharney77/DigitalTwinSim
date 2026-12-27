# DCI-005 Tile-size and double-buffer autotuner

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Add an autotuner to the GPU twin: given a profile and a matmul shape, it runs
the pure engine over every sensible tile size, with and without double
buffering, in CUDA and tensor mode, and reports the fastest and the most
energy-efficient configuration, with a small chart of the whole search.

## Motivation

The GPU twin teaches each knob separately (tiling, bandwidth, double
buffering, tensor cores, power). Real kernels are tuned by searching the
combination, and the best choice moves between profiles: a laptop part and an
H100 want different tiles. Showing the search makes the trade-offs concrete and
answers the question every learner asks next: "so which setting should I use?"

## Current state

- `GPU/backend/app/models.py`: `Workload` has `tile_size` (0 = whole matrix),
  `double_buffer`, `execution` (`cuda` or `tensor`), `block_size`, `M`/`K`/`N`.
- `GPU/backend/app/engine.py`: `simulate(profile, workload)` is pure;
  `analyze()` returns cycles, regime, and since spec_25 energy and
  `joules_per_mac`.
- `GPU/spec_11_diff_mode.md` compares two hand-picked configurations; nothing
  searches.
- On `main`, `backend/app/engine.py` has `simulate` and `analyze` without the
  power model; the tuner can rank by cycles only there.

## Proposed design

- **Pure function** `autotune(profile, workload, objective) -> TuneResult` in
  `GPU/backend/app/tune.py`. No FastAPI imports; reuses `simulate` and
  `analyze`.
- **Search space:** tile sizes 0 and every divisor of N between 2 and N/2 (and
  non-divisors if tiling supports ragged edges), `double_buffer` on and off,
  `execution` cuda and tensor where the profile supports it. At N ≤ 64 this is
  tens of configurations, each a fast pure run, so exhaustive search is fine.
- **Objectives:** `cycles` (Σ cycle_cost), `energy` (joules), `joules_per_mac`,
  or a Pareto front of cycles against energy.
- **Result:** every configuration's metrics, the winner per objective, and a
  one-line reason in plain words (for example "tile 8 keeps the working set in
  shared memory; double buffering hides 70% of load time").
- **Endpoint:** `POST /api/tune` with the same `Workload` body.
- **Frontend:** a "Find the best setting" button in Controls; a small scatter or
  bar chart of the search; clicking a point loads that configuration into the
  player.

## Implementation steps

1. Write `tune.py` and tests.
2. Add the endpoint and response model (check camelCase keys against
   `types.ts`).
3. Add the button and chart after the in-flight Visual set lands.
4. Add a tour step to lesson 05 (tiled matmul) that runs the tuner.

## Acceptance criteria

- `autotune` is pure (passes the engine purity test) and deterministic.
- The reported winner's metric equals the minimum over the full search,
  checked by brute force in the test.
- For at least two profiles, the best tile differs, and a test pins that.
- With double buffering on, the winner never has more cycles than the best
  serial configuration of the same tile.
- Request time under 1 second at N = 64 on the largest profile.

## Effort estimate with reasoning

M (2 to 6 hours). The engine already does the hard work; the tuner is a loop,
a ranking and a response model. The chart is small. Most risk is in choosing a
search space that respects existing validation (tile limits, tensor-mode
constraints).

## Risks

- Some combinations are invalid (tensor mode needs `mma_k`-aligned shapes).
  Skip and report them rather than error.
- `GPU/frontend/src/` is in the in-flight no-touch zone today; the backend can
  ship first.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/tune.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: No lesson-tour step.
