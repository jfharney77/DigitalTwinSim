# DCI-124 The rebalance in DellObjectScale has a duration and an order: 320 TB to move, and moving one chunk's fragments together halves the time each chunk spends at the lower tolerance

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

DellObjectScale's rebalance step doubles the cluster from 8 to 16 nodes,
moves 30,000,000 of the 60,000,000 fragments, changes no key, and raises
the node losses every chunk survives from 2 to 4. In the trace this
happens in one step. In a real cluster it takes as long as it takes to
copy the moved fragments, and during the move every chunk whose fragments
have not all landed still survives only 2 node losses.

This item gives the step a duration and an order. The moved data is
30,000,000 × 128 MB / 12 = 320 TB, 40 TB out of each old node and 40 TB
into each new one. At an illustrative 500 MB/s of rebalance bandwidth per
new node the move takes 22.2 hours. The order then decides the exposure,
measured as the average time a chunk spends at tolerance 2 after the move
starts:

| Order | Mean exposure per chunk | At 500 MB/s per node |
|---|---|---|
| By fragment index (all 9th fragments, then all 10th, ...) | 15/16 T | 20.8 h |
| Random (independent workers) | 8/9 T | 19.8 h |
| By chunk, 8 chunks at a time | T/2 | 11.1 h |

A chunk is protected only when all eight of its moved fragments have
landed. Moving them together finishes chunks steadily from the first hour;
any order that interleaves chunks leaves nearly all of them waiting
almost until the end: index order finishes no chunk before seven
eighths of the move is done.

## Motivation

- The twin's lesson for growth is "data moves, the key does not". The
  honest second half is "and moving it takes time, during which the old
  protection holds". One step hides both.
- The ordering result is a small, real scheduling insight with a closed
  form: with equal work per chunk and a fixed total rate, finishing chunks
  one batch at a time minimises mean completion time (shortest processing
  time first, all jobs equal), while random order gives the expected
  maximum of eight uniform order statistics, 8/9 of the whole.
- It pairs with DCI-121, which draws the moving half.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellObjectScale/backend/app/engine.py`: `CHUNK_MB = 128`,
  `DATA_FRAGMENTS = 12`, `CODING_FRAGMENTS = 4`; `placement(chunk, nodes)`
  deals fragments round the nodes; `fragments_moved(chunk, 8, 16)` is 8
  for every chunk (fragments 9 to 16, each moving from node i to node
  i + 8); `node_losses_tolerated(8)` is 2 and `(16)` is 4.
- The trace's `rebalance` step (step 9, `T_REBALANCE = 365 days`) sets
  `nodes = 16`, `fragmentsMoved = 30,000,000`, `keysChanged = 0` and
  `nodeLossesTolerated = 4` at once. Its `cycleCost` is not the listing's,
  which stays the unique longest stage.
- The README's "Sourced" list names Smart Rebalance (4.0) as Dell's
  mechanism. Dell publishes no rebalance rate or order that the twin
  cites; both are this item's illustration.
- Checked by script against the engine: a batch of eight consecutive
  chunks moves exactly 8 fragments out of each of nodes 1 to 8 and 8 into
  each of nodes 9 to 16, so chunk-ordered batches keep every node equally
  busy; a 2,000-chunk Monte Carlo of random order gives a mean completion
  fraction of 0.892, against 8/9 = 0.889.

## Proposed design

1. **`DellObjectScale/backend/app/rebalance.py`** (pure):
   - `moved_tb(chunks, before, after)` from the fragment count and size;
   - `duration_h(moved_tb, new_nodes, mb_s_per_node)`;
   - `exposure_fraction(order)` returning 15/16, 8/9 and 1/2 for
     `"index"`, `"random"` and `"chunk"`, with the general forms
     (2m − 1)/(2m), m/(m + 1) and 1/2 for m moved fragments per chunk;
   - `protected_fraction(order, x)`: the share of chunks at tolerance 4
     when a fraction x of the moves is done: 0 until x = 7/8 and then
     8·(x − 7/8) for `"index"` (chunks finish only as the 16th fragments
     land), x⁸ for `"random"`, and x for `"chunk"`.
2. **A constant with its honesty label**: `REBALANCE_MB_S_PER_NODE = 500`,
   `estimated=True`, "illustrative; Dell publishes no Smart Rebalance
   rate". The lesson (the ratio) does not depend on it.
3. **Trace**: keep step 9 as it is, and add `rebalanceHours`,
   `rebalanceOrder` and `exposureHours` to `ObjectState` on that step,
   computed by `rebalance.py`. A use-case card ("growing a 480 TB
   training lake") states the duration and the order's effect.
4. **Optional chart**: `protected_fraction` against elapsed hours for the
   three orders, declared in `viz.py` as a static chart beside the trace.

## Implementation steps

1. Write `rebalance.py` with tests: 320 TB for the trace's chunks; 40 TB
   per node; 22.2 h at 500 MB/s; exposure 15/16, 8/9, 1/2; `protected_fraction`
   monotone and ending at 1 for every order; the closed forms checked
   against a seeded event simulation of 2,000 chunks (random within
   ±0.01, chunk-major and index-major exact).
2. Add the three fields to `models.py` and `types.ts`, emitted only on the
   rebalance and later steps; update the golden digest with a note.
3. Add the counter lines and the use-case card; add the static chart if
   `viz.py`'s `ChartSpec` accepts non-trace series, otherwise compute it
   into the response.
4. Add a catalog option under "growing the cluster": "rebalance order
   (illustrative)".

## Acceptance criteria

- The rebalance step reports 320 TB moved and, at the default rate, 22.2
  hours, with the rate labelled illustrative wherever it appears.
- For the three orders the reported mean exposure is 20.8, 19.8 and 11.1
  hours, and the event simulation agrees within the stated tolerances.
- `keysChanged` stays 0 and `nodeLossesTolerated` is 4 after the step;
  the listing remains the unique longest stage.

## Effort estimate

M (3 to 5 hours): one pure module with closed forms and a seeded
cross-check, three trace fields and one card. The mathematics is short and
already checked by script.

## Risks

- The twin's round-robin placement is its own illustration; Dell does not
  publish ObjectScale's placement or its rebalance scheduler. The item
  must say that the 1/2 versus 8/9 result is a property of the model's
  orders, not a claim about Smart Rebalance's behaviour.
- Tolerance 2 during the move is not a risk figure. Turning chunk-hours at
  lower tolerance into a loss probability needs a node failure rate and
  repair model, which is DCI-008's job; link to it rather than invent one.
- A real rebalance competes with foreground traffic; a fixed per-node rate
  ignores that.

## Status history

- 2026-12-08: Proposed (catalog update 2026-12-08 08:00 ET).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing rebalance.py, RebalancePanel.tsx and rebalanceChart.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
