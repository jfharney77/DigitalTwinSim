# DCI-036 Draw PhysicsCDU's heat exchanger as two counterflowing streams

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

In `PhysicsCDU/frontend/src/components/LoopView.tsx` the heat exchanger is a
single rectangle filled with one colour, the mean of its two sides, with the
caption "mean of both sides". That hides the one thing the part exists to
show: two loops flowing past each other in opposite directions, each changing
temperature along the plate, with a small gap at each end. This item splits
the `hx` region into two channels, the rack coolant falling from return to
supply temperature and the facility water rising from supply to return
temperature, each drawn as a gradient on the twin's existing 10 to 90 °C
ramp, with opposing arrows and two bracketed end gaps: the **approach** at
the cold end and the hot-end gap at the other. All four temperatures already
arrive in every `SimState`; no backend change is needed.

## Motivation

- The current fill averages a hot and a cold stream into a colour neither
  stream has. At the default 17 °C facility water and 220 kW, the rack side
  runs from about 58 °C down to 48 °C and the facility side from 17 °C up to
  23 °C (worked below); the mean-colour block reads as one 36 °C object.
- The approach is the number PhysicsCDU's flagship lesson turns on, and
  `approachC` is in the trace, but the map never draws it as a gap between
  two temperatures; it is only a counter.
- The drawing makes the twin's known exchanger defect visible at a glance.
  With today's lumped UA the cold-end gap is about 31 K, nearly 40 % of the map's
  colour range between the two channels' ends. When DCI-018 lands its
  ε-NTU model (about a 3 K approach), the same drawing shows the two
  channels almost touching at the cold end. The visual is useful before and
  after, and it does not depend on DCI-018.
- Distinct from `future_enhancements/11` (moving particles along flow
  paths; built on three other twins, not PhysicsCDU) and `/10` (the Sankey
  ledger, which PhysicsCDU draws as one band). Neither draws temperature
  along a stream.

## Current state

All paths on `add-ai-factory-twins`; `main` has no PhysicsCDU.

- `PhysicsCDU/frontend/src/components/LoopView.tsx` (219 lines): draws each
  `LoopMap` region as a rect filled by `tempColor(state.regionTemps[id])`;
  the `hx` region gets a centred temperature and the extra line "mean of
  both sides". Flow lines are dashed paths, one colour each, animated by
  `flow-slow/mid/fast` classes. The fixed legend runs 10 to 90 °C on a
  colour-blind-safe ramp (`STOPS`).
- `PhysicsCDU/frontend/src/types.ts` `SimState`: `facSupplyC`,
  `facReturnC`, `secSupplyC`, `secReturnC`, `approachC`, `facFlowLpm`,
  `secFlowLpm`, `regionTemps`.
- `PhysicsCDU/backend/app/anatomy.py`: `hx` region at x 28, y 14, w 14,
  h 26 (a tall block between the facility pipes on the left and the coolant
  pipes on the right).
- `PhysicsCDU/backend/app/engine.py`: facility return = supply + a fixed
  design rise (`fac_design_dt_c = 6`); secondary return = supply +
  Q ÷ (ṁ·cp).

### Worked numbers (from the engine's formulas and constants)

Default facility 17 °C, 220 kW, 340 L/min, UA 7 kW/K, PG25 cp 3.8 kJ/(kg·K),
ρ 1.04 kg/L:

- approach = 220 ÷ 7 = 31.4 K, so rack supply 48.4 °C
- ṁ = 340 ÷ 60 × 1.04 = 5.89 kg/s; rack ΔT = 220 ÷ (5.89 × 3.8) = 9.8 K,
  so rack return 58.2 °C
- facility return = 17 + 6 = 23 °C
- cold-end gap 31.4 K, hot-end gap 58.2 − 23 = 35.2 K;
  LMTD = (35.2 − 31.4) ÷ ln(35.2 ÷ 31.4) = 33.3 K, so Q ÷ LMTD = 6.6 kW/K,
  consistent with the lump's UA.
- With DCI-018's 3 K approach: rack 20.0 → 29.8 °C against facility
  17 → 23 °C; gaps 3.0 K and 6.8 K.

## Proposed design

Inside the `hx` region's rect, draw:

