# DCI-394 What protection costs in DellPowerScale: at Dell's recommended +2d:1n a four-node cluster stores 6 + 2 (25 % overhead) and six nodes store 10 + 2 (17 %), so the twin's 400 → 600 TB raw is 300 → 500 TB usable, not 300 → 450; and the twin's own 54 % after the expansion is exactly what it shows if the files keep their four-node layout, so re-protecting them would free about 32 TB and cost a rewrite of about 292 TB (estimates where marked)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`DellPowerScale` teaches that OneFS has no volumes: one namespace grows
when nodes join. Its counters are all raw capacity (`capacityTb` 400,
then 600) and a raw `usedPercent`. But OneFS protects data with
per-file erasure coding whose width depends on how many nodes there
are, so the usable share of raw capacity **grows with the cluster**.
That is the other half of the scale-out lesson, and the twin does not
show it.

Dell's protection-overhead table (Dell InfoHub, "Unstructured Data Quick
Tips — OneFS Protection Overhead", Nick Trimbee, read 2026-12-17, which
labels its percentages a rough guide that varies with small-file
counts) gives, for the recommended level +2d:1n:

| Nodes | Layout | Overhead | Usable share |
|---|---|---|---|
| 3 | 4 + 2 | 33 % | 67 % |
| 4 | 6 + 2 | 25 % | 75 % |
| 5 | 8 + 2 | 20 % | 80 % |
| 6 | 10 + 2 | 17 % | 83 % |
| 8 | 14 + 2 | 12.5 % | 87.5 % |
| 9 and up | 16 + 2 | 11 % | 89 % |

The same article says +2d:1n is the recommended level for current Gen6
configurations and the WebUI marks it "suggested", and that the stripe
never grows past 16 data units.

## What the twin's own numbers say

From `engine.py` (`add-ai-factory-twins` at `5f368ec`): four nodes,
400 TB raw, `usedPercent` 81 before the expansion; six nodes, 600 TB
raw, `usedPercent` 54 after it (and 57 at the end).

- Before: on disk `0.81 × 400 = 324 TB`. At 6 + 2 that is
  `324 × 6/8 = 243 TB` of file data, against a usable ceiling of
  `400 × 0.75 = 300 TB`. The cluster is 81 % full of raw and of usable
  alike, because overhead is proportional.
- After, if every file keeps its 6 + 2 layout: on disk still 324 TB of
  600, **54 %**: exactly the twin's figure. So the twin implicitly
  assumes no re-protection.
- After, if the files are re-protected at 10 + 2: on disk
  `243 × 12/10 = 291.6 TB`, **48.6 %**, freeing 32.4 TB of raw.
- Usable ceiling at six nodes: `600 × 10/12 = 500 TB`, against
  `600 × 0.75 = 450 TB` if the 6 + 2 layout stayed. Raw grew 1.5 ×;
  usable can grow 1.67 ×.
- AutoBalance: spreading 324 TB evenly over six nodes is 54 TB each, so
  `2 × 54 = 108 TB` lands on the two new nodes (one third of the data).
  Re-protecting reads 324 TB and writes 291.6 TB. With an assumed
  cluster background throughput of 2 GB/s (**estimate**, a parameter in
  the twin), that is about 15 h and about 40.5 h of job time; the twin
  shows the ratio (2.7 ×) as the robust fact and the hours as an
  estimate.

Whether and when OneFS restripes existing files to the wider layout
after nodes join (which job, automatic or not) is **to be confirmed**
from Dell's OneFS data-protection white paper (h10588) before the twin
states it; the item models both outcomes and labels the choice.

## Motivation

- "Add a node, get more capacity" is the twin's thesis. "Add a node, and
  each terabyte you already had gets cheaper to protect" is the part a
  buyer prices, and it falls out of numbers the twin already shows.
- A four-node cluster paying 25 % against a nine-node cluster's 11 % is
  the honest reason small OneFS clusters cost more per usable terabyte.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerScale/backend/app/models.py`: `NamespaceState` with
  `nodes`, `namespaces`, `capacity_tb` (raw), `used_percent` (of raw),
  `migrations_required`, `rebalancing`, `node_used_tb`,
  `node_capacity_tb`. No protection level, no usable capacity.
- `DellPowerScale/backend/app/engine.py`: the `stripe` step's copy says
  files are protected "with Reed-Solomon erasure coding at a per-file
  protection level"; no number. `REBALANCE_FRACTION = 0.5` closes half
  of each node's distance to the mean per rebalance state.
- `DellPowerScale/frontend/src/components/NamespaceCounters.tsx` and
  `ClusterView.tsx` show raw figures only.
- Catalog: DCI-006 (F910 twin), DCI-047 (H710 / A310 twin), DCI-087
  (PowerStore QLC) touch capacity but not OneFS protection width.

## Proposed design

- `backend/app/protection.py` (pure): the +2d:1n column of Dell's table
  as data with its source (rows 3 to 20 as published; no interpolation
  for the missing rows 11, 13, 15, 17, 19: the twin's cluster sizes are
  4 and 6), `layout(nodes) -> (data, fec)`, `usable_share(nodes)`,
  `on_disk_tb(file_tb, layout)`, and `autobalance_moved_tb(used_tb,
  old_nodes, new_nodes) = used_tb × (new − old) / new`.
- `NamespaceState` gains `protection` ("+2d:1n"), `layoutData`,
  `layoutFec`, `usableTb`, `fileTb` and `reprotected` (bool); a scenario
  field `reprotect_after_expand` (default false, which reproduces
  today's 54 %).
- Counters: "Usable 300 TB (6 + 2)" beside "Raw 400 TB"; after the
  expansion "Usable 500 TB (10 + 2)" with a note when files still sit at
  6 + 2. `ClusterView`: a thin FEC band on each node's gauge.

## Implementation steps

1. Re-read the InfoHub table live and the h10588 white paper's sections
   on restriping after node addition; cite both.
2. Write `protection.py` with tests pinning 6 + 2 and 10 + 2, 300 / 450 /
   500 TB, 243 TB, 54 % and 48.6 %, 108 TB moved, 291.6 TB rewritten
   and the 2.7 × job ratio.
3. Add the fields with `reprotect_after_expand = false` so golden traces
   are unchanged; add a `reprotect` preset.
4. Draw the usable counter and the FEC band; one lab question: "Six
   nodes, same data: why did the cluster get emptier without deleting
   anything?"

## Acceptance criteria

- Default trace byte-identical to today's.
- With `reprotect_after_expand = true` the after-expansion step reads
  48.6 % (rounded as the twin rounds) and usable 500 TB.
- The page labels the overhead as Dell's rough guide and the job hours
  as estimates, and states the restripe behaviour only as the white
  paper does.

## Effort estimate

M (2 to 6 hours): a small table module with tests, a handful of opt-in
fields, two counters and one gauge band.

## Risks

- Small files are mirrored, not striped, in OneFS, so real overhead is
  higher on small-file data; the article says so and the twin repeats
  it.
- The twin's `usedPercent` is an integer; 48.6 % rounds to 49 %, and the
  test pins the unrounded value in `protection.py`.

## Status history

- 2026-12-17: Proposed (catalog run, 08:00 ET slot, started from the
  channel). Engine figures read on `5f368ec`; Dell's overhead table read
  2026-12-17; arithmetic by hand.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
