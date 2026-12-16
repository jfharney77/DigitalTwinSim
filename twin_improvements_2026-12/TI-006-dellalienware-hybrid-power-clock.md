# TI-006 DellAlienware: hybrid power has a clock, and the twin's own watts empty the pack far faster than its "about 5% an hour"

- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The hybrid-power step says the battery drains "up to ~5% per hour under sustained load" in every case. The same trace reports the battery's contribution in watts, and those watts give 15% to over 200% an hour. State the rate the step computes and how long it lasts before the 20% floor.

## Current state
- `DellAlienware/backend/app/engine.py`, the `s9-hybrid` step, hard-codes the 5% sentence in `peak_desc` and `peak_novice`.
- Running `simulate` at 80% start and Full Speed: m18 on the 280 W adapter takes 14.2 W from the pack gaming and 77 W at full load; Area-51 18 on 100 W USB-C takes 199 W and 263 W.
- With the profiles' packs (97 and 96 Wh) that is about 15%, 79%, 207% and 274% an hour.
- The drain itself is `pct -= battery_w * 0.03` per step, which is not a time. No state or summary field says how many minutes remain.

## Proposed design
- Pure `hybrid_clock(profile, battery_w, pct)` returning percent per hour and minutes to `HYBRID_FLOOR_PCT`.
- Fields `drainPctPerHour` and `minutesToFloor` on `PowerState` (null when not hybrid) and the same on `Summary`.
- Prose built from those numbers. Examples from 80%: m18, 280 W, full load: 58 Wh over 77 W is about 45 minutes. Area-51 on USB-C 100 W, full load: about 13 minutes.
- UI: a countdown beside the battery bar, and a small table per adapter for the chosen workload.
- After the floor: show the throttled watts the engine already computes when `pct <= 20`, as a second state in the trace only when the pack would reach it inside a stated session length (default 2 hours, illustrative).
- Dell's KB wording about slow drain, if it says so on re-read, is quoted as Dell's and set beside the computed rate.

## Implementation steps
1. Re-read Dell KB 000143915 for any drain-rate statement.
2. Add `hybrid_clock` and the fields; rewrite the two strings from them.
3. Sweep every profile, adapter, mode and workload in a test.
4. Counter and table in the frontend; golden accept with this reason.

## Acceptance criteria
- For every hybrid state, `drainPctPerHour == batteryW / pack_wh * 100` within 0.1.
- No served string contains a fixed drain percentage that disagrees with the state's field.
- `minutesToFloor` is 0 at or below 20% and null when `batteryW` is 0.
- The diagnostics trace digest is unchanged.
- Non-hybrid traces change only by the two new null fields.

## Sources to confirm
- KB 000143915 (hybrid power). The 20% floor, per-mode caps and component watts are the twin's illustrative figures, so the minutes are too.
- 77 W assumes CPU and GPU both at their limits, a synthetic load. Say that games sit lower.

## Risks
- Real firmware lowers GPU power well before the pack empties, so the minutes are a floor on time under this model, not a measurement.
- Voltage sag and usable capacity below the rated Wh are not modelled.
