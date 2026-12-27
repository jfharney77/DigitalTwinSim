# DCI-236 Draw the temperature staircase beside DellPowerEdgeXR9700's BoxView: ambient, sun, loop, cold plate and silicon as stacked steps against the 95 °C line, so the cold morning's tall loop step (the pump slowed on purpose, 85 K) and the hot afternoon's 2.3 K of headroom are both visible at a glance

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

DellPowerEdgeXR9700's lesson is that the sealed box's only heat sink is
the weather, so the hottest rated afternoon is the step with the least
margin. The engine already computes that margin from a chain of
temperatures (ambient, plus the sun's rise, plus the outer exchanger's
rise, plus the cold plate's rise, equals silicon), but `BoxView` only
lights regions, and the counters print `coolantC`, `siliconC` and
`headroomC` as separate numbers. This item draws the chain: a vertical
staircase in a strip beside the box, one step per thermal stage, topped
by a dashed 95 °C line, with the gap between the top step and the line
filled as headroom.

The engine's own constants give these staircases (worked by hand from
`engine.py` on `add-ai-factory-twins` `5f368ec`; the step's own
`coolantC`, `siliconC` and `headroomC` match the published copy):

| Step | Ambient | Sun | Loop (sink → coolant) | Plate (coolant → silicon) | Silicon | Headroom | Pump |
|---|---|---|---|---|---|---|---|
| boot, −40 °C | −40 | 0 | 85.0 K | 8.8 K | 53.8 | 41.2 | 10 % |
| onair, −40 °C | −40 | 0 | 85.0 K | 13.6 K | 58.6 | 36.4 | 16 % |
| load, 20 °C | 20 | 0 | 25.0 K | 19.2 K | 64.2 | 30.8 | 77 % |
| hotday, 46 °C + sun | 46 | 8 K | 19.5 K | 19.2 K | 92.7 | 2.3 | 100 % |
| evening, 30 °C | 30 | 0 | 19.5 K | 19.2 K | 68.7 | 26.3 | 100 % |

The picture says two things the numbers don't. On the cold morning the
loop step is the tallest thing on the page because the pump control
slows the pump to hold the coolant at 45 °C, so the "resistance" is
chosen, not suffered. On the hot afternoon the loop step is at its
smallest possible size (pump at 100 %) and the sun's 8 K is what eats
the margin.

## Motivation

- The twin's README says the margin "is computed, not asserted". A
  staircase shows the computation, step by step, in the same order the
  engine adds it up.
- The cold-morning case is the twin's least intuitive point: coolant at
  45 °C when the air is −40 °C. A tall loop step labelled "pump 10 %"
  explains it without words.
- DCI-188 will replace the fixed 8 K solar rise with a shell energy
  balance. The staircase is where that change becomes visible, so it
  should exist first and read the value from the state, not from a
  constant.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeXR9700/frontend/src/components/BoxView.tsx`: draws the
  anatomy regions in cross-section with an `overlay` slot and the 4-unit
  strip reserved under the map (`H + 4`); no temperatures drawn.
- `DellPowerEdgeXR9700/backend/app/engine.py`: `loop_point()` returns
  coolant and pump percent; `silicon_c()` adds `soc watts × R_PLATE`;
  constants `SOLAR_RISE_C = 8.0`, `R_SHELL_K_PER_W = 0.05`,
  `R_PLATE_K_PER_W = 0.08`, `SILICON_LIMIT_C = 95.0`.
- `PowerOnState` carries `ambientC`, `sunOnShell`, `coolantC`,
  `siliconC`, `headroomC` and `pumpPercent`, but not the sink temperature
  (ambient plus sun), so the sun's step cannot be drawn without copying a
  constant into TypeScript.
- `PowerOnCounters.tsx` prints the values as numbers.
- With the pump off (standby, preheat) the engine treats board, plate
  and coolant as one lump, so there is no staircase on those steps.

## Proposed design

1. **Backend:** add `sinkC` (ambient plus the sun's rise on that step)
   and `limitC` (95.0) to `PowerOnState`. Pure, from the values
   `loop_point()` already uses. Invariant on every pump-on step:
   `siliconC == sinkC + (coolantC − sinkC) + (siliconC − coolantC)` and
   `headroomC == limitC − siliconC`, both to 0.1 °C. Pump-off steps
   emit the lump temperature as all three and draw as a single block.
2. **`frontend/src/staircase.ts`** (pure): `steps(state)` returns the
   five segments (ambient base, sun, loop, plate, headroom), each with a
   start, a height in kelvin and a kind; `scale(minC, maxC, height)`
   maps −40..100 °C to the strip so every step of the trace shares one
   axis and the staircases can be compared by eye.
3. **BoxView:** a `staircase?: Segment[]` prop draws the strip at the
   map's right edge: one rectangle per segment, coloured by the region
   kind it belongs to (`ambient`, `exchanger`, `coldplate`, `soc`), a
   dashed limit line with "95 °C", the headroom gap hatched, and the pump
   percentage written inside the loop step. The segment for a region is
   highlighted when that region is hovered on the map.
4. **Playback:** the steps tween between states, so stepping from
   `load` to `hotday` shows the sun step appear and the headroom close.

No new colours: kinds come from the shared palette, and labels go
through the SVG contrast check (DCI-035).

## Implementation steps

1. Add `sinkC` and `limitC`, the two invariants, and re-pin the golden
   digest (`python3 scripts/golden.py --accept DellPowerEdgeXR9700`).
2. Write `staircase.ts` with Vitest cases reproducing the five rows of
   the table above (heights to 0.1 K) and the single block on standby.
3. Draw the strip in `BoxView`, pass it from `App.tsx`, and link hover
   between segments and regions.
4. Add a tour caption on `hotday`: "the sun's 8 K is most of what was
   left".

## Acceptance criteria

- On every pump-on step the drawn segment heights sum to `siliconC − ambientC`
  and the headroom gap equals `headroomC`, both read from the state.
- On the −40 °C steps the loop segment is 85.0 K tall and carries the
  pump percentage (10 % and 16 %).
- On `hotday` the headroom gap is 2.3 K and is the smallest gap in the
  trace.
- No temperature constant appears in TypeScript.
- The contrast check passes in light and dark.

## Effort estimate with reasoning

M (about 4 hours): two derived fields with invariants and a golden
re-pin, one small pure layout module with tests, and one drawing layer
in a view that already has an overlay slot.

## Risks

- DCI-188 changes the sun step's height. Reading `sinkC` from the state
  keeps this item correct after it lands; the table above will change,
  so the Vitest cases should read the trace, not hard-code 8 K.
- A shared axis from −40 to 100 °C makes the 2.3 K headroom about 1.6 %
  of the strip's height. Draw the headroom gap with a minimum visible
  height and its value written beside it, so a thin gap stays legible.

## Status history

- 2026-12-12: Proposed (04:00 ET slot). `BoxView.tsx`, `engine.py`
  (`loop_point`, `silicon_c`, the five budgets and the constants) read
  on `add-ai-factory-twins` `5f368ec`; the table is worked from those
  constants. The engine could not be run from a clone because
  `twinkit` is not committed on that branch (see DCI-234).
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
