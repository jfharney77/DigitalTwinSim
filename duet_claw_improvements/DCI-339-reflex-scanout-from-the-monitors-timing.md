# DCI-339 Derive NvidiaReflex's scanout from the monitor instead of a fixed 2 ms: on a variable-refresh display the frame is drawn at the panel's top speed whatever the frame rate, so the twin's 100 fps game reaches mid-screen in 3.24 ms on a 144 Hz panel, 1.85 ms at 240 Hz and 1.33 ms on the AW2525HM's 320 Hz DisplayPort mode, a 1.9 ms spread against the 16.5 ms Reflex saves (estimates from standard timing)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

`NvidiaReflex/backend/app/engine.py` sets `SCANOUT_MS = 2.0`, "about half
of a 4.17 ms refresh, rounded", for a 240 Hz variable-refresh monitor.
Replace the constant with a monitor choice whose scanout comes from its
video timing through `twinkit/displaytiming.py` (written in DCI-337):

```
scanout_to_mid_ms = (v_active / 2) · line_time
line_time         = 1 / (v_total · max_refresh_hz)
```

The point the twin can then make: **under variable refresh the panel
waits for the frame, but once the frame arrives it is drawn at the
panel's maximum line rate.** A 100 fps game (the twin's 10 ms GPU frame)
on a 320 Hz monitor still has its frame drawn in 2.66 ms, not 10 ms. So a
faster monitor shortens click-to-photon even when the game never reaches
its refresh rate, but by about a millisecond or two, not by the frame
time.

## Numbers (estimates, 1920 × 1080, CVT-RB v2 blanking unless noted)

| Monitor setting | V total | Line time | To mid-screen | Click-to-photon, Reflex on | Change from today |
|---|---|---|---|---|---|
| today's constant | — | — | 2.00 ms | 23.5 ms | — |
| 144 Hz | 1,157 | 6.00 µs | 3.241 ms | 24.74 ms | +1.24 ms |
| 240 Hz | 1,215 | 3.43 µs | 1.852 ms | 23.35 ms | −0.15 ms |
| AW2525HM over HDMI, 255 Hz (tightest TMDS fit) | 1,176 | 3.33 µs | 1.801 ms | 23.30 ms | −0.20 ms |
| AW2525HM over DisplayPort, 320 Hz | 1,267 | 2.47 µs | 1.332 ms | 22.83 ms | −0.67 ms |

Click-to-photon here is the twin's own Reflex-on total (23.5 ms) with only
the scanout stage changed; the off-mode total (40 ms) moves by the same
amounts. Going from 144 Hz to 320 Hz saves 1.9 ms; turning Reflex on
saves 16.5 ms. That comparison is the lesson.

## Motivation

Players buy high-refresh monitors for latency, and the suite has the
pieces to say how much they get: Reflex's click-to-photon ledger,
G-SYNC's variable refresh (whose engine already takes "a scan" to last one
ceiling period) and, with DCI-337, a real monitor's timing. Today the
Reflex ledger cannot show the effect at all because scanout is a constant.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `NvidiaReflex/backend/app/engine.py`: `SCANOUT_MS = 2.0`,
  `DISPLAY_MS = 1.5`, used in `ledger()` (`spans["scanout"]`,
  `spans["photons"]`) and `aim_age_with_frame_warp()`.
- `NvidiaReflex/backend/tests/test_engine.py` imports `SCANOUT_MS` and pins
  spans such as `"scanout": (22.0, 38.5)`.
- `README.md` row 8: "to mid-screen on a 240 Hz variable-refresh
  monitor | 2 / 2".
- `NvidiaGSync/backend/app/engine.py` models when a scan starts, with
  `SCAN_TICKS` from the ceiling rate and "no separate blanking interval";
  it does not feed Reflex.
- DCI-180 (frame-time jitter) and DCI-211 (a two-lane timeline in
  `ClickCounters`) touch the Reflex ledger but keep scanout fixed.

## Proposed design

- `NvidiaReflex/backend/app/monitors.py`: four `Monitor` entries (the
  table's rows), each a `displaytiming.Timing` plus a label and a source
  note. The default is `240 Hz` with its timing, so the default trace
  changes by 0.148 ms in the scanout span.
- Choose between two ways to keep goldens stable, in this order:
  1. Keep `SCANOUT_MS = 2.0` as the default and add the monitor as an
     optional query (`GET /api/clicks?monitor=aw2525hm-dp`), so every
     existing golden is unchanged and the new rows are new tests; or
  2. if John prefers the honest default, switch the default to the
     derived 1.852 ms and regenerate goldens with a regression note.
  The spec recommends option 1 first.
- `ledger(..., scanout_ms=...)` takes the value; `aim_age_with_frame_warp`
  likewise.
- `LevelControl`-aware text: the beginner line says "the screen is drawn
  top to bottom at the monitor's top speed, even when the game is slower";
  the expert line gives the line time and `v_total`.
- `ClickControls` gains a monitor selector; `PipelineView`'s scanout box
  shows the derived milliseconds in its label.
- Photons (`DISPLAY_MS`) stays as is in this item; DCI-313 owns panel
  response.

## Implementation steps

1. Land DCI-337's `twinkit/displaytiming.py` (or write it here if this item
   goes first; the module and its tests are the same).
2. Add `monitors.py` with the four timings and a test pinning each
   mid-screen value within 0.001 ms.
3. Thread `scanout_ms` through `ledger()` and the endpoints behind the
   optional query; add tests that the default output is byte-identical
   and that the 320 Hz total is 0.668 ms below the default.
4. Add the property test: for any monitor, scanout to mid-screen is
   independent of the frame rate while the frame rate is under the
   ceiling (the variable-refresh claim), and equals half the active scan.
5. Selector in `ClickControls`, label in `PipelineView`, README row 8
   updated to describe the derivation.

## Acceptance criteria

- Default trace and golden unchanged (option 1).
- With `monitor=aw2525hm-dp` the scanout span is 1.332 ms and the
  Reflex-on total 22.83 ms; with `monitor=144` they are 3.241 ms and
  24.74 ms.
- The README states both savings side by side (1.9 ms from the monitor,
  16.5 ms from Reflex) as estimates.

## Effort estimate

M (about 4 hours once DCI-337's module exists; add 1.5 hours if this
item writes it): one data module, one parameter threaded through two
functions, tests and a selector.

## Risks

- Some monitors scan below their maximum line rate in variable refresh
  mode or add processing delay; the twin says the derived figure is the
  timing's floor, not a measurement.
- Mid-screen is a convention; the twin's README already measures to it,
  and the item keeps it.

## Status history

- 2026-12-15: Proposed (catalog run, 12:00 ET slot). Timing figures
  computed in a scratch script from CVT-RB v2 and the HDMI TMDS ceiling;
  totals from the twin's own 23.5 ms.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
