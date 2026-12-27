# DCI-179 What one update costs in DellPowerProtectOne: one click updates both halves in one longer window, a window is invisible to a policy only if it fits in the policy's RPO minus its job's run time, and a planner that places the window between job runs

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The PowerProtect One twin's `update` phase says the platform takes "one
update, checked online or uploaded, applied in one click" across both
engines, against the counterfactual's two updates (seam 6,
`two-updates`). That is a real saving in hand-offs. It also has a cost the
twin does not state: while the one update runs, neither the scheduler nor
the protection store is available, so the jobs due in that window wait, and
the window is as long as both halves' updates together.

This item adds `window.py`, a small planner with one closed form and one
search:

- **Invisibility rule.** A policy with period T, recovery point objective
  R ≥ T and job run time d loses nothing to an update window of length W
  placed just after one of its runs if and only if **W ≤ R − d**. Otherwise
  at least one of its jobs is deferred past its RPO (or interrupted).
- **Placement search.** Given every policy's due times over a day, scan
  start times minute by minute and count RPO breaches (a job due inside the
  window and deferred more than its slack R − T) and interruptions (a job
  running when the window opens). Report the best start and the count.

With an illustrative mix (300 hourly policies, RPO 90 min, 20 min runs; 100
four-hourly, RPO 300 min, 40 min runs; 50 daily at 22:00, RPO 30 h, 3 h
runs) and estimated update times of 45 min for the scheduler half and 30
min for the store half:

| Update plan | Best placement | Breaches at best | Worst placement |
|---|---|---|---|
| Scheduler alone, 45 min | 01:20 | 0 | 850 interrupted |
| Store alone, 30 min | 01:00 | 0 | 850 interrupted |
| Both, one 75 min window | 01:00 | 300 (every hourly policy misses once) | 300 breached + 850 interrupted |

The two separate windows can each be hidden between runs; the combined
75 min window cannot, because 75 > 90 − 20 = 70. If uniformly staggered
jobs are assumed instead, the expected breaches of the 75 min window are
231.25, and placement cannot help.

## Motivation

- The twin is honest about limits elsewhere (it lists what it does not
  model). Its one-control-plane claim is a strong one; the update window is
  the counterweight a reader should see, and it turns into a usable rule
  (keep W ≤ R − d for the tightest policy, or update between runs).
- No other twin or catalog item models maintenance windows against backup
  schedules: `PhysicsDataDomain` models the backup window itself, DCI-150
  plans OpenManage Enterprise firmware windows for servers, not protection
  policies.

## Current state

- `DellPowerProtectOne/backend/app/engine.py` (on `add-ai-factory-twins`,
  head `5a22ed8`): phases `racked … update, steady`; `SEAMS` includes
  `two-updates` at phase `update`; the `update` state's copy says one
  update across both engines, policy state intact. No durations, schedules
  or RPOs exist in the twin.
- `counterfactual.py` computes consoles and hand-offs only.

## Proposed design

`DellPowerProtectOne/backend/app/window.py` (pure):

```python
@dataclass(frozen=True)
class Policy: name: str; count: int; period_min: int; rpo_min: int
              run_min: int; offset_min: int
def invisible(p: Policy, window_min: int) -> bool      # W <= R - d
def due_times(p: Policy, horizon_min=1440) -> list[int]
def cost(policies, start_min, window_min) -> tuple[int, int]  # breached, interrupted
def best_start(policies, window_min) -> tuple[int, int, int]  # start, breached, interrupted
def uniform_expectation(policies, window_min) -> float  # sum c * max(0, W - (R - T)) / T
```

- Breach: due t ∈ [s, s + W) with s + W − t > R − T (checked across
  midnight by adding 1,440 min).
- Interruption: a run [t, t + d) containing s.
- Proof of the invisibility rule (in the module docstring): place the window
  at the end of a run, s = t₀ + d. The next due time is t₀ + T. A job due at
  t₀ + T < s + W runs at s + W, deferred by s + W − t₀ − T, which is at most
  R − T iff W ≤ R − d. If W > R − d, every placement either opens during a
  run (interruption) or defers some due time by more than R − T.
- A new `update-window` scenario adds the three-row table to the `update`
  step's panel, with the separate-products counterfactual's two windows
  beside the one, and the window lengths and job durations marked as
  estimates.

## Implementation steps

1. Look for Dell's own statement of PowerProtect One update duration or
   behaviour during an update (whether jobs queue, pause or fail) in the
   launch material and the Data Manager and Data Domain upgrade guides;
   record what is found and keep the rest as estimates.
2. Write `window.py` with tests: the three-row table; `invisible` true at
   W = 70 and false at 71 for the hourly policy; `uniform_expectation`
   = 231.25 at 75 min; best start for 45 min has zero cost.
3. Add the `update-window` scenario and a small panel (`WindowPanel.tsx`)
   on the trace page, behind the existing `update` step.
4. README paragraph naming the cost of one window and the rule.

## Acceptance criteria

- The table is reproduced from the policy list in the test, not typed.
- `invisible()` agrees with an exhaustive `best_start()` search on 200
  random seeded policies (zero cost iff W ≤ R − d for every policy whose
  period is at most a day).
- The default trace, counters and golden digest do not change.
- Every duration and RPO is labelled illustrative in the copy.

## Effort estimate with reasoning

M (about 4 to 5 hours). One pure module with a short proof, a minute-level
search over a day, a scenario and a small panel. The research step is
short; if Dell gives no update time, the estimates stay.

## Risks

- **Dell may update the halves without a full outage** (for example, the
  store keeps ingesting while the scheduler restarts). If so, the window is
  per half and the cost of the combined update shrinks; the module takes
  per-half windows and an "overlap" so this case is one parameter.
- **Real schedules are staggered by the product.** The uniform expectation
  covers that case.

## Status history

- 2026-12-10: Proposed (04:00 ET slot). Engine phases and seams read on
  `add-ai-factory-twins`; table from a scratch script with every duration
  and RPO an estimate. PowerProtect One had no catalog item before.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
