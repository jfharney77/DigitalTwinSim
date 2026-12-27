# DCI-190 The part of a frame that doesn't shrink with resolution, in NvidiaDLSS: with 40 % of a 1080p frame's cost fixed, Performance mode speeds the standard scene up 2.6 times instead of the 3.7 the linear model shows, and Ultra Performance 3.7 instead of 7.6

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

NvidiaDLSS's counterfactual ("the frame rate the same renderer reaches
when all of that second goes on rendering every output pixel") uses a
render cost that is linear in pixels: the standard scene takes 12.5 ms at
1920 x 1080, so 50 ms at 3840 x 2160. Real frames have work that does not
scale with the output resolution: geometry and skinning, shadow maps at
their own resolution, simulation, culling, driver and CPU submission.
With a fixed share f of the 1080p frame cost, native 4K is cheaper than
the linear model says, so the speedup DLSS Super Resolution buys is
smaller. The pixel ledger (1/16, 1/24) does not change; the speedup and
the counterfactual frame rate do. This is Amdahl's law applied to
resolution.

## Model

Frame cost at render pixels p, anchored at the twin's 1080p figure c₁:

    t(p) = f·c₁ + (1 − f)·c₁ · p / p₁,  p₁ = 1920 x 1080

Super Resolution adds NVIDIA's 1.05 ms (RTX 5090, 4K, Preset M, already in
the engine). Speedup of mode m over native 4K:

    S(m) = t(p_4K) / (t(p_4K · s_m²) + 1.05 ms)

As f → 1, S → c₁ / (c₁ + 1.05 ms) < 1: upscaling a frame whose cost
does not depend on pixels only adds the model's time.

## Worked check (engine's constants, standard scene c₁ = 12.5 ms)

| Fixed share f | Native 4K | Quality | Performance | Ultra Performance |
|---|---|---|---|---|
| 0 (engine today) | 50.0 ms, 20 fps | x2.15 | **x3.69** | x7.57 |
| 0.2 | 42.5 ms, 24 fps | x1.99 | x3.14 | x5.32 |
| 0.4 | 35.0 ms, 29 fps | x1.81 | **x2.58** | **x3.73** |
| 0.6 | 27.5 ms, 36 fps | x1.58 | x2.03 | x2.55 |

Heavy scene (c₁ = 20 ms): Performance x3.80 at f = 0, x2.66 at f = 0.4.

Because the cost is anchored at 1080p, Performance mode's own frame time
(13.55 ms, 74 rendered fps) is the same for every f; what moves is the
native counterfactual, from 20 fps to 29 fps at f = 0.4. Ultra Performance
moves most, since it renders the fewest pixels and so leans most on the
part that does not shrink.

## Motivation

- "DLSS makes it 3.7 times faster" is the linear model's claim, not a
  measurement. Showing the fixed share as a dial makes the twin's own
  assumption visible, as the engine's docstring already admits ("the
  linear-in-pixels render cost [is] illustrative").
- It explains a familiar observation: lower modes help less in
  CPU-bound or geometry-heavy games.
- No new NVIDIA figure is needed; the item only adds one parameter.

## Current state

- `NvidiaDLSS/backend/app/engine.py`: `SCENE_RENDER_US_1080P`,
  `REFERENCE_RENDER_PIXELS`, `SR_SCALES`, `UPSCALE_US_PER_FRAME = 1_050`,
  the GPU-time ledger (`render + upscale + generate + unspent ==
  1,000,000`) and the native counterfactual.
- `NvidiaDLSS/backend/app/models.py`: `ModeRow`, `PixelState`.
- `NvidiaDLSS/frontend/src/components/PixelCounters.tsx`,
  `PixelControls.tsx`, `PipelineView.tsx`.

## Proposed design

1. Engine: `FIXED_SHARE = 0.0` default (today's behaviour, golden digests
   unchanged) and `render_us(scene, pixels, fixed_share)` implementing
   t(p). Every current call site goes through it.
2. `ModeRow` gains `speedup_vs_native` (computed, rounded to 2 places).
3. An opt-in `fixed-share` scenario that replays the mode comparison at f
   = 0, 0.2, 0.4, 0.6 and draws S(m) as grouped bars in `PixelCounters`.
4. Copy: "part of every frame doesn't depend on how many pixels you
   render; the larger that part, the less a lower render scale buys".

## Implementation steps

1. Add `render_us` with tests: f = 0 reproduces every current number; the
   table above is pinned; S(m) → c₁ / (c₁ + 1.05 ms) as f → 1; the GPU-time
   ledger still sums to 1,000,000 µs at every f.
2. Add `speedup_vs_native` to `ModeRow` and the scenario.
3. Bars and copy in the frontend.

## Acceptance criteria

- Default trace and golden digests unchanged.
- The table is computed by the engine and pinned in tests.
- The fixed share is labelled illustrative wherever shown.

## Effort estimate with reasoning

M (3 to 5 hours): one function threaded through existing call sites, one
derived field, one scenario and a bar group.

## Risks

- The fixed share differs by game and by GPU; the panel must present it
  as a dial, not a measured value.
- Frame generation timing in the engine assumes the current render
  frame; changing render cost changes how many rendered frames fit the
  second, so the 6X and 4X ledgers must be rechecked at f > 0.

## Status history

- 2026-12-10: Proposed (12:00 ET slot). Table computed from the engine's
  constants; the fixed share is an illustration.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
