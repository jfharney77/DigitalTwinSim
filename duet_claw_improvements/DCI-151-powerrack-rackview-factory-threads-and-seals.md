# DCI-151 Draw the work the factory did on DellPowerRack's RackView: 70 in-rack threads that appear at the factory, a tested-at-factory seal on each rack, and a per-rack ledger chip that reads "made here / made on site"

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`RackView` (`DellPowerRack/frontend/src/components/RackView.tsx`) draws
the three racks' regions, an outline round each rack, and the eight
**site landings** (the only connections made at the customer's site),
which turn heavy once the trace has made them. The 70 connections made
**inside** the racks are never drawn. The twin's one idea is "the rack is
the product: every connection inside it is made and tested at the
factory", and the hero counter `inRackConnectionsMadeOnSite` is 0 because
of those 70, yet the map shows only the eight that are left for the site.
A reader sees eight lines and has to take the other 70 on trust.

This item adds three layers, all from data the trace and the anatomy
already carry:

1. **Factory threads.** One thin line per `internal` connection in
   `anatomy.connections`, from the centre edge of its source region to
   its target region, styled by `medium` (power, data, management,
   coolant: the shared palette's four families, dashed for management).
   A thread is drawn faint and hollow until its id is in `made`, then
   solid. Because the engine makes all 70 in the `integrate` phase, the
   whole web appears at step 1, while the racks are still at the factory
   (`location == "factory"`), and never changes on site.
2. **Seal.** A small tag on each rack outline's top edge, "Tested at
   factory", drawn once `racksValidated` is 3 (step 2, `burnin`) and kept
   through shipping and site steps. Before that it is a dashed empty tag.
3. **Ledger chip.** Under each rack title, one line of text computed from
   the connections and `made`: compute "20 made at factory · 3 on site",
   networking "36 · 3", storage "14 · 2". The site figure counts up as
   the landings are made (steps 5 to 7). The three chips sum to the
   twin's ledger identity, 70 + 8 = 78, and a fourth chip at the right
   reads "in-rack work on site: 0", which is the hero counter drawn
   where the threads are.

## Motivation

The trace's best fact is a zero that is *counted*, not asserted
(`engine.connection_ledger`; a test reschedules the in-rack work into a
site phase and gets 70). Today that zero appears as a counter and a line
chart. On the map, a learner can see that only eight lines cross the
rack boundary, but cannot see what those eight are being compared with.
Drawing the 70 as a web that appears at the factory and is already
complete when the truck arrives is the picture of "the integration work
is moved, not removed".

`future_enhancements/assets/visual_adoption.json` records this twin's
`viz` as adopted (hero counter and charts), and `compare` and `flow` as
"na", with the reason "no step carries the connection total as a field".
This item needs no new field: the per-rack totals are counted from
`anatomy.connections` and `made` in the frontend. `TWIN_IMPROVEMENTS.md`
has no entry for DellPowerRack, and no catalog item touches this twin.

## Current state

- Anatomy (`backend/app/anatomy.py`, `_connections()`): 78 connections,
  70 `internal` and 8 `site`. Counted by rack and medium (run on
  2026-12-09): compute 20 (power 5, management 6, data 4, coolant 5),
  networking 36 (power 9, management 10, data 8, coolant 9), storage 14
  (power 5, management 5, data 4, no coolant: it is the air-cooled rack).
  Site landings: compute 3, networking 3, storage 2.
- Engine run (`simulate()`, 10 steps): made connections 0, 70, 70, 70,
  70, 73, 75, 78, 78, 78; `connectionsMadeAtFactory` 70 from step 1;
  `connectionsMadeOnSite` 0, 0, 0, 0, 0, 3, 5, 8, 8, 8;
  `racksValidated` 0, 0, 3, … ; `racksOnline` 3 only at step 9.
  `location`: factory (0 to 2), transit (3), site (4 to 9).
- `RackView` props already include `made?: Set<string>` (used for the
  site landings) and `active`, `selected`, `camera`, `regionLook`. It has
  no `racksValidated`. The rack outline is derived from the regions
  carrying `rack`, and the site landings from `c.scope === "site"`.
- `App.tsx` renders `RackView` twice (line 277 with the trace, line 329
  on another page); only the trace page passes `made`.

## Proposed design

- New pure module `DellPowerRack/frontend/src/threadLayout.ts`:
  - `threadPath(c, regions) → {x1, y1, x2, y2}`: source and target
    centres pulled in to the nearest region edges, with a small fixed
    horizontal offset per medium (power −0.6, data −0.2, management +0.2,
    coolant +0.6, in anatomy units) so the four families inside one rack
    do not overprint.
  - `rackLedger(connections, regions, made) → {rack, factory, site,
    siteMade, inRackOnSite}[]`: counts by rack. `factory` counts made
    internal connections; `siteMade` counts made site landings;
    `inRackOnSite` is always 0 in this trace but is computed from the
    same rule as the engine (an internal id that became made on a step
    whose `location` is "site"), so the drawing would show a red count if
    a future schedule ever broke the zero.
- `RackView` gains an optional `validated?: number` prop. Layers are
  drawn in this order: outlines, factory threads (under the regions, at
  opacity 0.55 so device labels stay readable), regions, site landings,
  seals, chips. With no `made` passed (anatomy and catalog pages) the
  threads are drawn faint, which also helps the anatomy page.
- Colours come from `kindStyles`'s families (`power`, `cabling`,
  `management`, `cdu`) so the threads match the regions they join.
- Reduced motion: no animation. The threads appear on the step they are
  made; there is no tween.

## Implementation steps

1. Write `threadLayout.ts` with Vitest cases: 70 internal paths, every
   endpoint inside the anatomy's width and height; `rackLedger` on the
   empty set (all zeros), on step 1's `made` (20/36/14 factory, 0 site),
   on step 7's (20/36/14, 3/3/2) and on a synthetic set that adds one
   internal id while located on site (`inRackOnSite` 1).
2. Add the `validated` prop and the three layers to `RackView`, with no
   change when neither `made` nor `validated` is passed beyond the faint
   threads.
3. Pass `validated={state.racksValidated}` from `App.tsx` on the trace
   page.
4. Run the SVG contrast check (`e2e/svg_contrast.json`, DCI-035) on the
   chips and seal text, and `npm run build` for the frontend.
5. Screenshot steps 0, 1, 2 and 7 for the PR.

## Acceptance criteria

- Step 0: no solid threads, empty seals, chips "0 · 0".
- Step 1: 70 solid threads, seals still empty, chips 20/36/14 at factory.
- Step 2 onward: three seals read "Tested at factory".
- Step 7: chips read 20 · 3, 36 · 3, 14 · 2; the hero chip reads 0.
- The three chips' totals equal `connectionsMadeAtFactory` and
  `connectionsMadeOnSite` on every step (Vitest over the trace fixture).
- Anatomy and catalog pages render as before except for faint threads.
- No backend change; the golden trace digest is unchanged.

## Effort estimate

M, about 4 to 5 hours. One small layout module with tests, three SVG
layers in an existing component and one prop. The work that takes time
is keeping 36 threads inside the networking rack legible; the per-medium
offset is a first answer and may need a second pass after a screenshot.

## Risks

- Clutter: 36 threads in one rack may hide device labels. Mitigation: draw
  under the regions, at reduced opacity, and hide management threads below
  a zoom level using the existing pan-zoom camera scale.
- The engine makes all 70 in one phase, so the web appears in one step.
  That is the truth of the trace; if the factory work is later split by
  phase, the drawing follows `made` without change.

## Status history

- 2026-12-09: Proposed (08:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing threadLayout.ts and its Vitest. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
