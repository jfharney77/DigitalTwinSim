# TI-054 NvidiaRunAI: if the owner comes back more often than the borrower saves, the borrowed GPUs produce nothing
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The day has one reclaim and its cost is small. Short, frequent owner jobs reclaim again and again,
and a borrower with a longer checkpoint interval never gets past its last save.

## Current state
- `NvidiaRunAI/backend/app/engine.py`: nine ticks, one reclaim; `LOST_GPU_MINUTES_PER_TICK` and
  the lost 200 GPU-minutes follow from progress since the last checkpoint.
- `checkpointing.py` (DCI-104) picks an interval from an average interruption rate; DCI-128 slows
  gangs under a power cap. Neither runs a periodic owner against one borrower, and no minimum
  runtime before preemption was found in the engine or scenarios.

## Proposed design
`GET /api/thrash?period=&ownerMinutes=&checkpoint=&restart=&minRuntime=`.
Deterministic: every `period` minutes the owner takes the GPUs for `ownerMinutes`. The borrower's
window is `W = period - ownerMinutes`; it restarts in R and saves every k. Saved work per window is
`k * floor((W - R) / k)`, zero when `W < R + k`.
Example: period 30, owner 10, R 2, k 30 gives W = 20 and nothing saved all day while the GPUs read
busy. At k = 15 it saves 15 of every 20 minutes.
Add `minRuntime`: the owner waits until the borrower has run that long, so plot both sides,
borrower goodput against owner wait. Counter `busyGpuMinutesThatSavedNothing`.
UI: a timeline strip of windows, saves and losses, under the trace. Default trace unchanged.

## Implementation steps
1. `thrash.py` (pure, integer minutes) reusing the workload fields.
2. Endpoint, strip drawing, five-level captions.
3. Read Run:ai and KAI Scheduler documentation for minimum-runtime or preemption-grace settings and
   name them only as found.
4. Check the sum by stepping minute by minute in a test.

## Acceptance criteria
- Closed form equals the minute-by-minute simulation over a day.
- Saved work is zero exactly when `W < R + k`.
- Raising `minRuntime` never lowers borrower goodput and never lowers owner wait.
- GPUs read as allocated during wasted windows.
- `/api/schedule` is byte-identical.

## Sources to confirm
- Whether checkpoint-on-eviction signals give the borrower time to save; if Kubernetes' grace period
  is long enough, losses shrink. Model it as an option, off by default.
- Owner period, restart and intervals are estimates.

## Risks
- A strictly periodic owner is a worst case; label it so.
- The lesson must not suggest quotas are broken; the guarantee to the owner still holds.
