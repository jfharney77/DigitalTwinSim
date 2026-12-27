# DCI-295 When the utility asks PhysicsAIFactory to shed load: a 20 % cut in GPU power for an hour costs about 7 % of that hour's tokens through the clock, against about 23 % plus a restart and a rewind if GPUs are paused instead, and the clock alone can carry cuts up to about 72 % of GPU power

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

Large AI sites are increasingly asked by their utility to cut load for an
hour or two when the grid is short (demand response, or a curtailment
clause in the interconnection agreement). PhysicsAIFactory already has the
two pieces such a request needs: a facility megawatt budget that the engine
enforces, and, since DCI-084, a cap that acts through the GPU clock
(`cap_mode = "clock"`, dynamic power ∝ clock^2.5, 30 % of the step
memory-bound). What it lacks is the event and the comparison.

This item adds a timed `curtail` event (a temporary budget with a notice
period) and three ways to meet it, side by side:

1. **Clock** (DCI-084's cap): every GPU slows a little.
2. **Shrink**: an elastic job drops enough GPUs to idle to meet the cut,
   restarting from its last checkpoint at the smaller size and again at the
   full size afterwards.
3. **Stop**: checkpoint if there is notice, stop the job, restart after.

With the engine's own constants (idle draw 12 % of peak, α = 2.5, memory
share 0.3) the clock wins by a wide margin: cutting GPU power by 20 % needs
a clock of 0.902 and costs **7.1 %** of the hour's tokens; pausing GPUs
needs 22.7 % of them idle, plus two restarts and, without notice, an
average half checkpoint interval of lost work. The clock can carry any cut
up to **72 % of GPU power** (its floor of half clock), at 41 % fewer tokens;
beyond that only stopping works.

## Motivation

- It is the most direct real-world use of DCI-084's physics: the reason a
  clock cap is cheap (power falls faster than speed) is exactly why AI
  sites can offer the grid flexibility at a small cost.
- The comparison is not obvious and is often answered wrongly: "pause a
  fifth of the racks" sounds equivalent to "slow everything by a fifth",
  and it is about three times more expensive before counting restarts.
- The checkpoint coupling is the twin's own (`checkpoint_interval_min`,
  rewinds on failure); notice time turns into a checkpoint decision, which
  links demand response to the existing checkpoint lessons (DCI-104 sizes
  the interval itself).
- No item covers it: DCI-084 caps for a warm day (a PUE change, not a
  grid request) and has no event with a start, end and notice; DCI-043 and
  DCI-093 model storage that smooths power swings; DCI-128 budgets power
  across a RunAI pool. "Demand response", "curtail" and "grid" have no
  match in this catalog or in PhysicsAIFactory's code.

## Current state (add-ai-factory-twins, head `5f368ec`)

- `PhysicsAIFactory/backend/app/engine.py` lines about 395 to 432: when
  `facility_mw > mw_budget`, the engine solves the allowed dynamic watts
  per GPU and, in clock mode, sets `phi = clock_fraction(clamp, alpha)`
  down to `clock_floor_fraction` (0.5), then sheds utilization below the
  floor. `gpu_idle_fraction = 0.12`, `dvfs_exponent = 2.5` (estimates).
- The engine imports `from . import ser` and `from .dvfs import ...`;
  `15ddf9c5` added those imports without the files, so the engine cannot
  be imported on the branch today (DCI-084 is In progress; DCI-234
  tracks the missing files).
- `EventAction` is `degrade-storage`, `restore-storage`, `warm-day`,
  `end-warm-day`, `fail-gpus`. The budget (`facility.mw_budget`) is fixed
  for the run.
- The default cluster is 8 racks × 72 GPUs at 1,200 W peak, checkpoint
  every 60 minutes.

## Proposed design

### Event

```python
"curtail",        # value = fraction of facility MW to shed (0..1)
"end-curtail",
```

with `SimEvent.notice_min: int = 0` (minutes of warning before `at_h`) and
`SimEvent.method: Literal["clock", "shrink", "stop"] = "clock"`. During a
curtailment the effective budget is `min(mw_budget, (1 − value) ×
facility_mw_before)`. Hourly ticks stay; the restart and rewind costs are
charged as lost token-hours on the tick they occur (the engine already
does this for `fail-gpus`).

### Arithmetic (per GPU, then scaled by the engine's own IT and PUE)

