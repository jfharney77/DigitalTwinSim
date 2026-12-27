# DCI-116 Draw the promise on DellPERC13's ControllerView: the pack's joules against the arming line and the save's cost, and where every acknowledged write is

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

DellPERC13's one idea is that an acknowledged write survives a power cut,
because the controller only acknowledges from cache while its supercapacitor
holds enough energy to copy the cache to flash. The engine already carries
every number that idea rests on (`packJoules`, `packArmed`, the
`EnergyBudget` with `saveJoules` 307.2 J and `armThresholdJoules` 384 J, and
the four write buckets that always add up to `writesAcknowledged`), but
`ControllerView` shows none of them. It brightens whichever regions are
active and nothing else, so the reader never sees the pack fill up to the
line where write-back is allowed, never sees the save drain it, and never
sees where the 34,816 acknowledged writes are sitting when the power goes.

This item draws three things inside the existing map: a joule gauge inside
the energy-pack region with the arming line and the save's cost marked, a
progress fill on the cache-to-flash connector during `save`, and a ledger
bar under the controller outline that splits `writesAcknowledged` into
drives, cache, flash and lost, so the bar's length never changes when power
is cut and only its colours move.

## Motivation

- The twin's hero counter, `acknowledgedWritesLost`, is 0 on every step of
  the trace. A zero is hard to see. A bar that keeps its full length through
  `cut`, `save` and `dark` while its segments move from cache to flash is
  the visual form of "nothing was lost".
- The arming rule is the twin's second lesson (write-through until the pack
  reaches 1.25 x the save's energy) and it is only in the counters' text.
  Step 2 is the interesting frame: the pack holds 365 J, which is more than
  the 307 J a save needs, and the controller still refuses write-back,
  because 365 J is under the 384 J line. A gauge with both lines makes that
  margin visible in one look.
