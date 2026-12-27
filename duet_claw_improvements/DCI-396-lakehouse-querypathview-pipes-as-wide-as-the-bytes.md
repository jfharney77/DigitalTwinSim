# DCI-396 Draw the bytes on DellDataLakehouse's QueryPathView: each source's scan path as wide as the gigabytes it moves (48, 0.32 and 90 GB), a stay-home bar beside each source for what never left (4,752, 19.68 and 0 GB), and the 4,910 GB warehouse copy as a dashed bar that stays empty, so the CSV table's fat pipe on 1.8 % of the data reads at a glance

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`DellDataLakehouse`'s one idea is a ledger: of 4,910 GB at rest across
three sources, 138.32 GB crosses the network, and the CSV table, 1.8 % of
the bytes at rest, is 65 % of the bytes moved. The trace and the counters
carry those numbers, but `QueryPathView` draws every worker's scan path to
every source as the same thin line. A reader has to read the counters to
see the lesson the map could show.

This item makes the map carry the ledger:

1. **Pipes as wide as the bytes.** Once a source has been scanned, its
   scan paths across the network strip are drawn with a total width
   proportional to that source's `movedGb` (linear scale, 90 GB = the
   widest pipe the layout allows, with a hairline minimum so PostgreSQL's
   0.32 GB stays visible and labelled). Before the scan step the paths stay
   as they are today.
2. **A stay-home bar beside each source.** A thin vertical bar on each
   source block, split into "left at source" (pruned or filtered, never
   read across the network) and "moved", on a shared log scale because the
   at-rest sizes span 20 GB to 4,800 GB:

   | Source | At rest | Left at source | Moved | Share of moved |
   |---|---|---|---|---|
   | Iceberg orders | 4,800 GB | 4,752 GB | 48 GB | 34.7 % |
   | PostgreSQL customers | 20 GB | 19.68 GB | 0.32 GB | 0.2 % |
   | CSV returns | 90 GB | 0 GB | 90 GB | 65.1 % |

   The CSV bar is solid "moved" from top to bottom: the picture of "no
   pushdown".
3. **The copy that is never made.** The existing dashed `ghost` region
   (`warehouse-copy`) gains an empty dashed bar labelled 4,910 GB, and it
   stays empty on every step because `copiedToWarehouseGb` is 0. The hero
   counter becomes a shape.

All three come from data the response already carries (`ledger[]` with
`atRestGb` and `movedGb` per source, and `warehouseCopyAvoidedGb`), so no
backend change is needed.

## Motivation

- The twin's strongest fact (65 % of the traffic from 1.8 % of the data)
  is a ratio of two widths. A uniform line hides it.
- The same lesson already lands visually in sibling twins: DCI-081 draws
  PhysicsData's pipes as wide as each stage's rate. This brings that
  grammar to the query engine without changing the trace.
