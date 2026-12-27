# DCI-066 Draw the release wave, drift and the exposure window on PhysicsFleet's FleetView: the Nodes band becomes one tile per node

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

`PhysicsFleet`'s `FleetView` paints the whole estate's servers as one wide
block, "Nodes", coloured by the share of nodes healthy. Three of the twin's
own teaching numbers never reach the map: how far the monthly release wave
has got (`versionCurrentPct`), how much configuration drift has built up
(`driftCount`), and whether one more failure would lose service
(`exposure`). They live only in the counters and strip charts beside it.
This item splits the Nodes band into one tile per node (bucketed above 48),
fills each tile by health, stripes the top of the tiles the wave has reached,
dots the drifted ones, outlines the node being updated, and draws a red
"one failure from an outage" bracket across the band while `exposure`
stands. The reader sees the sawtooth of manual patching and the 3-node trap
on the diagram itself.

## Motivation

The twin's lessons are about the fleet falling behind: manual mode's version
currency sags each month and recovers as admin-hours are worked; the
three-node VxRail cluster opens an exposure window a fourth node would close;
NativeEdge sites drift while the WAN is dark and reconcile on reconnect. On
the map today, all three stories look identical: a green bar. A reader who
watches only the diagram (which is what the guided scenarios point at) misses
the point of the scenario they are in.

## Current state

- `PhysicsFleet/frontend/src/components/FleetView.tsx` (179 lines on
  `add-ai-factory-twins` at `8a5be8a`): one `rect` per `MapRegion`, filled by
  `loadColor()` or, for status kinds (`controlplane`, `pipeline`, `catalog`,
  `wan`, `site`, `node`), by `statusColor()`. The `nodes` region
  (`anatomy.py`: x 2, y 32, w 96, h 10) gets `regionLoad["nodes"]`, the share
  healthy, and a "N% healthy" label. Label ink comes from `inkFor()`
  (DCI-035's contrast rule).
- `PhysicsFleet/backend/app/models.py` `SimState` already carries
  `nodes_total`, `nodes_healthy`, `version_current_pct`, `drift_count`,
  `updating`, `exposure` and `exposure_days_cum` every tick.
- `PhysicsFleet/backend/app/engine.py` tracks version currency and drift as
  fleet-wide quantities (`version_current` is a fraction, `drift` a count),
  not per node. Nothing in the engine says *which* node is behind.

## Proposed design

A pure frontend change plus one optional engine field.

1. **Tiles.** Inside the `nodes` region, lay out `n = min(nodes_total, 48)`
   tiles in a row-major grid sized to the region (two rows when `n > 24`).
   Above 48 nodes each tile stands for `ceil(nodes_total / 48)` nodes and the
   legend says so ("1 tile = 11 nodes").
2. **Ordering, stated honestly.** Because the engine tracks fractions, tiles
   are ordered by convention: down nodes first from the left, then the
   updated nodes, then the rest. The caption under the band reads "tiles
   ordered for reading; the twin counts nodes, it does not track each one".
   No tile identity is implied across ticks.
3. **Health fill.** `nodes_total − nodes_healthy` tiles take the existing
   failed colour; the rest the existing healthy green (`statusColor` stops,
   unchanged).
4. **Wave stripe.** `round(versionCurrentPct / 100 × n)` tiles get a 25 %
   height stripe at the top in the accent colour ("on the new release").
   When `updating` is true, the first tile without a stripe gets a dashed
   accent outline ("being updated").
5. **Drift dots.** `min(driftCount, n)` tiles get a small amber dot in the
   bottom-right corner; when `driftCount > n` the last dot carries "+k".
6. **Exposure bracket.** While `exposure` is true, a red bracket spans the
   band with the label "one more failure loses service" and the running
   `exposureDaysCum`. It is drawn outside the tiles so it never changes a
   tile's contrast.
7. **Optional engine field (only if needed).** If reviewers want the bracket
   to say *why*, add `exposure_reason: Literal["no-spare", "rebuilding",
   ""]` from the two branches already in `engine.py` (lines ~235 to 238).
   Default traces gain one field; golden digests (DCI-025) are re-accepted
   once, on purpose.

All drawing derives from the existing fields in a pure helper,
`nodeTiles(state, maxTiles) -> Tile[]`, in
`PhysicsFleet/frontend/src/nodeTiles.ts`, so it can be tested without the DOM.

## Implementation steps

1. Write `nodeTiles.ts` (`{healthy, onNewRelease, updating, drifted}` per
   tile, plus `perTile`) with Vitest cases: 3-node VxRail with one down; 48
   nodes at 50 % currency; 500 stores bucketed; drift above `n`.
2. Draw the tiles inside the `nodes` region in `FleetView`, reusing
   `statusColor` and the twin-ui palette; keep the region's click and
   keyboard target (`a11yMap.region("nodes")`) as the whole band.
3. Add the exposure bracket and the caption; extend the legend line.
4. Run the three guided scenarios (manual sawtooth, 3-node trap, WAN-dark
   drift) in the browser at both themes and the mobile width; add a smoke
   check that the bracket appears on the 3-node trap's exposure day.
5. Run the contrast check (`e2e/svg_contrast.ts`) with PhysicsFleet listed.

## Acceptance criteria

- Tile counts match the fields on every tick of every preset:
  failed tiles = `nodes_total − nodes_healthy` (bucketed), striped tiles =
  `round(versionCurrentPct/100 × n)`, dotted tiles = `min(driftCount, n)`.
- The exposure bracket is visible exactly on ticks where `exposure` is true.
- The caption says tiles are ordered for reading, not tracked.
- No engine change unless step 7 is chosen; if it is, golden stores are
  re-accepted in the same commit.
- PhysicsFleet passes the SVG contrast check in light and dark.

## Effort estimate with reasoning

**M (3 to 5 hours).** One pure helper with tests, one drawing change inside
an existing region, a legend and a browser pass over three scenarios. No
model work.

## Risks

- Readers may read tile positions as identities ("node 3 is always behind").
  The caption and the per-tick reordering rule address this; if it still
  misleads, the fallback is proportional segments instead of tiles.
- Fleets of hundreds of sites make tiles tiny on mobile; bucketing at 48
  keeps them at least about 1.8 map units wide.

## Status history

- 2026-12-06: Proposed. `FleetView.tsx`, `anatomy.py`, `models.py` and
  `engine.py` read on `add-ai-factory-twins` at `8a5be8a`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/nodeTiles.ts and its tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
