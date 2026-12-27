# DCI-096 Draw each seat's air and headroom on PhysicsCompute's SystemView: the preheat staircase, the rise, and the clock the hottest-looking card is not paying

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-07

## Summary

PhysicsCompute's XE7745 personality teaches positional thermal inequality:
eight identical 600 W cards, and the ones further down the airstream
breathe air the earlier cards have warmed, so they throttle first.
`SystemView` paints each card by its die temperature and nothing else. In
the `positional` guided scenario that picture points the wrong way: once
seats 7 and 8 throttle, they *cool down* and paint cooler than seat 6, so
the reader sees seat 6 as the worst seat when seats 7 and 8 are the ones
losing clock. This item draws, inside each GPU region, the three numbers
that make the lesson: the air the seat breathes (inlet plus its preheat),
the card's rise above that air, and the headroom left to the 90 °C throttle
line, which turns into a clock notch when it runs out.

## Motivation

The README states the XE7745 lesson as "per-slot inlet preheat means the
worst seat throttles first". The map should show the cause (preheat) and
the price (clock), not only the symptom (temperature), because the symptom
is non-monotone once the throttle engages. A reader who only sees colour
will conclude the wrong card is in trouble.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsCompute/frontend/src/components/SystemView.tsx` paints every
  region with `tempColor(state.regionTemps[id])` on a fixed 15 to 105 °C
  ramp, prints the temperature as a label, and draws three animated flow
  lines across the box when the fans spin. Nothing per seat beyond the
  colour and the number.
- `PhysicsCompute/backend/app/engine.py` (air branch, around line 474):
  each position `p` gets `preheat = p * positional_preheat_c` on the
  XE7745 (1.1 °C per slot, an estimate), and
  `t_ss = inlet + preheat + per_gpu * gpu_r_th_pcie / cool`. The seat
  inlet is never emitted; `SimState` carries `region_temps`,
  `clock_by_position`, `gpu_temp_hot_c`, `gpu_temp_cool_c` and
  `pace_setter_position`.
- The throttle line is `gpu_throttle_c` = 90 °C in `constants.py`; the
  clamp steps down 0.10 per tick above it and recovers 0.05 per tick
  below 86 °C.
- `PhysicsCompute/backend/app/anatomy.py` lays the eight cards out as two
  rows of four (`x = 42 + (i % 4) * 12`, `y = 3 if i < 4 else 29`) and
  describes `i % 4 == 0` seats (GPU 1 and GPU 5) as "an early seat in the
  airstream — coolest air, last to throttle". The engine's preheat runs
  over all eight positions in order, so GPU 5 gets +4.4 °C and is the
  fifth coolest card, not one of the coolest. The map's description and
  the engine disagree today (see Risks).

Running the `positional` guided scenario (XE7745, 8 × 600 W, 30 °C inlet,
900 s) gives, at t = 300 s and unchanged to the end:

| Seat | Inlet + preheat (°C) | Die (°C) | Headroom to 90 °C | Clock |
|---|---|---|---|---|
| GPU 1 | 30.0 | 84.0 | 6.0 | 1.000 |
| GPU 2 | 31.1 | 85.1 | 4.9 | 1.000 |
| GPU 3 | 32.2 | 86.2 | 3.8 | 1.000 |
| GPU 4 | 33.3 | 87.3 | 2.7 | 1.000 |
| GPU 5 | 34.4 | 88.4 | 1.6 | 1.000 |
| GPU 6 | 35.5 | 89.5 | 0.5 | 1.000 |
| GPU 7 | 36.6 | 87.9 | (clamped) | 0.980 |
| GPU 8 | 37.7 | 86.3 | (clamped) | 0.959 |

Fans are at 100 % from the first minute on; the log reads "GPU throttling engaged — 1 of
8 positions" at 18 s and "2 of 8" at 26 s. The colour map shows GPU 6 as
the hottest card.

## Proposed design

1. **Engine fields (no physics change).** Add to PhysicsCompute's
   `SimState`, camelCase in `types.ts`:
   - `seat_inlet_c: list[float]` — per position, the air the card sees:
     `inlet + preheat` on air builds (XE7745 per slot, XE9680 one shared
     value), and the local coolant temperature on the liquid rack.
   - `seat_headroom_c: list[float]` — `gpu_throttle_c − t_gpu[p]`, which
     can go negative.
   Both are values the engine already computes as locals; the trace's
   other fields and the golden digests of existing fields do not move
   (the digest file gains the two keys).
2. **Layout helper.** `PhysicsCompute/frontend/src/seatGlyphs.ts`, pure:
   `seatGlyphs(state, regions) -> SeatGlyph[]` giving, per GPU region, a
   preheat bar (0 to 10 °C mapped to the bottom 30 % of the region), a
   rise bar from seat inlet to die temperature on the same scale as the
   colour ramp, a headroom bracket, and a clock notch `1 − clock` when the
   seat is clamped.
3. **Drawing in `SystemView`.** For the XE7745 only (the HGX board is one
   region; the rack already draws coolant risers):
   - a thin bar at the foot of each card, its height the seat's preheat,
     labelled `+4.4°` at Explain level and above;
   - a vertical rise line from that bar to a tick at the die temperature,
     and a dashed line at 90 °C across all eight cards so the staircase
     meets the limit visibly;
   - the headroom as a number above the tick (`1.6° left`), replaced by a
     notch cut from the card's top edge, `−4 % clock`, when the clamp is
     below 1;
   - a small chevron chain over the cards in engine order (GPU 1 → 8), so
     the reader can see which card warms which.
   Labels use `inkFor()` as the existing labels do, so DCI-035's contrast
   check keeps passing.
4. **Accessible text.** The map's `useAccessibleMap` region description
   gains "breathes 34.4 °C air, 1.6 °C below the throttle line" (or "is
   throttled to 96 % clock"), generated from the same helper.

## Implementation steps

1. Emit `seat_inlet_c` and `seat_headroom_c` in `engine.py` for all three
   products; add them to `models.py` and `types.ts`; extend the golden
   digest file.
2. Test: on every tick, `seat_inlet_c[p] == inlet + p × 1.1` (XE7745 air),
   and `seat_headroom_c[p] == 90 − t_gpu[p]` to rounding.
3. Write `seatGlyphs.ts` with Vitest cases on the four `positional` frames
   at t = 18, 26, 60 and 300 s (first throttle, second throttle,
   transition, settled).
4. Draw the bars, ticks, notch and chevrons in `SystemView.tsx`; add the
   accessible description.
5. Resolve the GPU 5 description with John (Risks), then update either
   `anatomy.py` text or the engine's preheat order in its own commit.
6. Screenshot the `positional` scenario at t = 300 s for the PR.

## Acceptance criteria

- On the `positional` scenario at t = 300 s, the drawing shows a preheat
  staircase rising 1.1 °C per seat from GPU 1 to GPU 8, headroom labels
  6.0, 4.9, 3.8, 2.7, 1.6 and 0.5 °C on GPUs 1 to 6, and clock notches of
  2 % and 4 % on GPUs 7 and 8.
- A reader can tell from the map alone that GPUs 7 and 8 are paying and
  GPU 6 is not, although GPU 6 paints hottest.
- No change to any existing trace field; the two new fields are pinned.
- The SVG contrast check passes for the new labels.
- XE9680 and the XE9712 rack render exactly as before.

## Effort estimate with reasoning

M, about 4 to 6 hours: two engine fields that already exist as locals, one
pure layout helper with four cases, and drawing inside eight existing
rectangles. No physics, no new scenario. The GPU 5 question is a
conversation, not work.

## Risks

- The anatomy text says GPU 1 and GPU 5 are both early seats (the two-row
  drawing suggests two parallel lanes), while the engine preheats all
  eight in sequence. The drawing will show the engine's sequence, which
  makes the contradiction visible. Two fixes, each small: change the text
  to match the engine, or change the engine to preheat by column
  (`(p % 4) × Δ`), which changes the trace, the golden digests and the
  `positional` lab's answers. Ask John which model the XE7745 lesson
  should teach; neither is sourced to Dell.
- 1.1 °C per slot is an estimate. The drawing must label the staircase as
  the model's assumption, not a Dell figure.
- Eight small labels in 10 × 20 unit regions can crowd; hide the headroom
  numbers below Explain level and keep only bars and notches.

## Status history

- 2026-12-07: Proposed. `SystemView.tsx`, `anatomy.py`, `engine.py`,
  `constants.py` and `types.ts` read on `add-ai-factory-twins` at
  `8a5be8a`; the table comes from running the `positional` guided scenario
  with the twin's own engine. The GPU 5 description mismatch was found
  while reading the anatomy against the engine.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/seatGlyphs.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
