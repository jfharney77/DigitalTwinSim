# DCI-134 Repartition or wait in NvidiaMIG: the layout change that would end instance 2's queue, what draining the instances it touches costs, and why the twin's own 30-minute backlog is too short to pay for it

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

On the `saturate` step instance 2 asks for 500 units and its 2g.20gb
instance delivers 200, while 210 units sit idle in the other three
instances. The twin's answer is "that is isolation working". The
administrator's question is the next one: should I change the layout? MIG
can give instance 2 a bigger slice, but only by destroying and recreating
every instance whose memory span the new layout touches, and those
instances must be idle first.

This item adds `NvidiaMIG/backend/app/repartition.py`, a pure function that
takes the current layout, each tenant's demand, a drain time T_d and an
expected duration H for the new demand, enumerates the layouts
`planner.fits` accepts, and answers "repartition to X" or "wait", with the
break-even H. On the twin's own numbers:

| Option | New layout (profile at memory slice) | Tenants drained | Delivered after | Gain per unit time | Drain loss | Break-even H (one way) | With the return trip |
|---|---|---|---|---|---|---|---|
| A | 4g.40gb@0 (tenant 2), 2g.20gb@4 (tenant 3), 1g.20gb@6 (tenant 4); tenant 1 evicted | 1, 2 | 400 + 140 + 28 = 568 | +78 | 322 · T_d | 4.13 T_d | 6.05 T_d |
| B | 2g.20gb@0 (tenant 1), 2g.20gb@2 (tenant 3), 3g.40gb@4 (tenant 2); tenant 4 evicted | 2, 3, 4 | 122 + 140 + 300 = 562 | +72 | 368 · T_d | 5.11 T_d | (larger) |
| Wait | unchanged | none | 490 | 0 | 0 | — | — |

Option A wins because it touches only the two lowest memory spans, leaving
instances 3 and 4 running. The return trip (putting tenant 1 back when the
backlog ends) costs another drain of tenant 2's 150 units, so the round
trip pays only if the backlog lasts more than 472/78 ≈ 6.05 drain times.
With a 10-minute drain (an estimate: drain, destroy, create, restart) that
is about 61 minutes. The twin's `saturate` stage lasts 30 minutes (elapsed
120 s to 1,920 s), so the right answer in the twin's own story is to wait;
with a 5-minute drain the two are about even.

## Motivation

- The twin explains isolation and stops at the moment an operator has to
  decide something. The decision has a clean, checkable rule, and the twin
  already holds every input (`planner.fits`, `PLACEMENTS`, demands,
  sizes).
- "Only the instances whose span changes must be idle" is in the twin's
  own anatomy and catalog text (H100: affected instances idle, the rest
  keep running), and it is exactly what makes option A cheaper than B.
- DCI-049 (Implemented) answers "does this mix fit and in what order";
  nothing answers "is changing it worth it". DCI-131 draws the queue; this
  item says what to do about it.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaMIG/backend/app/planner.py`: `fits`, `check`, `free_slices`,
  `lowest_start`, `first_fit`, `plan`, `why_not`, `stranded`. Both layouts
  above pass `fits` (checked by running it).
- `NvidiaMIG/backend/app/anatomy.py`: `LAYOUT` (2g.20gb at 0, 2 and 4;
  1g.20gb at 6), `PROFILES`, `PLACEMENTS` (4g.40gb only at 0, 3g.40gb at
  0 or 4, 2g.20gb at 0, 2, 4), the stat "Reconfiguring: affected instances
  must be idle; not kept across reboot".
- `NvidiaMIG/backend/app/engine.py`: demand and delivered units per step;
  `saturate` demand [122, 500, 140, 28], delivered [122, 200, 140, 28].
- No module computes a drain cost or compares layouts by delivered work.

## Proposed design

- `affected(old, new)`: the old instances whose (profile, start) is not in
  the new layout; a tenant keeps its instance only when both are equal.
- `delivered(layout, assignment, demand)`: Σ min(demand, size) over
  assigned tenants, using the engine's `UNITS_PER_SLICE`.
- `options(layout, demand, max_evict=1)`: enumerate assignments of
  tenants to layouts that `fits` accepts, at most `max_evict` tenants left
  without an instance (an eviction is shown as such, never hidden), and
  return gain, drain loss and break-even H for each, one way and round
  trip.
- `advice(layout, demand, t_drain_min, horizon_min)`: the best option if
  its round-trip break-even is below the horizon, else "wait", with the
  numbers.
- Constants: `DRAIN_MINUTES = 10` as an estimate with its reasoning
  (NVIDIA publishes no figure; it depends on the workload's checkpointing),
  and a slider in the plan panel.
- The `saturate` step's narration gains one sentence from `advice`, and
  `PlanPanel` gains a small table like the one above. The engine's trace
  and digest do not change.

## Implementation steps

1. Write `repartition.py` (pure, AST-checked like `planner.py`) with tests:
   `affected` on the two layouts above (tenants {1, 2} and {2, 3, 4}), the
   pinned table, break-even 4.13 and 6.05 T_d for option A, and "wait" at
   T_d = 10 min, H = 30 min.
2. Add the `options` enumeration with a test that every returned layout
   passes `fits` and that no option silently drops a tenant.
3. Expose `/api/repartition` and draw the table in `PlanPanel` with the
   drain-time slider.
4. Add the narration sentence and the explain text; run the twin's tests,
   golden digest and build.

## Acceptance criteria

- The pinned table is reproduced exactly from the engine's `saturate`
  demands.
- `advice` says "wait" at T_d = 10 min and H = 30 min, and "repartition
  to A" when H exceeds 6.05 T_d.
- Every option shown passes `planner.fits`; evicted tenants are named.
- The engine's golden digest is unchanged.

## Effort estimate

M (about 5 hours). Small pure functions over tables the twin already has,
one endpoint and one panel table; the enumeration is tiny (four tenants,
seven SM slices).

## Risks

- The drain time is an estimate and dominates the answer. Keep it a
  visible input, not a hidden constant.
- Real schedulers can migrate a tenant to another GPU instead of evicting
  it; the twin has one GPU, so eviction is the honest within-twin choice.
  Say so next to the table.
- `PLACEMENTS` for H100 are the A100's printed placements, as the planner's
  docstring says; options inherit that caveat.

## Status history

- 2026-12-08: Proposed (16:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing repartition.py, repartition_view.py and RepartitionPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
