# DCI-104 Two checkpoint intervals for one workload in NvidiaRunAI: about every half hour while it borrows GPUs, about once a day while it runs inside its quota

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-07

## Summary

NvidiaRunAI's one real cost is the evicted sweep's work since its last
checkpoint: 25 minutes × 8 GPUs = 200 GPU-minutes. Every workload in the
twin checkpoints at a fixed interval (45 or 60 minutes) and the writes are
free. Both choices hide the lesson the README points at when it says
evictions are "the same arithmetic" as PhysicsAIFactory's hardware
failures: the right interval is Young's `τ* = √(2 δ M)`, with `δ` the time
to write a checkpoint and `M` the mean time between interruptions. A
workload running over quota can be reclaimed at any moment, so its `M` is
hours; the same workload inside its quota is only interrupted by hardware,
so its `M` is months. With the twin's own numbers that is about 32 minutes
against about 20 hours, a forty-fold difference, and the interval should
change the moment a workload crosses its quota line.

## Motivation

Teams that adopt borrowing usually keep the checkpoint habit they had
before, and pay for it twice: borrowers lose more work at each reclaim than
they need to, and in-quota jobs spend a few percent of their GPU time
writing checkpoints that protect against almost nothing. The twin already
has every input except the write cost; the lesson is one formula and a
switch.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaRunAI/backend/app/engine.py`: `_DEMAND` gives each training
  workload `checkpoint_interval_minutes` (60, except the sweep's 45);
  `checkpointed(progress, interval)` keeps `progress // interval ×
  interval`; nothing charges time for writing a checkpoint. The eviction
  at 14:10 finds the sweep at 250 minutes of progress with its last
  checkpoint at 225.
- `PhysicsAIFactory/backend/app/validation.py`: `optimal_checkpoint_min`
  computes `√(2 · t_ckpt · MTBF_cluster)` with `MTBF_cluster =
  gpu_mtbf_h / n` and `gpu_mtbf_h` defaulting to 50,000 h
  (`models.py`, illustrative).
- No twin applies Young's interval to preemption.

## Proposed design

The waste rate of a workload that checkpoints every `τ` minutes, spends
`δ` minutes per write, and is interrupted at mean interval `M`:

    w(τ) = δ/τ + τ/(2M)        (writing, plus expected lost work)

minimised at `τ* = √(2 δ M)` where both terms equal `√(δ / 2M)`.

Two values of `M` per workload:

- **Borrowing:** `M_b`, the mean time a borrower runs before a reclaim. The
  twin's day has one reclaim against the sweep's 250 minutes over quota, so
  `M_b = 250 min` is the day's own estimate (one event; labelled as such),
  and a slider lets the reader change it.
- **In quota:** only hardware interrupts it, `M_h = gpu_mtbf_h / g` with
  PhysicsAIFactory's 50,000 h and `g` the workload's GPUs.

With an illustrative `δ = 2 min` (new constant, marked estimated):

| Workload state | M | τ* | Waste at 45 min | Waste at 60 min | Waste at τ* |
|---|---|---|---|---|---|
| Borrowing (the sweep) | 250 min | 31.6 min | 13.4 % | 15.3 % | 12.7 % |
| In quota, 8 GPUs | 6,250 h | 1,225 min (20.4 h) | 4.5 % | 3.3 % | 0.33 % |
| In quota, 4 GPUs | 12,500 h | 1,732 min (28.9 h) | 4.5 % | 3.3 % | 0.23 % |
| In quota, 2 GPUs | 25,000 h | 2,449 min (40.8 h) | 4.5 % | 3.3 % | 0.16 % |

Two readings. The borrower gains about one point of waste by moving from 45
to 30 minutes; the large saving is on the in-quota side, where every
training job of the day spends about 3.3 % of its GPU time writing hourly
checkpoints against an optimum of a few tenths of a percent. And for the
in-quota jobs `τ*` is longer than the jobs (540 to 900 minutes), so the
honest answer is "checkpoint at the end, and when told to stop", which
Run:ai's 30-second save-on-exit default already covers.

Engine changes, behind `checkpoint_policy = "fixed"` (today, default) and
`"young"`:

- `CHECKPOINT_WRITE_MINUTES = 0` under `fixed` (today's trace unchanged);
  2 under `young`, charged to the workload's own GPU-minutes as a new
  `checkpointing` term so the ledger reads
  `allocated == useful + lost + terminating + checkpointing`.
- Under `young`, each training workload's interval is recomputed when it
  starts or moves across its quota line: `τ*` from `M_b` while any of its
  GPUs is over quota, from `M_h` otherwise, rounded to whole minutes and
  capped at its remaining work.
- `WorkloadState` gains `checkpointIntervalMinutes` (already in the job
  info, now per step), `interruptMean` and `wasteRate`.

What the twin's day shows under `young`: the sweep borrows from 10:00 with
a 32-minute interval (rounded from 31.6). By 14:10 it has spent 250
minutes on its GPUs, seven of its writes (14 minutes) among them, so its
progress is 236 minutes, its last checkpoint is at 224, and it loses
12 minutes × 8 = 96 GPU-minutes against today's 200, plus 112 GPU-minutes
spent writing. The single eviction is one draw; the expected loss is
`τ/2`, 16 minutes against 22.5. The tour should give the expected figures
and say the day's 96 is one draw, rather than present it as the saving. At 18:00 the sweep resumes inside its quota
and its interval jumps to the end of its work.

## Implementation steps

1. Add `CHECKPOINT_WRITE_MINUTES` and `M_b` as estimated constants with
   their basis; import `gpu_mtbf_h`'s default from PhysicsAIFactory's
   model by value, with a cross-twin fact entry so DCI-015's check keeps
   them equal.
2. Write `young_interval(delta, m)` and `waste_rate(tau, delta, m)` in a
   small module, tested: the optimum equalises the two terms; the table
   above reproduces to 0.1 %.
3. Add `checkpoint_policy`; under `fixed` the golden digest is unchanged.
   Under `young`, pin the sweep's 32-minute interval, the 96 GPU-minute
   loss and the interval switch at 18:00.
4. Add the `checkpointing` ledger term and extend the GPU-minute identity
   test to both policies.
5. A `LedgerTable` column for each workload's interval and waste rate,
   and one tour beat on the eviction step.

## Acceptance criteria

- Default trace and golden digest unchanged.
- Under `young`, every training workload's interval equals `τ*` for its
  current state, rounded, on every step, and changes on the step its
  quota status changes.
- The ledger identity holds with the new term, interval by interval.
- The UI states that `δ`, `M_b` and `gpu_mtbf_h` are estimates and that
  the day contains one reclaim.

## Effort estimate with reasoning

M, about 4 to 5 hours. One closed-form module with tests, one policy flag
in an engine whose ledger already tracks lost GPU-minutes, one new ledger
term, and a table column. The model is short; the work is keeping today's
trace untouched under the default.

## Risks

- `M_b` from one event is weak; a slider and the label are the honest
  remedy. Real reclaim rates depend on owners' demand, which the twin
  scripts.
- Young's first-order formula assumes `δ ≪ M`; it fails for borrowers if
  `δ` approaches `M_b`. Use Daly's higher-order form if a slider can make
  `δ / M_b` exceed about 0.1, and test the switch.
- Changing an interval mid-run implies the framework supports it; the
  twin should say that some training stacks fix the interval at launch.

## Status history

- 2026-12-07: Proposed. `engine.py` and PhysicsAIFactory's
  `validation.py` and `models.py` read on `8a5be8a`; the table computed
  with a short script.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing checkpointing.py, checkpoint_day.py and CheckpointPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
