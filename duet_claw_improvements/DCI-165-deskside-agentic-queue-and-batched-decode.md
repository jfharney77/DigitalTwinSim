# DCI-165 How many colleagues one DellDesksideAgenticAI box serves: one task at a time, the wait passes the task itself at about 35 tasks an hour; decoding four tasks together keeps the mean wait near zero even at 60 an hour

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

The deskside agentic twin runs one request through a fixed queue: two
tasks ahead, 2,880 tokens at 60 tokens/s, so a 48 s wait
(`queue_wait_seconds`), then a 68.3 s task (29,400 prompt tokens at 3,000/s,
3,300 generated at 60/s, plus about 3.5 s of tool
actions; `task_seconds` 116.3 minus the wait). The queue never depends
on how many people share the machine, and the model always serves one
task at a time.

This item makes the queue a function of the workgroup's load and adds
batched decode:

- **One task at a time (M/D/1),** with S = 68.3 s:
  mean wait = ρ·S / (2(1 − ρ)), ρ = λ·S. The wait equals the task itself
  at ρ = 2/3, about **35 tasks an hour**; 20 an hour waits 21 s, 40 an
  hour 108 s, 45 an hour 199 s.
- **Batched decode** (up to B = 4 tasks share the model; per-task speed
  1 / (1 + c(B − 1)) of solo, so the machine does B/(1 + c(B − 1)) times
  the work): a seeded simulation at c = 0.15 gives a mean wait of 0.1 s at
  30 tasks an hour, 0.6 s at 45 and 1.8 s at 60, with mean response 75,
  79 and 83 s (p90 84, 91, 97 s). One-at-a-time at 60 an hour is unstable
  (ρ = 1.14).

## Motivation

The twin's economic story ("the work is done on the local model", the
cloud-equivalent dollars) leaves the capacity question open: how big a
workgroup one workstation serves before people wait longer than the work
takes. That is the sizing decision a buyer makes, and the answer depends
more on whether the runtime batches than on the GPU.

## Current state

Read on `add-ai-factory-twins` (`8a5be8a`):

- `DellDesksideAgenticAI/backend/app/engine.py`:
  `GENERATION_TOKENS_PER_SECOND = 60.0`, `PROMPT_TOKENS_PER_SECOND =
  3000.0`, `TASKS_AHEAD = 2`, `TOKENS_AHEAD = 2880`,
  `queue_wait_seconds(tokens_ahead, rate)`, `inference_seconds(...)`.
- Trace: `tasks_ahead` 2, `queue_wait_seconds` 48.0, `task_seconds`
  116.3 at the end; policy ledger (3 requested = 2 allowed + 1 refused).
- `StackView.tsx`, `TaskCounters.tsx`: no load input, no batch.

## Proposed design

1. `DellDesksideAgenticAI/backend/app/capacity.py` (pure):

```python
def md1_wait(rate_per_hour, service_s) -> float          # closed form, inf if rho >= 1
def ps_batched(rate_per_hour, service_s, batch, c, seed, n) -> Stats
    # event simulation: Poisson arrivals, up to `batch` tasks share the
    # model at speed 1/(1+c(b-1)) each, FIFO queue beyond; returns mean
    # wait, mean response, p90 response
def colleagues(tasks_per_person_hour, target_wait_s, ...) -> int
```

2. Controls: colleagues and tasks per person per hour (defaults that
   reproduce the trace's 2 tasks ahead), batch on/off; the trace's
   `tasks_ahead` and `queue_wait_seconds` come from the model's mean at
   that load (the default load is chosen so the default trace is
   unchanged, or the default stays fixed and the new mode is opt-in).
3. A sizing line under `TaskCounters`: "N colleagues at k tasks an hour
   wait about W s on average".

## Implementation steps

1. Find the serving stack's batching behaviour (NemoClaw / the model
   server it uses: continuous batching or not) and a measured c for the
   workstation GPU, from Dell's or NVIDIA's docs; until then c = 0.15 and
   0.30 are labelled estimates.
2. Write `capacity.py` with tests: `md1_wait` pinned (20.9, 45.1, 107.5,
   199.4 s at 20, 30, 40, 45 an hour); simulation within 5 % of M/D/1 at
   B = 1 (seeded); batched means pinned for the seed.
3. Wire the opt-in mode and the sizing line; golden digest unchanged for
   the default trace.

## Acceptance criteria

- At B = 1 the simulation agrees with the closed form within 5 % for
  ρ ≤ 0.85.
- With batching, mean response never drops below S (68.3 s) and grows
  with c.
- The default trace is byte-identical.

## Effort estimate with reasoning

M (4 to 6 hours): a closed form, a small seeded event simulation, two
controls and one sizing line. The modelling is standard queueing; the
open fact is the runtime's batching.

## Risks

- Batching speeds decode but prefill is compute-bound and batches less;
  the single c treats the whole task alike. A two-phase service model is
  the follow-up if the numbers are used for sizing.
- Real agent tasks vary in length; M/D/1 understates waits against M/G/1
  with high variance (the Pollaczek–Khinchine factor (1 + C²)/2), which
  the sizing line notes.

## Status history

- 2026-12-09: Proposed (16:00 ET slot). `engine.py` read on `8a5be8a`;
  S = 68.3 s from the unchanged trace; every wait and response figure
  from a closed form or a seeded scratch simulation; c is an estimate.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