- It also makes DCI-304 (rewrite the CSV table as Iceberg) visible when it
  lands: the 90 GB pipe should shrink to about 0.48 GB on the rewritten
  table without any further drawing code.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellDataLakehouse/frontend/src/components/QueryPathView.tsx` (270
  lines): data-driven renderer; scan paths are derived from region kinds
  (`SCAN_SOURCE_KINDS = ["lake", "database", "files"]`), all the same
  stroke width; the `network` strip is drawn translucent over the paths;
  the `ghost` region is dashed. Props: `anatomy`, `active`, `selected`,
  `overlay`, `captions`, tour `camera` and `regionLook`. No ledger prop.
- `DellDataLakehouse/frontend/src/types.ts`: `SourceLedger` has `atRestGb`,
  `rowsLeftM`, `rowsMovedM`, `movedGb`, `rowsKeptByEngineM`;
  `QueryResponse.ledger` carries one per source; `QueryState` carries
  `movedToEngineGb`, `copiedToWarehouseGb`, `warehouseCopyAvoidedGb`.
- `DellDataLakehouse/backend/app/engine.py`: `ORDERS` 24,000 M rows ×
  200 B, keep 3/36, 24 B moved per row; `CUSTOMERS` 40 M × 500 B, keep 1/5,
  40 B per row; `RETURNS` 600 M × 150 B, no pushdown. `ledger()` gives the
  table above; `LEDGER` is module-level.
- `App.tsx` renders `QueryPathView` in four places (main map, compare
  view twice, tour).

## Proposed design

- New pure module `frontend/src/bytesMarks.ts`:
  - `pipeWidths(ledger, scanned: Set<string>, maxWidth, minWidth)` returns
    a width per source id: 0 before the source is scanned, else
    `max(minWidth, maxWidth × movedGb / maxMovedGb)`.
  - `stayHomeBar(entry, scale)` returns the two segment lengths on a
    log10 scale shared across sources (`log10(1 + gb)`), so the bar is
    honest about orders of magnitude and the "moved" segment's share is
    still shown as a percentage label.
  - `scannedSources(state)` derives which sources have been scanned from
    the trace's own cumulative counters (the same rule `engine.py` uses to
    build them), so no new field is needed.
- `QueryPathView` gains optional props `ledger?: SourceLedger[]` and
  `scanned?: Set<string>`. Without them it draws exactly as today, so the
  compare view and the tour are unchanged unless they opt in.
- The worker-to-source paths for one source are drawn as a bundle whose
  total width is the pipe width, split evenly across the four workers
  (the scans are split-based and spread across workers; the JDBC source is
  one split, so its whole width goes to the one worker the trace lights).
- Labels: one per pipe ("90 GB"), placed in the network strip; the strip
  stays translucent so the pipes show through it.
- Colours from the shared palette by source kind; no new colours. The
  ghost bar uses the existing dashed stroke.
- Accessibility: each pipe gets a `<title>` ("CSV returns: 90 GB moved,
  65 % of all bytes moved") through `useAccessibleMap`'s region text.

## Implementation steps

1. Write `bytesMarks.ts` and `bytesMarks.test.mjs` (node test runner, as
   other twins' pure frontend modules do): widths 0 before scan; 48 / 0.32
   / 90 GB give 53.3 %, the minimum, and 100 % of `maxWidth`; the stay-home
   split for each source matches the table; the CSV bar has no "left"
   segment.
2. Add the optional props to `QueryPathView`, draw the bundles, bars and
   the ghost bar; keep the default render byte-identical (snapshot the SVG
   before and after with props absent).
3. Pass `ledger` and `scanned` from `App.tsx` on the main map only.
4. Update `smoke.json` if it lists the map's elements; run `npm run build`
   and the backend tests (unchanged).
5. Add one sentence to the README's "What it shows" section.

## Acceptance criteria

- With props absent, the map renders exactly as before.
- On the step after the CSV scan, the CSV pipe is the widest and visibly
  about twice the Iceberg pipe; PostgreSQL's pipe is a labelled hairline.
- Each source's stay-home bar matches the ledger to two decimals in its
  title text; the CSV bar has no "left at source" segment.
- The warehouse ghost bar is empty on every step and labelled 4,910 GB.
- `bytesMarks.test.mjs` passes; `npm run build` passes.

## Effort estimate

M (about 4 to 5 hours). The data is all in the response already; the work
is one pure module with tests, one renderer change behind optional props,
and checking the layout at the twin's small map size (the README notes the
map is drawn at 105 × 73 units, so label placement needs care).

## Risks

- Width on a linear scale makes PostgreSQL invisible without the hairline
  minimum; the label must carry the true number so the minimum does not
  mislead.
- A log scale on the stay-home bars is easy to misread; the percentage
  label on the "moved" segment is the guard.
- The scans are drawn one after another in the trace while a real engine
  runs them concurrently (the README says so); the pipes appear per scan
  step, which follows the trace, not real timing.

## Status history

- 2026-12-17: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Ledger figures computed from `engine.py` on `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
