# DCI-090 Restore order in PhysicsResilience: bring the systems back one by one, most valuable per hour of pipe first, and the same 62-hour restore costs a quarter as much downtime

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsResilience restores the whole estate as one block: RTO = decision
hours + estate TB ÷ restore pipe, and everything comes back at the end.
In `rto-surprise` that is 6 h + 55.6 h = 61.6 h, during which nothing
works. Real recoveries restore in order: identity first, then the systems
that lose the most money per hour, and the business is mostly running
long before the last terabyte lands.

This item splits the estate into a handful of named systems with sizes,
an hourly cost of being down and dependencies, schedules the restore pipe
over them, and reports a recovery curve (share of the business back
against time) and the weighted downtime it implies. The ordering rule is
the classic one for a single shared resource (Smith's rule: highest cost
per hour of pipe first, after dependencies), it is provably optimal here,
and it is short enough to show in the explain card. The lesson the
scenario draws: the pipe and the 62 hours do not change, but restoring in
the right order cuts weighted downtime by about three quarters, and
sharing the pipe among everything at once is worse than any sensible
order.

## Motivation

- The twin's RTO lesson stops at "bandwidth divides the larger term".
  The next question every recovery plan answers is "in what order", and
  the twin has no way to ask it.
- The result is exact and surprising: with the same pipe and the same
  total time, the order alone moves the cost by a factor of almost four,
  and splitting the pipe across all systems in parallel (what an
  unplanned restore often does) roughly doubles the cost of the best
  order.
- It turns the single "outage hours" number into a curve, which is how
  recovery objectives are actually written (tier 1 back in hours, tier 3
  in days).

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsResilience/backend/app/models.py` `ResilienceConfig`:
  `estate_tb` (200), `restore_gbps` (1.0), backup and vault settings; no
  notion of systems inside the estate. `SimState` has `restoring`,
  `restore_progress_pct`, `rto_hours`, `decision_hours`,
  `transfer_hours`, `restore_stage`, `outage_hours`, `recovered`.
- `engine.py` `attempt-restore`: `decide_h = C("decision_hours")` (6,
  estimate), `move_h = estate_tb × 1000 / (restore_gbps × 3600)`, one
  `restore_done_h`.
- `presets.py` `rto-surprise`: VAULTED, incident at h100, contain h110,
  restore h120; narration "6 h deciding … ≈ 55.6 h moving data ≈ 61.6 h".
- `ResilienceView` draws the estate as one block (DCI-056, Proposed,
  draws copies and the gap; it does not split the estate).

## Proposed design

### Data model

`ResilienceConfig.systems: list[System] | None = None` (None keeps
today's single block). `System`: `id`, `name`, `tb`, `cost_per_h` (in
"units per hour", a relative weight the user sets; not money claimed for
any business), `needs: list[str]`. Validation: sizes sum to `estate_tb`
(the remainder becomes an "everything else" system with cost 0),
dependencies form a DAG, every `needs` id exists.

`restore_order: Literal["as-planned", "largest-first", "shared"] =
"as-planned"`.

### Algorithm

The pipe is one machine; system j takes p_j = tb_j × 1000 / (gbps ×
3600) hours; completion C_j is the time it comes back; cost = Σ w_j C_j.

- **as-planned:** Smith's rule with precedence: repeatedly pick, among
  systems whose `needs` are all restored, the one with the largest w/p.
  For a forest of dependencies in which every system needs only the root
  (the shipped preset), this is optimal: the root must go first, and
  after it an exchange argument shows any adjacent pair out of w/p order
  can be swapped to lower the cost. For general DAGs the greedy is not
  always optimal (1|prec|ΣwC is NP-hard); the twin computes the true
  optimum by brute force when there are at most 8 systems, reports both,
  and flags when they differ.
- **largest-first:** the same precedence, ordered by p descending.
- **shared:** after the root, every ready system gets an equal share of
  the pipe (processor sharing), the common default when every restore
  job is started at once.

Each policy emits per-system `back_at_h`, a `recovered_weight_pct` per
tick and `weighted_downtime` (Σ w_j C_j, from the restore order, with
decision hours included).

### Worked numbers

Preset `ordered-recovery`: the 200 TB VAULTED estate at 1 GB/s with 6 h
deciding, split illustratively into identity 2 TB (cost 5), ERP 20 TB
(40), email 30 TB (10), file shares 100 TB (4), analytics 48 TB (1), all
needing identity. Weights are scenario inputs chosen to make the lesson
visible, not data about any company. Times from the restore order:

| Policy | Identity | ERP | Email | Files | Analytics | Σ w·C |
|---|---|---|---|---|---|---|
| Today (one block) | 61.6 | 61.6 | 61.6 | 61.6 | 61.6 | 3,693 |
| Largest first | 6.6 | 61.6 | 56.0 | 34.3 | 47.7 | 3,240 |
| Shared pipe | 6.6 | 28.8 | 37.1 | 61.6 | 47.1 | 1,848 |
| As planned (w/p) | 6.6 | 12.1 | 20.4 | 48.2 | 61.6 | 976 |

Brute force over all orders agrees with the w/p order (976.1). Under the
planned order 75 % of the weight is back at 12.1 h and 92 % at 20.4 h;
the last system still lands at 61.6 h, so the RTO the twin prints today
is unchanged and the outage the business feels is not.

## Implementation steps

1. `PhysicsResilience/backend/app/restore.py` (pure): `schedule(systems,
   gbps, decide_h, policy) -> list[(id, start_h, back_at_h)]`,
   `weighted_downtime()`, `brute_force_best()` (n ≤ 8), with tests: the
   table above to one decimal; the exchange property (swapping any
   adjacent out-of-order pair never lowers cost in the preset); the
   one-block case reproduces today's 61.6 h; total time is invariant
   across policies.
2. Engine: with `systems` set, `attempt-restore` uses the schedule;
   `rto_hours` stays the last completion; new fields as above. Every
   existing trace unchanged when `systems` is None (digest test).
3. Preset and guided scenario `ordered-recovery` (A/B compare across
   policies), explain entry with the exchange argument at three levels.
4. A small strip in `Instruments`: the recovery curve for the chosen
   policy with today's single step as a ghost.

## Acceptance criteria

- With `systems` unset no trace changes.
- The four-row table is reproduced by tests; brute force agrees on the
  preset; the UI says when greedy and brute force differ on a custom DAG.
- Weights are labelled as the user's inputs everywhere they appear.
- A corrupt-first restore (the existing penalty path) re-runs the
  schedule from the penalty time, with a test.

## Effort estimate with reasoning

M (4 to 6 hours): the scheduler is about a hundred lines with brute force,
the engine change is local to `attempt-restore`, and the strip reuses the
existing chart component. The narration at three levels is the rest.

## Risks

- Readers may take the weights as data. They are inputs, shown as such,
  and the lesson (order changes the area under the curve, not the end
  time) holds for any weights that differ.
- Real restores are not one pipe: some systems restore from different
  targets in parallel. The single-pipe case is the one the twin already
  models; a multi-pipe version is a follow-up, named in the README.
- Dependencies in real estates are messier than one root; the brute-force
  check keeps the twin honest for small custom graphs.

## Status history

- 2026-12-06: Proposed. `models.py`, `engine.py`, `constants.py` and
  `presets.py` read on `add-ai-factory-twins` at `8a5be8a`; the table was
  computed with a short script, and brute force over all 24 orders after
  identity confirmed the w/p order.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/restore.py, frontend restore.ts and RestoreStrip.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