GPU power at clock fraction φ and full utilization:
`P(φ) = idle + (1 − idle)·φ^α` (in units of peak). Step speed with
memory share m: `s(φ) = 1 / (m + (1 − m)/φ)`.

| GPU power cut | Clock φ | Speed s | Tokens lost (clock) | GPUs idled (shrink) |
|---|---|---|---|---|
| 10 % | 0.953 | 0.967 | 3.3 % | 11.4 % |
| 20 % | 0.902 | 0.929 | 7.1 % | 22.7 % |
| 30 % | 0.846 | 0.887 | 11.3 % | 34.1 % |
| 40 % | 0.785 | 0.839 | 16.1 % | 45.5 % |
| 60 % | 0.633 | 0.711 | 28.9 % | 68.2 % |
| 72.4 % (floor) | 0.500 | 0.588 | 41.2 % | 82.3 % |

(Shrink idles a share `cut / (1 − idle)` of GPUs, because an idle GPU still
draws 12 % of peak.)

For a one-hour 20 % cut on the default cluster:

| Method | Lost factory-hours of tokens | Notes |
|---|---|---|
| Clock | 0.07 | no restart |
| Shrink, 30 min notice | 0.23 + 2 × restart | checkpoint taken in the notice window |
| Shrink, no notice | 0.23 + 2 × restart + 0.5 | average rewind of half a 60-minute interval |
| Stop, no notice | 1.0 + restart + 0.5 | |

With a restart estimate of 10 minutes at full size (an estimate; the
engine has no restart constant today and should add one with a source),
shrink costs about 0.56 to 1.06 factory-hours against the clock's 0.07,
eight to fifteen times more.

### Readouts and scenario

- `SimState.curtailment`: `{ target_mw, delivered_mw, method, tokens_lost }`,
  and a summary line "Grid request met: yes / no".
- Guided scenario **"The utility calls"**: the default cluster, a 20 %
  curtailment for two hours with 30 minutes' notice, run three times (one
  per method) on the compare view. Questions: "Which method lost the
  fewest tokens?" and "How deep a cut can the clock carry?". A second
  variant asks for 80 %, beyond the clock floor, so the engine must fall
  back to shedding utilization and says so in the log.

## Implementation steps

1. Land DCI-084's missing `dvfs.py` and `ser.py` first (DCI-234's check
   will name them), so the engine imports.
2. Read: one utility demand-response programme's terms (notice, duration,
   measurement baseline) and one public source on AI-cluster restart
   times from checkpoint; record in `PhysicsAIFactory/sources.json`; keep
   anything not found as an estimate.
3. Add the events, `notice_min`, `method`, the restart constant, and the
   budget override with a test that a run without `curtail` is
   byte-identical.
4. Pin the table above in a test (clock, speed and idled share within
   0.001 for the 10 % to 60 % rows, and the 0.724 floor cut).
5. Add the scenario, the compare view's three runs and the summary line.

## Acceptance criteria

- A 20 % curtailment met by the clock shows facility MW at or under the
  target every tick and tokens per second 7.1 ± 0.2 % below the hour
  before.
- The same request met by shrinking shows 22.7 ± 0.3 % of GPUs idle, two
  restart charges and, with no notice, a rewind equal to the time since
  the last checkpoint.
- An 80 % request in clock mode reaches the clock floor and sheds the rest
  by utilization, with a log line saying the clock alone could not carry
  it.
- Runs without the event are unchanged.

## Effort estimate

**M, about 4 to 6 hours** once DCI-084's files are in: two events, one
budget override, the restart charge, a pinned table and a guided scenario
on the existing compare view.

## Risks

- **Elastic training is not universal.** Many jobs cannot shrink; the
  scenario should say that "stop" is the realistic alternative for them.
- **Restart and rewind constants are estimates** and decide the size of
  the gap, though not its direction: even with free restarts the clock is
  about three times cheaper at a 20 % cut.
- **Facility versus GPU power.** The table is per GPU; the engine converts
  through its own non-GPU overhead and PUE, which make the facility cut a
  little smaller than the GPU cut. The scenario must report both.
- **Dependency.** The engine does not import on the branch today.

## Status history

- 2026-12-14: Proposed (00:00 ET slot). Table computed from the closed
  forms above with PhysicsAIFactory's constants (`gpu_idle_fraction`
  0.12, `dvfs_exponent` 2.5, `clock_floor_fraction` 0.5, memory share 0.3,
  all estimates in the repo); restart time an estimate.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
