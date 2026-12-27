# DCI-296 Draw Dell's verdict on DellPowerEdgeR6725's ServerView: an inlet ruler on the front edge with the room's class and the cell's ceiling, each processor tagged by its watts against the store's 240 W heat-sink line, the fan wall tinted by the fan tier the cell names, and the cold-plate path drawn as "needed" when the cell says Require DLC

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

The R6725 twin's whole answer is one cell of Dell's thermal tables:
a fan tier and an inlet ceiling, "Require DLC", "Not supported" or "No
matrix row". Today that answer lives only as words in `CoolingCounters`
("HPR Silver fan · max 30 °C"). The block map beside it, `ServerView`,
draws the same chassis whatever the cell says, except for dimming the
coolant tubes of an air build.

This item puts the verdict on the map, using only values the order already
carries, so the reader sees in one look why an order passes or fails:

1. **Inlet ruler** along the front edge: 5 to 45 °C, the order's ASHRAE
   class drawn as a band (A2 10 to 35, A3 5 to 40, A4 5 to 45, from Tables
   27 to 29), and the cell's own ceiling as a tick. Where the cell's
   ceiling is below the class top (the manual's `**` mark, 30 °C), the gap
   between them is hatched and labeled "the room must stay under 30 °C".
2. **Watt tags on the two processors**: a small bar on each CPU region,
   filled to the processor's TDP on a 0 to 500 W scale, with a tick at the
   store's 240 W heat-sink line (`STORE_HEATSINK_LINE_WATTS`). The default
   9755 at 500 W shows its bar running 260 W past the tick.
3. **Fan wall tint**: the four cooling regions take the fan tier the cell
   names (Standard, HPR Silver, HPR Platinum) as three steps of one hue,
   labeled once.
4. **"Needed" coolant path**: when the cell says Require DLC and the order
   is air, the coolant path that `liquid` draws today is drawn dashed in the
   warning colour with the label "Dell's table requires liquid here",
   instead of being hidden.

The default order (9755, 10 x 2.5-inch, A2) is a "D" cell in Table 37, so
the first frame a reader sees would show the dashed liquid path and a 500 W
bar twice past the heat-sink line.

## Motivation

- The R6725 is the suite's cleanest "the table decides" twin, and the
  table's answer is invisible on the picture. Every other server twin with
  a verdict (DCI-071, DCI-076) draws its consequence on the chassis.
- The `**` cells are the easiest to misread: "HPR Silver fan" sounds like a
  pass, but it is a pass only in a room under 30 °C. The ruler makes the
  five degrees visible.
- No item touches `ServerView` (searched the catalog for "ServerView" and
  for R6725 items: DCI-042 built the twin, DCI-110 moves its tables into a
  shared type; neither draws on the map).

## Current state

- `DellPowerEdgeR6725/frontend/src/components/ServerView.tsx` (on
  `add-ai-factory-twins`): data-driven block map with props `active`,
  `absent`, `liquid` and `airShare`. Regions come from `anatomy.py`, kinds
  `cpu`, `coldplate`, `coolant`, `dimm`, `cooling`, `storage`, `boot`,
  `network`, `management`, `riser`, `power`.
- `CoolingCounters.tsx`: `cellText(c: VerdictCell)` turns the cell into
  words; this is the only place the verdict is shown.
- `backend/app/models.py`: `Order` already carries `cpu_tdp_watts`,
  `ashrae`, `class_max_inlet_c`, `verdict` (a `VerdictCell` with `kind`,
  `fan`, `max_inlet_c`) and `dlc_required`. No backend field is missing.
- `backend/app/matrix.py`: `STORE_HEATSINK_LINE_WATTS = 240`, `ASHRAE`
  ranges, `RESTRICTED_INLET_C = 30`. On the branch head it imports
  `twinkit.restrictions`, which `15ddf9c5` does not contain (DCI-110 is In
  progress), so the backend does not import until that file lands.

## Proposed design

### Data

A pure helper `frontend/src/verdictGlyphs.ts`:

```ts
export interface VerdictGlyphs {
  ruler: { minC: number; maxC: number;          // 5, 45
           classLo: number; classHi: number;     // from order.ashrae
           ceilingC: number | null;              // verdict.maxInletC
           gapC: number };                       // classHi - ceiling, 0 if none
  cpuBar: { watts: number; scaleW: 500; lineW: number; overW: number };
  fanTier: 0 | 1 | 2 | null;                     // STD, Silver, Platinum
  coolant: "fitted" | "absent" | "needed";
}
export function verdictGlyphs(order: Order, heatsinkLineW: number): VerdictGlyphs;
```

`heatsinkLineW` comes from the anatomy stats or a new read-only field on
the options response, so the 240 W stays a backend constant with its
source. `coolant` is `"needed"` exactly when `order.dlcRequired` and the
order is air.

### Drawing

`ServerView` gets one optional prop, `verdict?: VerdictGlyphs`. With no
prop the SVG is byte-identical to today (the snapshot test holds this).
The ruler sits in the 4-unit strip the viewBox already reserves under the
map; the bars sit inside each `cpu` region's lower third; the fan tint
replaces `KIND_STYLE.cooling.fill` for the four cooling regions; the
"needed" path reuses the `liquid` path geometry with a dash array.

Colours come from `kindStyles` and the shared warning token; no new hex.

## Implementation steps

1. Land DCI-110's missing `twinkit/restrictions.py` (or check that it has
   landed), so the backend imports.
2. Write `verdictGlyphs.ts` with Vitest cases: default order (9755, 10x25,
   A2) gives `coolant: "needed"`, `overW: 260`, `fanTier: null`; 9845 in
   10x25 at A2 gives fan tier 1, ceiling 30, gap 5; 9335 in 10x25 at A2
   gives tier 0, ceiling 35, gap 0; a "not-listed" processor (9455) gives
   ceiling null and no tint.
3. Add the `verdict` prop to `ServerView` and draw the four layers; pass
   it from `App.tsx` from the current order.
4. Snapshot test: no prop, unchanged SVG; with prop, the four layers are
   present for the default order.
5. One line in the README's "what you see" list.

## Acceptance criteria

- With no `verdict` prop, `ServerView`'s SVG is unchanged.
- The default order shows the dashed "needed" coolant path and a CPU bar
  260 W past the 240 W tick.
- A `**` cell shows a hatched 5 °C gap between 30 °C and the A2 top.
- Every value drawn is read from the order or a backend constant; nothing
  is computed from physics.
- `npm run build` and the twin's Vitest suite pass.

## Effort estimate

**M, about 3 to 5 hours.** One pure helper with four tests, four SVG
layers on an existing data-driven map, and a snapshot. No backend change,
which keeps the golden trace untouched.

## Risks

- **Depends on DCI-110's missing file** for the backend to import at all;
  the frontend helper can be written and tested from fixtures first.
- **Crowding in 1U.** The CPU regions are short; the bar may need to sit
  above the region on narrow screens. The pan-zoom camera already helps.
- **Tier as colour only** would fail colour-blind readers, so the fan tier
  also gets a one-letter label (S, V, P) inside each cooling region.

## Status history

- 2026-12-14: Proposed (04:00 ET slot). Checked `ServerView.tsx`,
  `CoolingCounters.tsx`, `models.py` and `matrix.py` on
  `add-ai-factory-twins` (`5f368ec`); the verdict cells quoted above were
  read from `matrix.py`'s Table 37 rows.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
