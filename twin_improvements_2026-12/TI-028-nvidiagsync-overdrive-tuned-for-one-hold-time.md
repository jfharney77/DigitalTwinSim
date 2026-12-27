# TI-028 NvidiaGSync: a pixel boost tuned for a 2.8 ms frame overshoots when variable refresh holds the frame for 21 ms, so overdrive must follow the frame time
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
An LCD pixel is slow, so the monitor drives it past the target to get there within one refresh. With fixed refresh the hold time is known. With VRR it is not: tuned for 360 Hz and held at 48 Hz, the pixel keeps moving toward the too-high drive value. In a first-order model with a 3 ms time constant (estimate) a boost exact at 2.78 ms overshoots the step by about 65 percent at 20.8 ms. Changing the boost with each frame's hold removes it. The twin's catalog talks about overdrive; no number shows why VRR makes it hard.

## Current state
- `NvidiaGSync/backend/app/engine.py` holds every frame's arrival and scan times in integer ticks; `PANEL` spans 48 to 360 Hz.
- `catalog.py` and `anatomy.py` describe overdrive and overshoot in words.
- `blur.py` (DCI-224) computes persistence blur and states that it ignores liquid-crystal response time.

## Proposed design
- Pure module `backend/app/overdrive.py`: pixel level L(t) = V + (L0 - V) e^(-t/tau); `drive_for(L0, target, hold)` = the V that lands on target at `hold`, clipped to the panel's range.
- Policies: `off`, `fixed` (tuned for the 360 Hz period), `variable` (uses the previous frame's time as the prediction, since the next one is unknown).
- Run over the trace's own frame list: per frame, error at the moment the next scan starts, signed (under or over).
- `GET /api/overdrive?policy=&tau_ms=`. A strip under the map draws the pixel curve for the selected frame and three bars of worst error.
- Default trace unchanged.

## Implementation steps
1. Read a primary source on variable overdrive (NVIDIA's G-SYNC module description) and record what it claims.
2. Write the module with hand-checked cases; endpoint; strip; leveled prose.

## Acceptance criteria
- At the tuned hold, `fixed` error is 0.
- For a mid-grey step with room to overdrive, `fixed` overshoot grows monotonically with hold and is 60 to 70 percent at 48 Hz with tau 3 ms.
- `variable` with constant frame times has zero error; its error is nonzero only where the frame time changes.
- Clipped drives (black to white) show undershoot at short holds instead.
- `GET /api/frames` and scenario digests unchanged.

## Sources to confirm
- tau is an estimate and grey-to-grey times vary by transition; label every percentage.
- That monitors predict the next frame time from the last is common engineering; attribute to NVIDIA only what is read.
- G-SYNC Compatible monitors differ in how they handle this; claim nothing per model.

## Risks
- A first-order pixel is a simplification; real panels and OLED (no overdrive needed in this form) differ. Scope the panel as LCD.
- Readers may confuse this error with tearing; keep the two counters apart.
