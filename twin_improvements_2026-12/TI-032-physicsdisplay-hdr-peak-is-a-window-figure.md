# TI-032 PhysicsDisplay: an HDR peak belongs to a small window, and the model currently lets a mini-LED hold it across the whole screen at 137.5 W of backlight
- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
With HDR content and local dimming off, `backlight_w` drives every zone at 2.5 times the SDR maximum: 55 x 2.5 = 137.5 W, about 173 W at the wall with electronics, against the 68.3 W on-mode figure the constant's own source note cites. A real backlight has a power and heat ceiling: full peak is reached on part of the screen, and a full white field is held lower. The twin should have the ceiling, and teach that "1000 nits" depends on how much of the screen is bright.

## Current state
- `PhysicsDisplay/backend/app/engine.py` `backlight_w()`: in `hdr`, `drive = hdr_boost` and, with dimming off, `lit = 1.0`; nothing limits the product. Values read from the venv: 137.5 W for HDR dimming off, 61.9 W with dimming on, 55 W full-field SDR at 100.
- `constants.py`: `hdr_boost = 2.5` is an estimate from 1000 over an assumed 400 cd/m2.
- `test_hdr_burst_exceeds_sdr_peak` pins only that HDR is higher.

## Proposed design
- A `backlight_ceiling_w` per class (estimate unless Dell states a full-screen sustained luminance). Drive = min(requested, ceiling / (max x lit)).
- Report `peak_nits` achieved and `limited: bool`, omitted when not limited so SDR traces stay byte-identical.
- Window-size curve: `GET /api/hdr-window` returns achievable nits against lit share from 2 to 100 percent.
- With dimming off, offer the monitor's likely behaviour (HDR capped at the SDR ceiling) and label it the model's.
- Draw the curve beside the zone grid with the current point.

## Implementation steps
1. Read the UP3221Q user's guide for full-screen sustained luminance and any HDR power behaviour.
2. Add the constant and clamp; update tests and the HDR lab if its numbers move.
3. Accept new golden digests for any HDR scenario with the reason.

## Acceptance criteria
- Backlight watts never exceed the ceiling on any tick, for any scenario (property test).
- With dimming on at the preset's lit share, the HDR trace is unchanged if it is under the ceiling.
- Achievable nits is non-increasing in lit share.
- HDR dimming-off no longer exceeds the cited nameplate logic for display power.
- Heat and power identities still close; SDR scenarios are byte-identical.

## Sources to confirm
- The ceiling value: not known to me; an estimate must be labelled until Dell's figure is read.
- Whether this monitor allows HDR with dimming off at all.

## Risks
- Labs that grade HDR energy (`labs.py`) may shift; re-check them.
- The edge-lit classes' HDR boost (1.15) may also exceed their ceiling; apply the clamp to all classes and check.
