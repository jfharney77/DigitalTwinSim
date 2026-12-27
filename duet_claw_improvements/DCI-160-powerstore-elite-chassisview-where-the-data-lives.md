# DCI-160 Draw where the data lives and which door the hosts use on DellPowerStoreElite's ChassisView: a fill in each drive bay that empties the prior array into the Elite (66 % moved at step 6 by the trace's own clock), the host path that switches front ends only at cutover, and the IOPS sag held above its 85 % floor

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`ChassisView` (`DellPowerStoreElite/frontend/src/components/ChassisView.tsx`)
draws the two stacked systems, the prior-generation array on top and
the Elite below, joined by the `cluster-mesh` band, and lights the
regions in each step's `activeRegions`. The twin's one idea,
"modernization without migration downtime", rests on two facts the map
never draws: the data moves from one bay to the other while the hosts
keep using the old array's ports, and the hosts change doors only at
cutover. Today a reader sees regions light and dim and must read the
narration to learn which array holds the data or serves the hosts.

This item adds three layers:

1. **Bay fills.** A vertical fill inside `prior-bay` and `elite-bay`
   showing the share of the estate's volumes resident on each. The
   share comes from a new engine field, `dataOnElitePct`: 0 through
   step 5, then the trace's own clock during the rebalance (the copy
   runs from step 5's 720 s to step 7's 21,600 s, so step 6 at
   14,400 s is (14,400 − 720) / (21,600 − 720) = 65.5 %, drawn as
   66 %), and 100 from step 7. The field's docstring says the constant
   copy rate is an assumption of the drawing.
2. **Host path.** An arrow from a "hosts" tab at the map's left edge to
   the front-end ports in service: `prior-io-a/b` through step 7,
   `elite-io-a/b` from step 8 (cutover), with a second, dashed arrow to
   the Elite's ports from step 6 on, labelled "mapped, standby", because
   the narration has hosts multipathed to the Elite before the first
   volume moves. The arrow carries the served figure: 250k, 230k, 245k,
   760k, 780k IOPS.
3. **Floor strip.** A thin bar under the cluster-mesh band: served IOPS
   as a fraction of the 250k baseline, with a tick at 85 % (the floor
   the engine's test asserts) and a "downtime 0 s" seal from
   `downtimeSeconds`. Step 6 reads 92 %, step 7 98 %; after cutover the
   bar overflows into a labelled "×3.0" and "×3.1" extension.

## Motivation

The twin's counters (`downtimeSeconds` 0 everywhere,
`generationsInCluster` 1 to 2, IOPS tripling after cutover) and the
charts beside the map already carry the numbers. What a learner cannot
see is that the copy and the cutover are two separate events: data
leaves the old bay hours before any host stops using the old ports.
Drawing the fills and the two arrows makes the ordering the lesson,
and the floor strip shows why the copy is allowed to take hours.

No catalog item touches `DellPowerStoreElite` (checked 2026-12-09).
DCI-135 is about the original `DellPowerStore` twin's write cache.

## Current state

- Anatomy (`backend/app/anatomy.py`), 100 × 70: `prior-bay` at
  (0, 0, 9 × 20); prior CPUs, I/O, boards and supplies in two rows at
  y 0 and 11; `cluster-mesh` band at y 24; `elite-bay` at (0, 32,
  11 × 30) with `elite-nvram` under it; Elite nodes A and B at y 33 and
  52, I/O modules `elite-io-a/b` at x 41.
- Engine run (2026-12-09, 11 steps): `iopsThousands` 250, 250, 250,
  250, 250, 250, 230, 245, 760, 760, 780; `elapsedSeconds` 0, 120, 420,
  540, 660, 720, 14,400, 21,600, 21,900, 22,500, 23,100;
  `effectiveTb` 1,200 then 7,000 from step 4; `downtimeSeconds` 0
  throughout. Active regions put `prior-io-*` in steps 0 to 7 and
  `elite-io-*` from step 8.
- `tests/test_engine.py` asserts served IOPS never below 85 % of the
  baseline.
- `App.tsx` passes `active={stage.lit}` and selection props only.

## Proposed design

- Engine: add `data_on_elite_pct: int` (0 to 100) and
  `serving_front_end: Literal["prior", "elite"]` to the state, with a
  test that `serving_front_end` is "elite" exactly when an `elite-io-*`
  region is active, that the percentage is monotone and that it reaches
  100 before cutover. Existing fields unchanged; the golden digest is
  regenerated once with the two fields added, in its own commit.
- New pure module `frontend/src/chassisGlyphs.ts`: `bayFill(pct,
  region)`, `hostArrows(state, regions)`, `floorStrip(iops, base,
  floor)`, with Vitest cases on the trace fixture.
- `ChassisView` gains an optional `state?: JoinState` prop; with none
  (anatomy page) nothing new is drawn.
- Colours from the shared palette's `storage` family for fills and
  `io` for arrows; the floor tick uses the warning token. No animation
  beyond step changes; reduced motion needs nothing extra.

## Implementation steps

1. Add the two engine fields and their tests; regenerate the digest.
2. Write `chassisGlyphs.ts` with Vitest cases: fills 0 / 66 / 100 at
   steps 5, 6 and 7; host arrow to prior ports at step 7 and Elite
   ports at step 8; floor fractions 0.92 and 0.98 at steps 6 and 7,
   with the 85 % tick never crossed.
3. Add the layers to `ChassisView` and pass `state` from `App.tsx` on
   the trace page.
4. Run the SVG contrast check, add this twin to
   `e2e/svg_contrast.json` if missing, and `npm run build`.
5. Screenshot steps 5, 6, 7 and 8 for the PR.

## Acceptance criteria

- Steps 0 to 5: prior bay full, Elite bay empty, host arrow to the
  prior ports.
- Step 6: fills about two thirds moved, solid arrow still to the prior
  ports, dashed standby arrow to the Elite's, strip at 92 % above the
  85 % tick.
- Step 8: solid arrow to the Elite's ports, strip extended to ×3.0.
- The anatomy page renders as before.

## Effort estimate

M, about 4 to 5 hours: two small engine fields with tests and a digest
update, one layout module and three layers in an existing component.

## Risks

- The 66 % at step 6 assumes a constant copy rate; it is the trace's
  clock, not a measured migration. The field's description and the
  fill's tooltip say so.
- Step 9 lights the prior bay again for its new role (snapshot and
  test estate). The fill must stay at 0 % of the *migrated* estate
  there, with a separate "repurposed" label, so the bay does not look
  like the data went back.

## Status history

- 2026-12-09: Proposed (12:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing chassisGlyphs.ts and its Vitest. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
