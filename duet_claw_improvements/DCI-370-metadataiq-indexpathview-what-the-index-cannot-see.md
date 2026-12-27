# DCI-370 Draw what the index cannot see on DellPowerScaleMetadataIQ's IndexPathView: a wedge beside each cluster that fills at its own change rate while the index ages (Amsterdam 5, Austin 8 and Singapore 2 thousand entries a minute, so 140, 224 and 56 thousand unseen changes when the answer comes 28 minutes after its snapshot), an age clock on the index, and the 310-minute first build as a bar the slowest cluster sets

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

The MetadataIQ twin's honest cost is that the index is never current:
`changes_not_in_index = change rate × index_age`. The trace carries the
fleet total (4,650 thousand after the first build, 60 thousand four
minutes after a cycle, 420 thousand when the answer comes), but the map
shows nothing of it, and nothing says which cluster the missing changes
are on. This item draws a per-cluster wedge of unseen changes, an age
clock on the index node, and the first build's length as a bar set by the
slowest cluster.

## Figures from the trace (engine.py on `add-ai-factory-twins`, `simulate()`)

Run here with the twin's own engine at `5f368ec`. Per-cluster figures are
rate × age, which is what the engine sums.

| Step | Index age (min) | Amsterdam (5 k/min) | Austin (8 k/min) | Singapore (2 k/min) | Fleet (engine) |
|---|---|---|---|---|---|
| 4 baseline done | 310 | 1,550 k | 2,480 k | 620 k | 4,650 k |
| 6 after a cycle | 4 | 20 k | 32 k | 8 k | 60 k |
| 7 drift | 26 | 130 k | 208 k | 52 k | 390 k |
| 9 answer | 28 | 140 k | 224 k | 56 k | 420 k |
| 10 steady | 4 | 20 k | 32 k | 8 k | 60 k |

First build, `baseline_minutes = ceil(entries / 3,000 k per minute)`:
Amsterdam 420,000 k entries, 140 min; Austin 260,000 k, 87 min; Singapore
930,000 k, 310 min. The stage is 310 minutes because Singapore, the
quietest cluster, is the largest.

So the two clusters swap roles: Singapore sets how long you wait for the
index at all, and Austin, the smallest, holds more than half of what the
index cannot see once it runs (224 of 420 thousand at the answer).

## Motivation

The twin's narration says "as of 28 minutes ago", and a reader takes that
as one number for the fleet. Drawn per cluster, the same age means very
different blind spots, which is the question a person asking about render
output (Austin) needs answered before trusting the result.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `DellPowerScaleMetadataIQ/backend/app/engine.py`: `CLUSTERS` with
  `files_k`, `dirs_k`, `changes_per_minute_k` (5, 8, 2);
  `EXPORT_RATE_K_PER_MIN = 3_000`; `baseline_minutes(c)`; `index_age()`;
  trace fields `index_age_minutes` and `changes_not_in_index_k` (fleet
  only).
- `frontend/src/components/IndexPathView.tsx` (250 lines): regions and
  links from `anatomy.py`, export hops lit while both ends are active.
  No age, no per-cluster backlog.
- DCI-328 (export cadence) and DCI-245 (index host risk) change the
  model, not this view; this item draws the existing model only.

## Proposed design

1. **Data.** Add `changes_not_in_index_by_cluster_k: dict[str, int]` to
   `IndexState` (rate × age per cluster, `None` before the first build),
   with a test that its values sum to `changes_not_in_index_k` on every
   step. Additive; golden digests that hash the whole state are updated
   with a note.
2. **Wedge.** Beside each cluster's namespace region, a wedge whose area is
   proportional to its unseen changes on a shared scale (the step-4 fleet
   total as full), labelled in thousands. A cluster with the largest wedge
   gets the label "most of what the index cannot see".
3. **Age clock.** On the index region, a small dial: minutes since the
   snapshot last fully transferred, with a tick at one cycle's length so
   "never 0" is visible.
4. **First-build bar.** On the baseline steps, three bars (140, 87, 310
   minutes) with the slowest marked as setting the stage.
5. All three behind an optional prop, so the tour draws as before.

## Implementation steps

1. Engine field and test (sum equals the fleet counter; zero-age steps
   give zeros; values match the table).
2. `frontend/src/blindWedges.ts` (pure) with Vitest cases for the table.
3. Draw wedges, dial and bars in `IndexPathView`; wire the prop on the
   trace page.

## Acceptance criteria

- Per-cluster values match the table and sum to the engine's fleet
  counter on every step.
- At step 9 Austin's wedge is labelled the largest (224 k of 420 k).
- The baseline bar marks Singapore (310 min).
- Default render and every other engine field unchanged.

## Effort estimate

M (3 to 5 hours): one additive field with a test, one pure helper and an
SVG layer on an existing data-driven view.

## Risks

- The three clusters are drawn cycling together (the engine says so); a
  per-cluster schedule (DCI-328) would give each its own age, and the
  wedges should then read per-cluster ages, which this design allows.
- Change rates are the twin's illustrative values; the drawing carries
  the same label.

## Status history

- 2026-12-16: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Trace run here with the repo's `twinkit` at `5f368ec`;
  per-cluster splits computed from the engine's rates and ages.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
