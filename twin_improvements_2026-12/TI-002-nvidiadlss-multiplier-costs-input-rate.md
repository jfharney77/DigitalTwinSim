# TI-002 NvidiaDLSS: turning frame generation on lowers how often the game reads your mouse, and a multiplier past what the panel needs lowers it for nothing

- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin compares 59 input reads a second with the 236 the frame counter suggests. The comparison a player can act on is with generation off: the same renderer with Super Resolution alone reads input 73 times a second. Add a multiplier ladder that shows input rate, frames shown and hold-back for every setting.

## Current state
- `NvidiaDLSS/backend/app/engine.py` has `max_rendered_fps`, `frame_us` and `hold_back_intervals`. The trace's counterfactual on the latency step is `cf_input_interval_ms = 1000 / frames_out` (4.237 ms), which no setting delivers.
- The trace's `upscale` step runs 60 rendered frames with 187 ms of the GPU's second unspent, so it does not show the 73 the card could render.
- `mode_table()` assumes `rendered = 240 // multiplier` and says it does not claim a card reaches it.
- The `input-starved` scenario shows Dynamic mode under a heavier scene. It does not compare multipliers on one scene.

## Proposed design
- Engine: `multiplier_ladder(scene)`, pure, one row per multiplier 1 to 6 with `rendered = min(max_rendered_fps, 240 // m)`.
- Values for the standard scene, Performance mode (computed from the engine):

| Multiplier | Input reads/s | Frames shown/s | Hold-back ms |
|---|---|---|---|
| off | 73 | 73 | 0 |
| 2X | 65 | 130 | 7.69 |
| 3X | 62 | 186 | 10.75 |
| 4X | 59 | 236 | 12.71 |
| 5X | 48 | 240 | 16.67 |
| 6X | 40 | 240 | 20.83 |

- The lesson row: 5X adds 4 frames a second over 4X and costs 11 input reads; 6X adds the same 4 and costs 19.
- API: `multipliers` on the trace response. UI: a table under the trace with the current step's row marked, and a scene picker over the four existing scene costs.
- The trace itself is unchanged.

## Implementation steps
1. `multiplier_ladder` and a `LadderRow` model.
2. Serve it; regenerate the golden digest with the reason.
3. Table component; flag rows where the panel, not the GPU, limits the rendered rate.
4. One leveled sentence on the latency step pointing at the table.

## Acceptance criteria
- Every row satisfies `rendered * multiplier <= 240` and `rendered <= max_rendered_fps`.
- The 4X row equals the trace's `generate` step (59, 236, 12.712).
- Input rate never rises as the multiplier rises, for every scene.
- A test names the multipliers that add fewer than 5 frames over the previous one and lose input rate.
- Trace steps are byte-identical.

## Sources to confirm
- The 1.05 ms and 3.32 ms model costs are NVIDIA's (in the engine). 3X, 5X and 6X costs are the twin's straight-line extension. Scene render times are illustrative.
- Whether an application caps the rendered rate under a fixed 5X or 6X exactly as `240 // m` (NVIDIA's frame generation guide). Without a cap or V-sync the card would render faster and tear.

## Risks
- The hold-back figure is not click-to-photon latency; NvidiaReflex covers that. Label the column "added wait".
- The linear render model flatters upscaling (DCI-190). Let the ladder accept its fixed share when that lands.
