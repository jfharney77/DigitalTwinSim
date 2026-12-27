# DCI-095 Draw the battery truth gap on PhysicsRackPower's UpsPanel: the faded pack inside its nameplate outline, and the front panel's countdown that runs 1.31 minutes per minute

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsRackPower's hero instrument is the battery truth gap: the UPS front
panel predicts runtime from nameplate watt-hours until a self-test measures
the fade, while the engine discharges the faded pack. `UpsPanel` shows it
as two numbers side by side and a warning line ("The panel overpromises by
24%"). Nothing is drawn.

This item adds two small drawings to `UpsPanel`:

1. **The pack.** A battery outline sized to nameplate Wh, a solid inner
   block for the true (faded) capacity, and a fill level for the charge
   remaining. The empty band between the inner block and the outline is
   the capacity the front panel believes in and the pack no longer has.
2. **The countdown.** Minutes-left against minutes into the outage, with two
   lines: the honest one falls one minute per minute; the front panel's
   starts higher and falls faster, because it scales its belief by the
   same charge fraction. Both reach zero at the same moment, the moment the
   rack goes dark. A dot rides each line at the playback cursor.

Both drawings come from fields already in `SimState`, `Summary` and the
config. No engine change.

## Motivation

Running the `old-batteries` guided scenario on `add-ai-factory-twins` at
`8a5be8a` (500 Wh VRLA, four years, 25 °C, 2,000 W, utility fails at
t = 60 s):

| Outage elapsed | Panel predicts | Actual | Wh left | Charge |
|---|---|---|---|---|
| 0 s | 13.9 min | 10.6 min | 379.4 | 99.8 % |
| 2 min | 11.3 min | 8.6 min | 307.7 | 81.0 % |
| 5 min | 7.3 min | 5.6 min | 200.2 | 52.7 % |
| 10.6 min (rack dark at t = 696 s) | 0 | 0 | 0.1 | 0 % |

The panel's minutes-left falls 13.9 / 10.6 = 1.31 minutes per real minute.
That is the lesson in one picture: the panel is not wrong about how full
the pack is, it is wrong about how big the pack is, so its countdown runs
fast. Today a reader has to divide two numbers to see it, and the numbers
change every tick.

The pack glyph makes the fade a size. At 0.76 capacity the empty band is a
quarter of the outline; after `self-test-truth`'s self-test the panel's
belief shrinks onto the inner block and the gap disappears (that scenario
reads 10.5 and 10.5).

## Current state

- `PhysicsRackPower/frontend/src/components/UpsPanel.tsx` (141 lines):
  text stats (charge % and Wh), the `runtime-pair` boxes ("predicted (front
  panel)", "actual (faded battery)"), the overpromise warning when the gap
  exceeds 2 %, explain cards for `runtime`, `fade` and `wall-power`, and
  three buttons.
- `SimState`: `charge_pct` (of true capacity), `battery_wh_remaining`,
  `predicted_runtime_min`, `actual_runtime_min`, `self_tested`,
  `on_battery`, `utility_on`, `rack_powered`, `pdu_input_w`.
- `Summary.battery_capacity_fraction`; `RackConfig.ups_nameplate_wh` is in
  the app's config state.
- The engine's runtimes are capped at 9,999 min with no load; `fmtMin`
  already handles that and the dead pack.
- DCI-093 proposes replacing the linear runtime with a battery model. This
  drawing does not depend on it; if DCI-093 lands, the honest line simply
  bends (falling faster than one minute per minute near the end), which
  the drawing shows without change.

## Proposed design

### Data

A pure helper, `PhysicsRackPower/frontend/src/upsGlyph.ts`:

```ts
function packGeometry(nameplateWh: number, capacityFraction: number,
                      chargePct: number, selfTested: boolean)
  -> { outlineW: number; trueW: number; fillW: number; believedW: number }

function countdown(trace: SimState[], cursor: number)
  -> { outageStart: number | null;
       actual: [number, number][];      // (minutes into outage, minutes left)
       predicted: [number, number][];
       dark: number | null }            // minutes into outage when the rack went dark
```

`countdown` reads only the trace up to the end (the playback cursor picks
the dot). Points are thinned to one per 10 s for the path. The helper
skips runtimes at the 9,999 cap.

### The pack glyph

A horizontal battery 100 units wide for the largest Wh tier in the
backend's `UPS_WH_TIERS` (500, 1,000, 2,000; mirror the list in
`types.ts` or serve it with the presets), scaled by `nameplateWh` so a 500 Wh pack is visibly smaller
than a 2,000 Wh one. Inside: the true-capacity block (`capacityFraction` of
the outline), filled to `chargePct` of itself in the charge colour; the
band between the block and the outline hatched and labelled "believed,
not there" until `selfTested`, then labelled "measured" with the hatch
removed. Captions: "nameplate 500 Wh", "true 380 Wh", "left 200 Wh".

