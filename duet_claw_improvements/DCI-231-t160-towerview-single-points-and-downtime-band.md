# DCI-231 Draw what can stop the server on DellPowerEdgeT160's TowerView: a red ring on every part in `exposed` (the supply and the processor all year, the surviving mirror drive from the drive failure to the end of the rebuild), and a downtime band under the map that fills to the traced build's 24 hours unplanned and 0.5 hours planned

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

DellPowerEdgeT160's one idea is that a server with one of everything has
no spare, so its ledger is hours of downtime, not watts. The hero counter
(`exposedSinglePoints`) and the downtime ledger are only numbers in
`YearCounters`; the map, `TowerView`, lights active regions and draws the
power cord and the air path, but never shows *which* parts are the single
points or how the hours pile up. This item draws both on the map:

- a red ring on each region whose part is in `state.exposed`, with a small
  count badge (2, then 3 while the mirror runs on one drive);
- a band under the chassis, one cell per hour up to the year's total,
  filling grey for planned and red for unplanned downtime as the cursor
  moves.

On the traced build (engine output read on `add-ai-factory-twins`
`5f368ec`): the ring set is {supply, processor} on steps 0 to 9 and 13,
and {supply, processor, the surviving mirror drive} on steps 10 to 12;
the band ends at 24.0 h unplanned (23 h waiting for the part plus 1 h to
fit it) and 0.5 h planned (the drive swap). Across the six builds on the
page the band's unplanned part ends at 53.5 h (one drive, no RAID), 24.0 h (as traced and
the A4 closet build), 2.0 h (a second T160 standing by) and 1.0 h (spare
supply on the shelf, everything doubled), so the band also works as a
small-multiple strip in the builds table.

## Motivation

- The twin's own README calls `exposedSinglePoints` the hero counter, and
  the point of the twin ("the floor is two") is spatial: the supply and the
  processor are boxes on the map with nothing beside them. Ringing them
  makes the floor visible.
- The "everything doubled" build still reads two. A ring that stays on the
  supply even when a spare sits on the shelf shows that a shelf spare
  shortens the outage but does not remove the single point.
- The downtime band turns the 23-hour wait for a part into the dominant
  shape on the page, which is the lesson the trace's `waiting` step makes
  in words.

## Current state

On `add-ai-factory-twins` (`5f368ec`, after John's `15ddf9c5`, which
touched only this twin's `styles.css`):

- `DellPowerEdgeT160/frontend/src/components/TowerView.tsx` (275 lines):
  draws the regions from `anatomy.py`, the chassis outline, the cord from
  `wall-outlet` to `psu` and three air lanes; takes `active`, `camera`,
  `regionLook` and `overlay`. No notion of exposed parts or downtime.
- `DellPowerEdgeT160/backend/app/engine.py`: `exposed_points(build,
  mirror_degraded)` returns names ("power supply", "processor", "the
  surviving mirror drive", "boot drive", "data drive N"); `run(build)`
  emits `exposed`, `exposedSinglePoints`, `unplannedDowntimeHours` and
  `plannedDowntimeHours` on every step.
- `frontend/src/components/YearCounters.tsx` prints `exposed.join(", ")`
  and the downtime hours.
- Region ids in `anatomy.py`: `psu`, `cpu`, `drive-1`..`drive-3`, `boss`,
  `cage-25`, and so on. The engine's names are not region ids, so the
  frontend cannot map them today.

## Proposed design

1. **Backend: name the regions.** Add `exposed_regions: list[str]` to
   `OfficeState` beside `exposed`, built by a pure
   `exposed_region_ids(build, mirror_degraded, failed_drive)` that maps
   "power supply" → `psu`, "processor" → `cpu`, "boot drive" → the boot
   region (`boss` or `drive-1` per build), "data drive N" → `drive-N`,
   and "the surviving mirror drive" → the healthy one of `drive-1` /
   `drive-2` on the step. Invariant: `len(exposed_regions) ==
   exposed_single_points` on every step of every build.
2. **`frontend/src/exposedGlyphs.ts`** (pure): `rings(regions, ids)`
   returns one ring per id (centre, radius from the region's box, padding
   0.8 units), and `downtimeCells(planned, unplanned, total, width)`
   returns cells for a band of `width` units: one cell per hour when the
   year's total is 60 h or less, otherwise one per two hours, planned
   cells first then unplanned, each with a kind.
3. **TowerView:** an `exposed?: string[]` prop draws the rings above the
   regions (stroke from the shared palette's danger colour, dashed while
   the part is merely on the list, solid on the step where that part has
   failed: `psufail`, `drivefail`), with a count badge at the chassis'
   top-right corner. A `downtime?: {planned, unplanned, total}` prop draws
   the band in the 4-unit strip already reserved under the map
   (`H + 4` in the viewBox), with "24 h unplanned · 0.5 h planned" as its
   label.
4. **Builds table:** reuse `downtimeCells` as a 40-unit mini band per row.

No new colours: the danger and neutral colours come from
`@twinsim/twin-ui`'s palette, and the band's labels go through the
repo's SVG contrast check (DCI-035, now enforced for every component).

## Implementation steps

1. Add `exposed_region_ids` and the `exposed_regions` field, with the
   count invariant and a test that the as-traced build's set is
   {`psu`, `cpu`} on step 9 and {`psu`, `cpu`, `drive-2`} on step 10
   (or `drive-1`, whichever the trace fails).
2. Accept the new golden digest for DellPowerEdgeT160
   (`python3 scripts/golden.py --accept DellPowerEdgeT160`), with the
   reason in the commit.
3. Write `exposedGlyphs.ts` with Vitest cases: two rings on step 0, three
   on step 11, band cells summing to 24.5 h at the year's end, and a
   53.5-hour band for the one-drive build.
4. Draw the rings and band in `TowerView`, pass the props from `App.tsx`,
   and add the mini bands to the builds table.
5. Add the rings to the tour's `psufail` beat caption ("the ring that was
   always there is the part that just failed").

## Acceptance criteria

- On every step, the number of rings equals `exposedSinglePoints`.
- The ring on `psu` is solid on `psufail` and dashed elsewhere.
- The band's planned and unplanned lengths match the step's
  `plannedDowntimeHours` and `unplannedDowntimeHours` to the cell.
- The builds table's bands end at 24.5, 53.5, 1.5, 24.5, 1.5 and 2.5
  hours in total (unplanned plus planned) for the six builds, read from
  `run(build)` rather than typed.
- The SVG contrast check passes in light and dark.

## Effort estimate with reasoning

M (about 4 to 5 hours): one small backend mapping with an invariant and a
golden re-pin, one pure glyph module with tests, and two drawing layers on
a map that already reserves the space for the band.

## Risks

- The engine's names are prose. Mapping them in the backend (step 1)
  keeps the frontend from parsing strings; do not map them in TypeScript.
- Which drive fails is a trace choice; the ring must follow the engine,
  not a hard-coded `drive-2`.
- A band of 53.5 one-hour cells at the map's width is about 1.7 units a
  cell; the two-hour fallback keeps cells legible if a later build runs
  longer.

## Status history

- 2026-12-12: Proposed (00:00 ET slot). `TowerView.tsx`, `engine.py`
  (`exposed_points`, `run`, `BUILDS`, `REPAIR`) and `anatomy.py` region
  ids read on `add-ai-factory-twins` `5f368ec`; the downtime figures are
  the engine's own output for its six builds.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
