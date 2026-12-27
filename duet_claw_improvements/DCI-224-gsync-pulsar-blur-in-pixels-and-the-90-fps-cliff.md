# DCI-224 Motion blur in pixels in NvidiaGSync: on a 960 px/s pan the twin's own Pulsar frames blur 0.8 to 2.4 px against 3.2 to 9.6 px held, Pulsar at its 90 fps floor matches holding at the panel's 360 Hz ceiling, and one frame below 90 fps the blur jumps fourfold, from 2.7 to about 10.8 px

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The NvidiaGSync twin already strobes: `strobes()` decides from a frame
interval whether G-SYNC Pulsar pulses the backlight, the pulse is a
quarter of the frame (`PULSE_DIVISOR = 4`), and Pulsar runs from
`PULSAR_MIN_HZ = 90` (NVIDIA's default floor, per the twin). The copy
says strobing "shortens the time each frame is visible", but the twin
never says how much sharper that makes motion.

Eye-tracking (persistence) blur on a sample-and-hold display is the
distance an object moves while one frame stays lit: blur = speed × time
lit. This item adds that one formula and reads it over the twin's own
frames, at an illustrative 960 px/s pan:

- The `PULSAR` phase's 16 frames (240 to 720 ticks at 72 ticks/ms, so
  3.33 to 10 ms, 300 to 100 fps) blur **3.2 to 9.6 px (mean 5.55 px)
  held** and **0.8 to 2.4 px (mean 1.39 px) with Pulsar**.
- With a quarter pulse, a frame at f fps is as sharp as holding at 4f.
  Pulsar's frames in the twin are each as sharp as a 400 to 1,200 Hz
  hold, beyond the panel's 360 Hz.
- **At the 90 fps floor Pulsar blurs 2.67 px, exactly what holding at
  the panel's 360 Hz ceiling gives** (960 / 360). So Pulsar's worst case
  is the panel's best held case.
- **The cliff:** at 89 fps `strobes()` returns false, the frame is held,
  and blur is 960 / 89 = 10.8 px, four times the 2.67 px one frame rate
  step above. The twin's `LOW` frames (25 to 44 fps, never strobed) blur 22 to 38.4 px.

## Motivation

- It turns the twin's qualitative strobing copy into a number a reader
  can see and check (pixels of smear), using only constants the twin
  already has.
- The 90 fps cliff is a real usability fact the twin's constants imply:
  a game hovering around 90 fps flips between sharp and smeared. That is
  worth a scenario.
- G-SYNC has one earlier catalog mention (DCI-020's trace verdicts); this
  is its first item of its own.

## Current state

On `add-ai-factory-twins` (5a22ed8), `NvidiaGSync/backend/app/engine.py`:
`TICKS_PER_SECOND = 72_000`, `MAX_REFRESH_HZ = 360`, `PULSAR_MIN_HZ = 90`,
`PULSE_DIVISOR = 4`, `MIN_REFRESH_HZ = 48` (the twin's own floor, which
its README explains), frame lists `MATCHED`, `UNEVEN`, `LOW`, `CEILING`
and `PULSAR`, `present_variable()`, `strobes()` and the per-phase copy.
No function computes blur.

## Proposed design

- `NvidiaGSync/backend/app/blur.py`, pure:
  - `persistence_ms(interval_ticks, strobed)`: `interval / 4` when
    strobed, else the interval (VRR holds a frame until the next).
  - `blur_px(interval_ticks, strobed, speed_px_s=960)`.
  - `equivalent_hold_hz(interval_ticks, strobed)`: `1000 / persistence`.
  - `phase_blur(frames)`: per-frame and mean blur for a phase, using the
    engine's own `strobes()`.
- New fields on each state: `blurPx` and `heldBlurPx` (the same frame
  without strobing), so the counters can show both.
- A `blur-cliff` scenario: frames alternating 88 and 92 fps; blur
  alternates about 10.9 and 2.6 px.
- `BlurStrip` under the timeline: one bar per frame as long as its smear,
  held ghost behind it.

## Implementation steps

1. `blur.py` with tests pinning: PULSAR phase mean 5.550 held and 1.3875
   strobed at 960 px/s; min/max 3.2 / 9.6 and 0.8 / 2.4; 90 fps strobed
   = 360 Hz held = 2.667 px; 89 fps held 10.79 px; `LOW` phase all held.
2. Add the two state fields behind no change to existing values; update
   golden digests deliberately with the new fields only.
3. Scenario, strip and copy at the twin's reading levels, with the
   960 px/s speed labelled illustrative and the formula's limit (it
   ignores pixel response time and the strobe's crosstalk).

## Acceptance criteria

- `blurPx` comes from `strobes()`; no second Pulsar rule exists.
- The 4f equivalence is a property test over every interval from
  `SCAN_TICKS` to `PULSAR_MAX_TICKS`.
- The cliff scenario shows the fourfold jump at the floor.

## Effort estimate with reasoning

M: one small pure module, two state fields, a scenario and a strip. The
care is in stating the formula's limits honestly.

## Risks

- Persistence blur ignores liquid-crystal response time, which at
  quarter-frame pulses can matter; the copy must say the strip is the
  persistence part only.
- If a later firmware or the twin's README changes the 90 fps default,
  the cliff moves with `PULSAR_MIN_HZ`, which the module reads.
- Equal average brightness with a 25 % pulse needs four times the peak
  backlight; the twin states that ratio and claims no nits.

## Status history

- 2026-12-11: Proposed (16:00 ET slot). `NvidiaGSync` README and
  `engine.py` read on `add-ai-factory-twins` 5a22ed8; every figure
  computed from the engine's constants and frame lists.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
