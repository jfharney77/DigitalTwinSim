# TI-011 DellPro7Webcam: under 50 Hz lighting the flicker-free exposure at 60 fps is 10 ms, not 16.7, and the camera loses 40% of its light

- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Mains-driven lamps pulse at twice the mains frequency. A camera avoids banding by exposing for whole flicker periods: multiples of 10 ms on 50 Hz mains, 8.33 ms on 60 Hz. At 60 fps a 16.7 ms exposure is two periods in one country and 1.67 in the other. The twin's "frame time caps the light" has a second, lower cap in much of the world.

## Current state
- `DellPro7Webcam/backend/app/engine.py` `exposure_limit_s` is `1/fps` (halved for DOL-HDR). Nothing depends on the light source or mains frequency.
- No file in `backend/app/` or DCI-092 mentions flicker or power-line frequency.

## Proposed design
- A setting `antiFlicker: off | 50 | 60`, default off. When on, `exposure = floor(min(wanted, limit) / period) * period`, at least one period; if the wanted exposure is under one period, the state says banding cannot be avoided.
- Computed with the current constants at 100 lux on the face:

| Mode | Off | 50 Hz |
|---|---|---|
| 2160p60 | 16.67 ms, SNR 11.7 | 10 ms, SNR 9.0 |
| 2160p30 | 33.3 ms, SNR 16.7 | 30 ms, SNR 15.8 |

- The lux needed for SNR 20 in 2160p60 moves from about 286 to about 477, so the sunset call starts below it.
- The `lamp-on` answer changes: at 215 lux the 2160p60 SNR is about 13 at 50 Hz, no longer above 15.
- At 60 Hz, 2160p60 loses nothing.
- Scenarios `sunset-50hz` and `lamp-on-50hz`; a fifth curve on the SNR chart; a picker in the custom-call form and as a lab control.
- Daylight does not flicker. The scenarios state that the setting is on for the whole call, as a camera setting is.

## Implementation steps
1. Read Dell Peripheral Manager or Display and Peripheral Manager documentation for this camera's anti-flicker options and default.
2. Add `flicker_period_s` and the floor to `expose`, default none.
3. Two scenarios, prose, chart line, picker.
4. Recheck the lab's reference answer with the setting at both values.

## Acceptance criteria
- With the setting off, every existing digest is unchanged.
- With it on, `exposure` is an integer multiple of the period or the state is marked banding.
- Electrons scale as exposure; the 100-lux rows above reproduce.
- At 60 Hz the 2160p60 and 2160p30 traces equal the off traces wherever the exposure is at the frame time.
- SNR with anti-flicker is never higher than without.

## Sources to confirm
- The product's setting and whether auto exposure can detect mains frequency itself.
- Sensor constants and room lux are estimates, so thresholds move with them; the 10/16.7 ratio does not.

## Risks
- Flicker depth varies by lamp; good LED drivers barely flicker. Say the loss is the price of the setting, needed or not.
- Raw gain compensation keeps brightness, so the reader sees noise rather than darkness; make that explicit.
