# DCI-181 Draw the pressure on DellAlienwareArea51's TowerView: one arrow per fan bank as wide as its air, the rear split 80 / 20, a pressure column on the square law up to 16 Pa, outward leak ticks on every seam, and the two other layouts drawn on the map

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

`TowerView` already draws the Area-51's lesson ("every fan blows in") as
text under the map and as arrows at the lit fans and vents. Every arrow has
the same length, set by one number, `flow` (intake as a share of 480 CFM).
The map cannot show which bank carries most of the air, how the air leaves,
how hard the case is pushing, or what happens with the other two fan
layouts the engine already computes. This item draws all four from data the
`/api/airflow` response already carries, with no backend change:

1. **Bank arrows sized by their own air.** One arrow per bank, stroke width
   proportional to that bank's CFM, with the figure beside it. At the
   `peak` step: front 132, bottom 84, top 72 CFM, so the front arrow is
   1.8 times the top one.
2. **The exit split.** Two outward arrows on the rear face, sized the same
   way: rear vent 230 CFM and slot vents 58 CFM at `peak` (the engine's
   80 / 20 split), with a small "= 288 in" check mark when the two sides
   match (they always do).
3. **A pressure column on the rear face** on a fixed 0 to 16 Pa scale
   (16 Pa is the as-built layout at full speed), with the step's value
   (1.0 Pa idle, 5.8 Pa peak, 10.2 Pa soak) and a small square-law
   sparkline, p = (Q / 120)², with a dot riding it. The constant 120 is
   the vent constant implied by the engine's own numbers (480 CFM →
   16.0 Pa).
4. **Seam leak ticks.** Short ticks along the panel seams pointing outward
   while `pressurePa > 0`, so "a case above room pressure leaks outward"
   becomes a picture, and `unfilteredIntakeCfm = 0` has a visible reason.
5. **Layout chips on the map.** Three chips from `layouts` (`as-built`,
   `add-rear-fan`, `flipped`). Picking one redraws the arrows at that
   layout's full-speed balance: `add-rear-fan` adds one 55 CFM outward
   arrow at the rear and shrinks the passive exit to 425 CFM (pressure
   12.5 Pa, still positive); `flipped` turns the top and bottom arrows
   round (260 CFM out against 220 in), drops the column below zero
   (-0.1 Pa) and turns the seam ticks inward in the error colour, labelled
   "40 CFM unfiltered". The trace keeps playing the as-built case; the
   chips are a what-if view at full speed only, and say so.

## Motivation

- The twin's two hero counters are zero, and a zero is hard to see. The
  seam ticks and the pressure column show *why* `unfilteredIntakeCfm` is
  zero, and the `flipped` chip shows the same seams letting dirty air in.
- The layouts table in `AirflowCounters` is the twin's strongest contrast
  and sits under the map as numbers; drawing it where the air moves is the
  point of a map view.
- DellAlienwareArea51 has had no catalog item of its own (it appears only
  in DCI-100's list).

## Current state

On `add-ai-factory-twins` (head `5a22ed8`):

- `DellAlienwareArea51/frontend/src/components/TowerView.tsx` (242 lines):
  data-driven regions, `flow?: number` drawn by `airArrows()`, every arrow
  `len = 2.5 + 6 * share`, one stroke width 0.45, direction from region
  kind and position. Captions "FRONT, TOP, BOTTOM — every fan blows in" and
  "REAR — no fan; pressure pushes the air out".
- `App.tsx` passes `flow={state.intakeCfm / FULL_SPEED_CFM}` and a
  `FlowLayer` overlay; `po.layouts` is stored as `layoutRows` and shown only
  as a table in `AirflowCounters.tsx` ("The same case, other fan layouts").
- Engine (`backend/app/engine.py`): `FANS` front 2 × 110, bottom 2 × 70,
  top 3 × 40 CFM at full speed; `pressure()`, `vent_split()`, `layouts()`.
  Running the unchanged engine gives, per step: spinup/boot 66/42/36
  (144 in, 115 rear + 29 slot, 1.4 Pa); idle 55/35/30 (120, 1.0 Pa); load
  88/56/48 (192, 2.6 Pa); ramp 110/70/60 (240, 4.0 Pa); peak 132/84/72
  (288, 230 + 58, 5.8 Pa); soak 176/112/96 (384, 307 + 77, 10.2 Pa);
  cooldown as load. Layouts: as-built 480 in / 480 passive out / 16.0 Pa;
  add-rear-fan 480 / 55 fan + 425 passive / 12.5 Pa; flipped 220 in /
  260 out / 40 unfiltered / -0.1 Pa.

## Proposed design

`DellAlienwareArea51/frontend/src/airGlyphs.ts` (pure):

```ts
export function bankArrows(regions, banks: {id: string; cfm: number}[], fullCfm: number): Arrow[]
export function exitArrows(regions, rearCfm: number, slotCfm: number, fanOutCfm: number): Arrow[]
export function pressureColumn(pa: number, maxPa = 16): { h: number; negative: boolean; label: string }
export function squareLaw(k = 120, points = 24): [number, number][]      // (cfm, Pa)
export function seamTicks(regions, pa: number, unfilteredCfm: number): Tick[]
export function layoutBalance(row: LayoutRow): { banks; rear; slot; fanOut; pa; unfiltered }
```

- Stroke width = 0.25 + 1.2 × cfm / 220 (220 = the largest bank at full
  speed), so widths compare across steps and layouts.
- `TowerView` gains optional `banks`, `exits`, `pressurePa`,
  `unfilteredCfm` and `layout` props. With none passed it draws today's
  SVG unchanged (a snapshot test). `App` passes the step's figures, or the
  picked layout's full-speed figures.
- The column and sparkline sit in the rear band, outside every region (the
  anatomy test that keeps the rear band free of fans still passes because
  these are overlay glyphs, not regions).
- Colours: arrows in `--accent`, inward seam ticks and a negative column in
  the error colour; the shared palette, no new hex values.

## Implementation steps

1. Write `airGlyphs.ts` with Vitest cases: at `peak`, widths order
   front > bottom > top and rear > slot; exit sum equals intake on every
   step; `pressureColumn(16)` is full height; `layoutBalance(flipped)` has
   `pa < 0` and `unfiltered = 40`; seam ticks point outward for every
   as-built step with air and inward only for `flipped`.
2. Add the props and layers to `TowerView`; keep `airArrows()` as the path
   when the new props are absent.
3. Add the layout chips above the map in `App.tsx`, reusing `layoutRows`;
   label them "At full speed" and reset to the trace on play.
4. Update `e2e/svg_contrast.json` for the new text if DCI-035 has landed.

## Acceptance criteria

- With no new props, `TowerView` renders byte-identical SVG.
- The drawn CFM labels equal the trace's `frontCfm`, `bottomCfm`, `topCfm`,
  `rearVentCfm`, `slotVentCfm` on every step, and the column equals
  `pressurePa`.
- The `flipped` chip shows inward seam ticks and a below-zero column; the
  other two never do.
- Backend tests and golden digest unchanged.

## Effort estimate with reasoning

M (about 4 to 6 hours). Every number is already in the response; the work
is the geometry helper with tests, three overlay layers and the chips.

## Risks

- Every CFM figure is the twin's illustration (the README says so), so the
  arrow widths teach proportions, not measurements; the chips' caption must
  carry that.
- The seam positions are drawn, not modelled leak paths; the copy should
  say ticks mark where a sealed case can still leak, not measured leaks.

## Status history

- 2026-12-10: Proposed (08:00 ET slot). Per-step and per-layout figures
  from running the unchanged engine on `add-ai-factory-twins`.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