- The aged-pack case (`packAgedJoules` 560 J, `marginAged` 1.82) can be shown
  as a faint ceiling inside the same gauge, so the reader sees how much
  ageing the margin absorbs.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellPERC13/frontend/src/components/ControllerView.tsx` (293 lines) is a
  data-driven block map: zone boxes, connectors derived from region kinds
  (`roc → cache` on the `data` path, `cache → flash` on the `save` path,
  `energy → roc` on the `power` path), and one rect per region whose fill
  switches to `KIND_ACTIVE_FILL` when the region id is in
  `activeRegions`. It draws no value from `WriteState`.
- `DellPERC13/frontend/src/types.ts`: `WriteState` has `packJoules`,
  `packPercent`, `packArmed`, `writesAcknowledged`, `writesOnDrives`,
  `writesInCache`, `writesInFlash`, `acknowledgedWritesLost`,
  `unackedWritesDropped`, `savePercent`, `controllerSource` and
  `cachePolicy`. `EnergyBudget` has `saveJoules`, `packNewJoules`,
  `packAgedJoules`, `armThresholdJoules`, `marginNew`, `marginAged`.
- `DellPERC13/backend/app/engine.py`: `SAVE_WATTS = 15`, `CACHE_GB = 8`,
  `FLASH_WRITE_MB_S = 400`, so `save_seconds()` = 20.48 s and
  `save_joules()` = 307.2 J; `ARM_MARGIN = 1.25` gives 384 J; `PACK_NEW_J =
  800`, `PACK_AGED_FRACTION = 0.7` gives 560 J.
- `WriteCounters.tsx` prints the same numbers as text. `App.tsx` renders
  `ControllerView` at two places (lines 289 and 343) in a 105 x 65 frame.
- The README's step table (all from the engine) gives the frames the
  drawing must get right:

| Step | Phase | Pack J | Armed | Acked | Drives | Cache | Flash | Save % |
|---|---|---|---|---|---|---|---|---|
| 1 | charge | 115 | no | 2,048 | 2,048 | 0 | 0 | 0 |
| 2 | charge | 365 | no | 2,048 | 2,048 | 0 | 0 | 0 |
| 3 | armed | 800 | yes | 2,048 | 2,048 | 0 | 0 | 0 |
| 5 | ack | 800 | yes | 34,816 | 2,048 | 32,768 | 0 | 0 |
| 6 | parity | 800 | yes | 34,816 | 14,336 | 20,480 | 0 | 0 |
| 8 | save | 646 | yes | 34,816 | 14,336 | 20,480 | 0 | 50 |
| 9 | save | 493 | yes | 34,816 | 14,336 | 0 | 20,480 | 100 |
| 10 | dark | 0 | no | 34,816 | 14,336 | 0 | 20,480 | 100 |
| 12 | flush | 365 | no | 34,816 | 34,816 | 0 | 0 | — |

  The save spends 800 − 493 = 307 J, matching `saveJoules`.

## Proposed design

### 1. The pack gauge

Inside the `energy` region's rect, a vertical gauge whose height is the
region's inner height and whose scale is `0` to `packNewJoules`:

- Fill height `packJoules / packNewJoules`. Fill colour: the region's active
  fill when `packArmed`, a muted fill otherwise.
- A solid tick at `armThresholdJoules` (384 J) labelled "arm 384 J".
- A second, lighter tick at `saveJoules` (307.2 J) labelled "one save
  307 J", so the reader sees that the arming line sits a quarter of a save
  above what a save actually needs. (`saveLow` in the helper is this tick.)
- A dashed ceiling at `packAgedJoules` (560 J), labelled "aged".
- During `save` the part of the fill spent so far (from 800 J down to the
  current `packJoules`) is drawn hatched, so step 8 shows 154 J spent and
  step 9 shows 307 J spent.

Text sizes and colours follow the map's existing scale (font sizes around
1.7 to 2.2 in the 105 x 65 frame) and the contrast check of DCI-035.

### 2. The save on the connector

The `cache → flash` connector, which is already drawn on the `save` path,
gets an overlaid stroke whose length is `savePercent` of the connector while
`phase === "save"`, and a full stroke on `dark` and `restore` (the image is
complete). No stroke on other phases.

### 3. The ledger bar

One horizontal bar under the controller outline (inside the 65-unit height;
the zone boxes leave room below the controller row), as long as
`writesAcknowledged` on a fixed scale of the trace's maximum
`writesAcknowledged` (34,816):

- Segments in order: drives, cache, flash, lost, sized by the four fields.
- The lost segment is drawn even at 0 as a red tick with the label "lost 0",
  because that zero is the point.
- `unackedWritesDropped` (384 at `cut`) is drawn outside the bar's end as a
  small grey stub labelled "never acknowledged", so it cannot be mistaken
  for a lost acknowledged write.

### 4. Helper and tests

Put the geometry in `DellPERC13/frontend/src/controllerGlyphs.ts`:

```ts
export interface PackGauge { fill: number; arm: number; saveLow: number; aged: number; spent: number; armed: boolean }
export function packGauge(s: WriteState, b: EnergyBudget): PackGauge
export interface LedgerSeg { key: "drives" | "cache" | "flash" | "lost"; x0: number; x1: number; count: number }
export function ledgerSegments(s: WriteState, maxAcked: number, width: number): LedgerSeg[]
```

Vitest cases (fixtures copied from the engine's trace):

1. For every step, the four segments are contiguous, start at 0 and end at
   `width * writesAcknowledged / maxAcked` (the ledger identity drawn).
2. Step 2: `fill` is 365/800, below `arm` (384/800) and above one save's
   energy (307.2/800), so the frame shows "more than a save, less than the
   line", and `armed` is false.
3. Steps 8 and 9: `spent` is 154/800 and 307.2/800 within 1 J.
4. Step 7 (`cut`) and step 9 (`save` done) have the same total bar length.

## Implementation steps

1. Write `controllerGlyphs.ts` with the four Vitest cases against fixtures
   taken from `GET /api/write`.
2. Pass `state` and `energy` (already in the response) into `ControllerView`
   from both call sites in `App.tsx`; keep the props optional so the anatomy
   page, which has no trace, draws as today.
3. Draw the gauge inside the `energy` region, the save stroke on the
   `cache → flash` connector, and the ledger bar under the controller.
4. Add the new text to `e2e/svg_contrast.json` for this component.
5. Check the anatomy page and the peel (`regionLook`) still render: the
   overlays inherit the energy and cache regions' opacity.

## Acceptance criteria

- Step 2 shows a fill above the "one save" bracket and below the arming
  line; step 3 shows the fill above the line and the region's armed colour.
- Steps 7 to 10 show the ledger bar at the same length, with cache turning
  into flash between steps 8 and 9 and "lost 0" visible throughout.
- The save stroke on the connector is half length at step 8 and full at
  step 9.
- No backend file changes; the golden trace digest is unchanged.
- The four Vitest cases pass and `npm run build` succeeds.

## Effort estimate with reasoning

M, about 4 to 5 hours. All numbers are in the response already; the work
is one helper with tests (1.5 h), three small SVG layers in an existing
component (2 h), and threading two props through two call sites plus the
contrast entries (1 h).

## Risks

- The energy region is small in the 105 x 65 frame; the gauge labels may
  need to sit outside the region, to its side, to stay legible.
- The pack fill on `dark` is 0 J while the flash holds 20,480 writes; the
  drawing must make clear that retention needs no energy (the README's
  invariant), or the empty gauge reads as danger. A caption on that step,
  "flash keeps the image without power", covers it.
- The aged ceiling is illustrative (Dell does not publish the pack's
  capacity); its label must say "illustrative".

## Status history

- 2026-12-08: Proposed. `ControllerView.tsx`, `types.ts`, `engine.py`'s
  constants and the README's step table read on `8a5be8a`. The save energy
  (20.48 s x 15 W = 307.2 J), the arming line (384 J) and the aged ceiling
  (560 J) recomputed from the engine's constants; the per-step figures are
  the README's, produced by the engine.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing controllerGlyphs.ts, the backend change and tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
