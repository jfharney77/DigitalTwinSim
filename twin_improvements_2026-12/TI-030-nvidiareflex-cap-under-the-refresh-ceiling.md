# TI-030 NvidiaReflex: when the GPU can outrun a G-SYNC display, capping just under the refresh rate gives up 16 frames a second to delete a 5 ms wait
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin shows a queue that forms because the GPU is slow. It also forms when the GPU is fast: with V-SYNC on, a 240 Hz display takes a frame every 4.17 ms and everything behind it waits. Running the twin's own `frame_timing` with a 3 ms CPU side: unpaced at the 4.17 ms ceiling, back pressure is 1.17 ms and queue 4.17 ms; paced at 224 fps (4.46 ms) both are 0 and the CPU sleeps 1.46 ms. Fewer frames, less delay.

## Current state
- `NvidiaReflex/backend/app/engine.py` has `frame_loop` with `QUEUE_DEPTH`, and `CPU_BOUND` / `GPU_BOUND` cases.
- `scenarios.py` serves the GPU-bound default, CPU-bound and `jitter`. None has a display ceiling.
- A 240 Hz VRR panel is named in the scanout step; `catalog.py` has `vrr-240` and `fixed-vsync`. The loop does not know the refresh rate.

## Proposed design
- Scenario `refresh-ceiling`: GPU work 3 ms, CPU 3 ms, G-SYNC and V-SYNC on at 240 Hz. Three lanes: Reflex off with V-SYNC, Reflex with its cap, and V-SYNC off (tears).
- Model the ceiling as a consumer that accepts one frame per refresh period, which in `frame_timing` is an effective GPU time of max(gpu, period).
- Cap rule as data: 224 at 240 Hz, from the community formula r - r*r/3600, labelled estimate until an NVIDIA statement is read.
- A table for 144, 165, 240 and 360 Hz: cap, frames given up, milliseconds saved.
- New fields omitted when unset; default and other scenarios byte-identical.
- Cross-link `NvidiaGSync`'s frame-cap lab, which caps for the range and not for latency.

## Implementation steps
1. Read NVIDIA's Reflex guide or an NVIDIA article on the automatic cap with G-SYNC and V-SYNC.
2. Add the scenario and tests, leveled prose, `#scenario=`.

## Acceptance criteria
- Ceiling without pacing: queue equals one refresh period and back pressure is positive.
- With the cap: queue and back pressure are 0 and sleep is positive.
- The frame rate with Reflex is lower than without, and the copy says so (unlike the default, where it does not change).
- A GPU slower than the cap makes the scenario collapse to the GPU-bound behaviour.
- `pytest Learn` still passes.

## Sources to confirm
- That Reflex lowers the cap under G-SYNC with V-SYNC is widely reported; the formula is community-derived, not read from NVIDIA.
- Stage times are the twin's illustrative values.

## Risks
- Real swap chains may queue more than one frame at the ceiling, so 5.33 ms is a floor for the saving.
- If NVIDIA documents a different cap, only the data row changes.
