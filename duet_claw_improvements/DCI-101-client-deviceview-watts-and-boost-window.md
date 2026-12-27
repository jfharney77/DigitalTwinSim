# DCI-101 Draw where the watts come from and go on PhysicsClient's DeviceView: the supply bar that always closes, a watt label on each engine, and the PL2 boost window draining on the CPU

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-07

## Summary

PhysicsClient's README names three mechanics that servers never meet: the
PL2 to PL1 burst-then-fade, the shared thermal budget, and the supply
identity (adapter + battery discharge = system + charge). `DeviceView`, the
twin's map, shows none of them. It paints each zone by temperature, prints
the temperature, and draws three flow lines when the fans spin. This item
draws the three mechanics on the map itself: a supply bar along the bottom
edge that splits the adapter's watts and the battery's watts into the
engines and the charge, a watt figure inside the CPU, GPU and NPU zones, and
a boost-window bar on the CPU that drains over the 28 s PL2 window and
empties at the moment the CPU's watts drop.

## Motivation

The twin's most surprising scenario is the undersized charger: plugged in,
the battery still drains. Today the reader learns that from a counter
(`batteryDischargeW`) and the strip charts, not from the picture of the
laptop. A picture where the battery's band is visibly feeding the GPU while
the charger is connected makes the point in one look. The same is true of
the boost fade: the CPU zone changes colour slowly (its thermal time
constant), so the instant the CPU loses 33 W at the end of the boost window
is invisible on the map. Temperature is the symptom; watts are the cause.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsClient/frontend/src/components/DeviceView.tsx` (226 lines): fills
  every region with `tempColor(state.regionTemps[id])` on a fixed 15 to
  105 °C ramp, prints `temp.toFixed(0)°` in regions at least 12 × 8 units,
  marks the skin zone "AT CAP" within 1 °C of 46 °C, and draws a 30-cell
  legend with the skin cap tick. No watts, no supply, no PL state.
- `PhysicsClient/backend/app/models.py` `SimState` already carries
  `cpu_power_w`, `gpu_power_w`, `npu_power_w`, `base_power_w`,
  `fan_power_w`, `system_power_w`, `ac_input_w`, `battery_discharge_w`,
  `charge_w`, `psu_efficiency` and `pl_state`. It does not carry the time
  left in the boost window.
- `PhysicsClient/backend/app/engine.py`: `boost_left` is a local timer set
  to `pl2_tau_s` (28 s, an estimate in `constants.py`) on a load step and
  decremented while `boosting`; `pl_limit = (pl2 if boosting else pl1)`,
  with `pl2 = 1.6 × pl1` (`pl2_multiplier`, an estimate).
- `packages/twin-ui/src/components/ledgerflow/` holds `LedgerFlow` and its
  pure `layout.ts` (future enhancement 10, built 2026-12-03 for five other
  twins). PhysicsClient does not use it.
- Anatomy region ids are shared across the three devices: `cpu`, `gpu`,
  `npu` (Pro Max Plus only), `battery`, `board`, `skin`, `fan-*`, and `psu`
  on the desktop tower.

Numbers from running the engine's guided scenarios (short script, the
engine unchanged):

| Scenario, time | Charger DC | Battery | System | CPU | GPU | NPU | Base | Fan |
|---|---|---|---|---|---|---|---|---|
| `undersized-charger`, 300 s | 180.0 W (200.0 W in at 0.90) | 75.7 W out | 255.7 W | 65.0 | 163.6 | 0 | 24.0 | 3.1 |
| `undersized-charger`, 600 s (skin-limited) | 180.0 W | 46.7 W out | 226.7 W | 57.2 | 144.0 | 0 | 24.0 | 1.5 |
| `three-engines`, 27 s (pl2-boost) | 0 | 122.0 W out | 122.0 W | 88.0 | 6.9 | 3.0 | 24.0 | 0.1 |
| `three-engines`, 28 s (pl1) | 0 | 89.0 W out | 89.0 W | 55.0 | 6.9 | 3.0 | 24.0 | 0.1 |

In every row `ac_input_w × psu_efficiency + battery_discharge_w ==
system_power_w + charge_w` to 0.1 W, and the battery is at 97.1 % (300 s),
91.0 % (600 s) and 73.5 % (1,800 s) while plugged in.

## Proposed design

Backend (one field):

- Add `boost_left_s: float` to `SimState`, the engine's `boost_left`
  clamped at 0, and `boost_window_s` (the constant, 28) to the response's
  config echo so the frontend never hard-codes it.
- Invariant: `pl_state == "pl2-boost"` implies `boost_left_s > 0`; and on
  the first tick after `boost_left_s` reaches 0 under load, `cpu_power_w`
  falls to at most `pl1 × skin_clamp × cpu_clamp`.

Frontend, a pure helper `PhysicsClient/frontend/src/powerGlyphs.ts`:

- `supplyRows(state)` returns LedgerFlow rows `{from, to, value}`: sources
  `charger` (`ac_input_w × psu_efficiency`) and `battery`
  (`battery_discharge_w`); sinks `cpu`, `gpu`, `npu`, `base`, `fans`,
  `charge` (`charge_w`). It reuses `ledgerflow/layout.ts` for band widths
  and the minimum-width marker, so the drawing obeys the same rules as the
  other ledgers.
- `boostFraction(state, windowS) = boost_left_s / windowS`, in [0, 1].
- `engineLabel(watts)`: "88 W", rounding to whole watts, "—" for an engine
  the device does not have.

Drawing inside `DeviceView` (no new component, no new page):

1. **Supply bar.** A band 3 units high along the map's bottom edge, above
   the legend: the charger's segment on the left, the battery's beside it,
   both on one watt scale (the map width = the device's adapter rating, so
   an undersized charger visibly leaves a gap the battery fills). Thin
   ribbons rise from the bar to the CPU, GPU and NPU zones and to the
   battery zone when `charge_w > 0`. The battery segment is drawn in the
   warning colour whenever it is non-zero while `ac_input_w > 0`, with the
   words "battery helping the charger".
2. **Engine watts.** Each of `cpu`, `gpu`, `npu` gets its watt figure under
   the temperature, in the same `inkFor` contrast colour, so DCI-035's
   check covers it.
3. **Boost window.** Along the CPU zone's top edge, a bar whose length is
   `boostFraction`; it drains during `pl2-boost` and reads "PL2 window" at
   level 1 to 2 and "PL2 → PL1 in 6 s" at level 3 and above. When it
   empties, the CPU watt label shows the step ("88 → 55 W") for the next
   three ticks.
4. **Photo mode.** In `xray = "photo"` the bar and ribbons stay at full
   opacity; the zone fills fade as today.

## Implementation steps

1. Emit `boost_left_s` and the window constant; add the two invariants to
   `tests/test_engine.py` and regenerate the golden digest with a note.
2. Write `powerGlyphs.ts` with Vitest cases: the supply rows of the four
   table rows above sum to `system_power_w + charge_w` on both sides; the
   battery segment is flagged only when plugged in and discharging;
   `boostFraction` is 1 on the load step, 0 at 28 s; an absent NPU yields
   "—".
3. Draw the bar, ribbons, labels and boost bar in `DeviceView`, keeping the
   existing legend and the skin-cap tick.
4. Add `DeviceView` and its new text to `e2e/svg_contrast.json`.
5. Add a tour beat to `undersized-charger` that points at the battery
   segment, and one to `three-engines` that points at the boost bar.

## Acceptance criteria

- On every tick of every guided scenario, the two sides of the supply bar
  have equal length to within half a pixel (the identity, drawn).
- In `undersized-charger` at 300 s the battery segment is about 42 % of the
  charger segment's length (75.7 ÷ 180) and labelled.
- In `three-engines` the boost bar is full at 0 s, empty at 28 s, and the
  CPU label reads "88 → 55 W" at 28 s.
- The desktop tower (no battery) draws a supply bar with one source, the
  PSU, and no battery wording.
- `npm run build` and the contrast check pass; no new trace field other
  than `boost_left_s`.

## Effort estimate with reasoning

M, about 4 to 5 hours. One backend field with two invariants (under an
hour), one pure helper reusing an existing layout module with its tests
(1.5 hours), SVG work inside one existing component (1.5 hours), and the
tour beats and contrast entries (under an hour). No engine physics
changes.

## Risks

- The map is small; four new text items can crowd the zones. Mitigation:
  the watt labels follow the existing size gates (`r.w >= 12 && r.h >= 8`),
  and the ribbons are hidden below the narrowest layout.
- The supply bar's scale is the adapter rating; on the desktop tower that
  is the PSU's rating, which the engine stores differently. Read it from
  the config, not from a constant.
- `pl2_tau_s` and `pl2_multiplier` are estimates; the drawing makes them
  more visible, so the tour beat should say "about 28 s" and link to the
  constant's source line.

## Status history

- 2026-12-07: Proposed. `DeviceView.tsx`, `engine.py`, `models.py` and
  `constants.py` read on `8a5be8a`; the table produced by running three
  guided scenarios through the unchanged engine.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/powerGlyphs.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