### The countdown

A 0-to-max minutes square chart under the runtime boxes. Axes: minutes into
the outage (x) and minutes left (y). The actual line from (0, 10.6) to
(10.6, 0); the panel's line from (0, 13.9) to (10.6, 0); the 45° slope as a
faint guide labelled "1 min per min"; a dot on each line at the cursor;
a caption "panel's clock runs 1.31× fast". Before an outage the chart shows
the two starting values as ticks on the y axis. After a self-test the two
lines coincide.

### Accessibility and contrast

Both drawings carry `<title>` text with the numbers. Fills pass the
DCI-035 contrast check against the panel's background; add `UpsPanel` to
`e2e/svg_contrast.json`.

## Implementation steps

1. Write `upsGlyph.ts` with Vitest cases (add Vitest to this app's dev
   dependencies if missing): pack geometry at 500 Wh / 0.76 / 52.7 %; the
   `old-batteries` countdown (starts 13.9 and 10.6, ratio 1.31, both zero
   at 10.6 min, dark at 10.6); `self-test-truth` lines coincide; a trace
   with no outage returns `outageStart: null`.
2. Draw the pack glyph above the runtime boxes.
3. Draw the countdown chart below them; wire the cursor dot.
4. Keep the existing text stats and warning; shorten the warning to "the
   panel's clock runs 31 % fast" when the chart is shown, so the number and
   the picture say the same thing.
5. Contrast check and the e2e list entry.

## Acceptance criteria

- On `old-batteries` at 5 minutes into the outage, the glyph shows a 500 Wh
  outline, a 380 Wh true block filled to 52.7 %, and the hatched band; the
  countdown dots sit at 7.3 and 5.6 minutes left.
- Both lines reach zero at 10.6 minutes into the outage, where the rack goes
  dark.
- On `self-test-truth`, after the self-test the hatch is gone and the lines
  coincide.
- With the utility on and no outage yet, the chart shows only the two
  starting ticks.
- The `chemistry-choice` lithium pack shows a smaller band (capacity 0.92)
  and a ratio of 1.09 (13.9 / 12.8).

## Effort estimate with reasoning

M (about 3 to 4 hours). Two small SVGs in one existing panel, one pure
helper with four tests, and the contrast entry. No backend change; the
only care needed is reading the outage start and the dark tick from the
trace robustly.

## Risks

- The countdown's straight lines are a property of the linear runtime
  model. If DCI-093 replaces it, the honest line curves and the "1.31×"
  caption becomes a ratio at the cursor; the helper should compute the
  ratio from the points, not assume a constant.
- A pack with no load has no runtime (9,999 cap); the chart hides then.

## Status history

- 2026-12-06: Proposed. `UpsPanel.tsx`, `engine.py`, `models.py` and
  `presets.py` read on `add-ai-factory-twins` at `8a5be8a`; the table and
  the lithium ratio come from running the `old-batteries`,
  `self-test-truth` and `chemistry-choice` guided scenarios.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/upsGlyph.ts and UpsDrawings.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