1. **Two channels** side by side (facility on the left, rack on the right,
   matching the map's "FACILITY (left) ↔ RACK (right)" caption), each a
   rounded rect filled with an SVG `linearGradient` running vertically:
   - facility channel: bottom `tempColor(facSupplyC)` → top
     `tempColor(facReturnC)`, arrow pointing up;
   - rack channel: top `tempColor(secReturnC)` → bottom
     `tempColor(secSupplyC)`, arrow pointing down.
   Gradient ids are unique per map instance (React `useId`) so two maps on
   one page (compare mode) do not share gradients.
2. **Plate lines** between the channels, three thin strokes, so the block
   still reads as one exchanger.
3. **End-gap brackets**: at the bottom (cold end) a bracket between the two
   channels labelled `approach 31.4 K` from `approachC`; at the top
   `hot end 35.2 K` from `secReturnC − facReturnC`. Labels use the map's
   existing font sizing and fall back to a hover-only `<title>` below the
   size where `LoopView` already drops labels.
4. **Terminal readouts** at the four channel ends (small, 1.2 units),
   replacing the single centred mean and the "mean of both sides" caption.
5. **A cross warning**: if `facReturnC > secReturnC` or
   `facSupplyC > secSupplyC` (a temperature cross, physically impossible in
   a counterflow exchanger without an error elsewhere), outline the region
   in the map's existing red and set the region's accessible description to
   say so. Today's model never produces one; the check guards future models.

Selection, the pinned detail card, keyboard focus (`useAccessibleMap`) and
the region's click behaviour stay exactly as they are; the new elements are
`pointer-events: none` children of the existing region group. Dead-pump and
absent states keep the muted fill.

A small pure helper, `hxStreams(state)` in a new
`PhysicsCDU/frontend/src/hx.ts`, returns the four ends, the two gaps and the
cross flag, so the drawing has no arithmetic inline and the helper can be
unit-tested once the shared frontend test setup exists
(`future_enhancements/39`).

## Implementation steps

1. Write `hx.ts` (`hxStreams`), with the worked numbers above as its
   examples in a doc comment.
2. In `LoopView.tsx`, branch on `r.kind === "hx"` to render the channel
   group instead of the flat fill; remove the "mean of both sides" text.
3. Add the gradient defs with `useId`, the arrows, brackets and readouts.
4. Update the `hx` region's description in `anatomy.py` from "Its
   conductance (UA) sets the approach temperature" to name the two end gaps
   the map now draws (copy only; no engine change).
5. Check light and dark themes (the Visual set's dark mode) and the
   accessible-map behaviour; refresh the twin's poster or thumbnail if the
   repo generates one for PhysicsCDU.

## Acceptance criteria

- At the default preset the facility channel visibly runs blue at the
  bottom to a slightly warmer blue at the top, and the rack channel runs
  warmer at the top than the bottom; the cold-end bracket reads the same
  value as the `approachC` counter to one decimal.
- Both gaps update every step; with a pump failed the rack channel's
  gradient steepens (higher rack ΔT), matching `secReturnC − secSupplyC`.
- No "mean of both sides" text remains; the hx region keeps its click,
  focus and screen-reader behaviour.
- Two LoopViews on one page render independent gradients.
- The frontend build, `tools/check_twins.py` and the PhysicsCDU smoke route
  pass; no backend file other than the one description string changes.

## Effort estimate

M (2 to 6 hours): one helper, one component branch, gradient and label
layout inside a 14 × 26 region, and a check in both themes.

## Risks

- The region is narrow; two channels plus brackets can crowd at small
  widths. Keep the readouts optional below the existing label threshold.
- If DCI-018 changes the facility side's flow law (no longer a fixed 6 K
  rise), the drawing still works because it reads the trace, but the
  worked numbers in the doc comment must be refreshed.

## Status history

- 2026-12-05: Proposed. Checked `LoopView.tsx`, `types.ts`, the `hx`
  region in `anatomy.py`, the engine's temperature formulas,
  `future_enhancements/10` and `/11`, and DCI-018 (which changes the model,
  not the drawing).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsCDU/frontend/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Flow directions are the reverse of the spec's picture, to match the existing pipes.
