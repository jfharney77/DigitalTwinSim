# DCI-371 Draw the six seams on DellPowerProtectOne's PlatformView: a stitch between the two regions each seam joins, closed on the single platform and open with a hand-off mark on the two-product map, so "1 console, 0 hand-offs against 2 and 6" is read from the map, not only from the counters

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

The PowerProtect One twin's whole lesson is six seams: the places where a
separately deployed Data Manager and Data Domain meet and a person has to
type, match or repeat a value. `engine.py` lists them in `SEAMS`, the
counters panel lists the ones crossed so far, and the compare view puts
the two maps side by side. But neither map draws a seam. On the single
map nothing shows *where* the second console would have cost a hand-off;
on the two-product map the dashed ghost console lights, and the reader
still cannot see which two boxes had to agree.

This item draws each seam as a stitch between the two regions it joins.
On the PowerProtect One map a stitch is a short solid line with a small
filled knot, labelled with the seam's title on hover: the platform sews
the two halves together. On the two-product map (compare view, right
pane) the same stitch is drawn open, two half-lines that do not meet,
with a hand-off mark (a small person glyph) in the gap. A stitch appears
from the step whose phase crosses its seam, so the six open marks
accumulate exactly as `cfHandoffs` counts 0, 1, 1, 1, 1, 2, 2, 3, 4, 5, 6,
6 across the twelve phases.

## Seams and the regions they join

Seam ids and phases are `SEAMS` in `DellPowerProtectOne/backend/app/engine.py`
on `add-ai-factory-twins` (`5f368ec`). The region pairs are this item's
reading of each seam's prose against the region ids in `anatomy.py`; they
are the new data this item adds.

| Seam (`id`) | Phase it is crossed | Step | Regions joined (proposed) |
|---|---|---|---|
| identity-twice | identity | 2 | `access` and `protection-store` |
| register-storage | provision | 5 | `policy-engine` and `su-policy` |
| third-party-target | open | 7 | `third-party` and `su-open` |
| two-dashboards | watch | 8 | `dashboard` and `protection-store` |
| lock-and-retention | change | 9 | `policy-engine` and `retention-lock` |
| two-updates | update | 10 | `updater` and `appliance` |

Counterfactual hand-offs by phase (`cf_handoffs_at`): racked 0, setup 0,
identity 1, assets 1, policy 1, provision 2, protect 2, open 3, watch 4,
change 5, update 6, steady 6.

## Motivation

- The map is the first thing a reader sees and the counters are the last.
  Today the twin's one idea ("one control plane") is drawn as a single
  wide box plus a dashed ghost, which says "fewer consoles" but not "no
  retyping". Stitches make the retyping a place on the map.
- The compare view already exists (`CompareView` from `@twinsim/twin-ui`,
  `#compare`), so the open stitches have a natural home and the two panes
  differ in exactly the thing the twin is about.
- It keeps the twin honest: the seam list is the twin's own reading, not
  a count Dell published (the engine docstring says so), and the stitch
  tooltip carries the same caveat.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `DellPowerProtectOne/backend/app/engine.py`: `SEAMS` (six `Seam`s with
  `id`, `phase`, `title`, `separately`, `here`), `cf_handoffs_at(phase)`,
  and the twelve-step trace; `manualHandoffs` is 0 on every step.
- `backend/app/models.py`: `Seam` has no region fields.
- `frontend/src/components/PlatformView.tsx` (271 lines): draws regions,
  spokes from the control plane to the engine tops, storage-unit links,
  write paths and the third-party line, plus an `overlay` prop used by the
  compare view. No seam is drawn.
- `frontend/src/components/PolicyCounters.tsx`: lists crossed seams
  (`seams.slice(0, state.cfHandoffs)`).
- `frontend/src/App.tsx`: fetches `seams` with the trace, renders
  `CompareView` on `#compare`.
- DCI-179 (Intelligence, update window) is the only other catalog item on
  this twin; it changes no drawing.

## Proposed design

1. **Data.** Add `regions: tuple[str, str]` to `Seam` (camelCase stays
   `regions`) with the pairs above, and a backend test that every id names
   a region in `anatomy.py`, in both the PowerProtect One anatomy and the
   counterfactual anatomy the compare view uses.
2. **Pure layout.** `frontend/src/seamStitches.ts` exports
   `stitches(anatomy, seams, phaseIndex, mode)` returning, per crossed
   seam, the two anchor points (nearest edge midpoints of the two
   regions), a midpoint, and `closed: boolean` (`mode === "platform"`).
   A seam is crossed when its phase index is at or before the current
   step's phase; the count of returned stitches must equal `cfHandoffs`
   on every step (the helper throws otherwise).
3. **Draw.** In `PlatformView`, a new optional prop `stitches` renders,
   under the regions and over the links:
   - closed: a solid 0.35-unit line in the control-plane purple with a
     0.6-unit filled knot at the midpoint;
   - open: two half-lines stopping 1.2 units short of the midpoint, in the
     hand-off amber, with a small person glyph in the gap;
   - every stitch is focusable and announces "Seam: {title}. {here}" or
     "{separately}" through the existing accessible-map hooks.
4. **Wire.** The trace page passes platform stitches; the compare view
   passes platform stitches to the left pane and open stitches to the
   right. The anatomy, catalog and use-case maps pass none and draw as
   before.
5. **Legend.** One line under the map: "Stitches: places two separately
   deployed products must agree (this twin's reading, not Dell's count)."

## Implementation steps

1. `Seam.regions` in `models.py` and `engine.py`; test that ids exist in
   both anatomies and that the list order is phase order.
2. `seamStitches.ts` with Vitest cases: step 1 gives 0 stitches, step 2
   gives 1, step 7 gives 3, step 11 gives 6; the throw when the count and
   `cfHandoffs` disagree.
3. Stitch layer in `PlatformView` behind the optional prop; wire the trace
   page and both compare panes.
4. Screenshots at steps 2, 7 and 11 in both modes for the README.

## Acceptance criteria

- On every step the number of drawn stitches equals `cfHandoffs`, and all
  are closed on the PowerProtect One map and open on the two-product map.
- At step 11 (steady) the right pane shows six open stitches with
  hand-off marks; the left shows six closed knots.
- Every seam's two region ids exist in both anatomies (backend test).
- Without the prop, `PlatformView` renders byte-identically (snapshot).
- The tooltip text says the seam list is the twin's reading.

## Effort estimate

M (3 to 5 hours): one additive model field with a test, one pure helper
with tests and an SVG layer on an already data-driven view. No engine
behaviour changes.

## Risks

- The region pairs are judgement calls (identity, for example, also
  touches the dashboard). Keep them in data so a reader can argue with
  them, and say so in the legend.
- Six stitches crossing the map can clutter a narrow screen; below
  420 px draw knots only, no lines.
- If DCI-179's update-window work adds a seventh seam, the helper's count
  check keeps the map and counters in step.

## Status history

- 2026-12-16: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Seams, phases and region ids read from `engine.py` and
  `anatomy.py` on `5f368ec`; region pairs are this item's proposal.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
