# TI-074 NvidiaNIM: a cold start takes minutes, so an orchestrator with a short startup budget kills the container before it is ever ready
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
A failure scenario and a small calculator for the decision every operator makes when a
NIM goes onto Kubernetes: how long may startup take before the orchestrator restarts it.
In the twin, `docker run` to ready is 279 s on host A and 534 s on host B, almost all of
it download. A startup probe of 30 failures at 10 s (300 s) passes host A and kills host
B. Whether it ever recovers then depends on where the cache lives.

## Current state
`NvidiaNIM/backend/app/engine.py` computes `secondsToReady` from `download_seconds`
(0.125 GB/s) and `load_seconds` (20 s plus 2 GB/s). The `ready` step's prose says an
orchestrator can now route traffic. `nofit.py` covers a host where no profile fits and
notes that liveness answers from the start. No module models a startup deadline, a probe
or a kill, and `run(persistent_cache=False)` is used only for the restart counter.

## Proposed design
Add `backend/app/probe.py`, pure, built from the engine's own functions:
- `budget_s = period_s * failure_threshold`;
- `attempts(profile, host, budget_s, persistent_cache, resume)` returning each attempt's
  downloaded bytes and whether it reached ready;
- with no persistent cache, every attempt starts the download from zero and the loop
  never ends when the cold start exceeds the budget;
- with a persistent cache, two variants: partial files resume (converges) or do not.
  Which NIM does is unpublished, so both are offered and labelled.
Serve it as scenario id `probe-too-short`
on the existing scenario route, plus a slider for the budget on that page. The trace shows bytes
downloaded climbing across attempts while requests served stays 0. Default trace
unchanged.

## Implementation steps
1. Read the NIM Operator or Helm chart's default startup probe values and record them in
   `VERIFICATION.md`; use them as the slider's default if found.
2. Write `probe.py`, its tests and the scenario registration.
3. Add the minimum threshold readout: `ceil(seconds_to_ready / period_s)`.
4. Tour is unchanged.

## Acceptance criteria
- With period 10 s, the minimum threshold is 28 for host A (279 s) and 54 for host B
  (534 s).
- Budget 300 s, host B, ephemeral cache: never ready, bytes downloaded grow by the same
  amount each attempt.
- Budget 300 s, host B, persistent cache with resume: ready on attempt 2.
- A warm restart (39 s) passes any budget of 40 s or more.
- The default trace and `nofit` are byte-identical.

## Sources to confirm
To confirm: the chart's probe defaults and whether an interrupted download resumes. The
1 Gb/s link, 30 and 60 GB files and load rates are the twin's estimates, so the
thresholds are too.

## Risks
If NIM's chart already ships a generous startup probe, the failure is one an operator
creates by overriding it; the copy must say which. Keep the claim about the twin's
timings, not about real NIM start times.
