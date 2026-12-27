# DCI-149 Size NvidiaIGX's heartbeat window from both sides: each millisecond of window is 2 mm more distance between a person and the machine, a shorter window means false stops, and whether you shorten the period or add beats depends on whether the late heartbeats come alone or in pauses

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`NvidiaIGX`'s stop ledger is a heartbeat window of 3 beats × 10 ms
(30 ms), then 1 ms for the safety island to decide, 1 ms for the safety
MCU's output and 10 ms for the drive to remove torque: 42 ms from the AI
stack hanging to the machine being safe. The step prose says "a shorter
window would" stop sooner and that "the window is a design choice with
two" costs, but the twin never prices either cost.

This item adds a small planner that does:

- **Distance.** A safety distance in the style of ISO 13855,
  `S = K·T + C`, with `K = 2,000 mm/s` for a hand approaching: every
  millisecond of stop latency is 2 mm. Today's 42 ms is 84 mm of `K·T`.
- **False stops.** How often a healthy but late application trips the
  window, under two models of lateness:
  - **Independent misses**, each beat late with probability `q`:
    false stops a year ≈ `(1000/P) · 3.15e7 · (1 − q) · q^n`.
  - **Pauses** (a garbage collection, a page fault storm, a driver
    stall) arriving at rate `ρ` with a duration tail `P(X > W)`: false
    stops a year ≈ `ρ · 3.15e7 · P(X > W)`.
- **The choice.** The fewest milliseconds of window that keep false
  stops at or below a target (one a year by default), and the period
  and beat count that give it.

The lesson the planner teaches is that the two models give opposite
advice:

| Lateness model (estimates) | Best setting for ≤ 1 false stop a year | Window | Stop latency | `K·T` |
|---|---|---|---|---|
| Today's ledger | 10 ms × 3 | 30 ms | 42 ms | 84 mm |
| Independent, q = 10⁻³ | 5 ms × 4 | 20 ms | 32 ms | 64 mm |
| Independent, q = 10⁻³, period kept at 10 ms | 10 ms × 4 | 40 ms | 52 ms | 104 mm |
| Independent, q = 10⁻⁴ | 5 ms × 3 | 15 ms | 27 ms | 54 mm |
| Pauses once a second, mean 2 ms | window ≥ 34.5 ms, any period | 35 ms | 47 ms | 94 mm |
| Pauses once a second, mean 3 ms | window ≥ 51.8 ms | 52 ms | 64 ms | 128 mm |

With independent misses, a shorter period and one more beat shortens the
window. With pauses, a 30 ms window trips about 9.7 times a year at a
2 ms mean and about 1,430 times at 3 ms, and no choice of period helps:
the window is set in time by the pause tail, and the period only buys
resolution. So the measurement that matters is a histogram of how late
the heartbeat actually arrives, not the beat rate.

## Motivation

- The twin's one idea is "the part that stops the machine is not the
  part that runs the AI"; the window is the one number where that
  separation costs something, and the twin names the trade without
  showing it.
- It turns an illustrative constant into a design method an IGX
  integrator would actually use: measure lateness, pick the window from
  its tail, then report the distance it costs.
- Every input is a control, so the reader can put in their own pause
  data.

## Current state

- `NvidiaIGX/backend/app/engine.py`: `HEARTBEAT_PERIOD_MS = 10`,
  `HEARTBEATS_IN_WINDOW = 3`; `STOP_LEDGER` window 30, decide 1, output
  1, actuate 10; `STOP_LATENCY_MS = 42`. The per-step `stopLatencyMs`
  is cumulative: 32 ms when the safety MCU asserts the output, 42 once
  the drive has removed torque.
- The engine says the period and window are illustrative and that the
  only heartbeat figures NVIDIA publishes are elsewhere; no lateness
  model and no distance exist.
- `FrameState` carries `heartbeatsMissed`; nothing derives a false-stop
  rate.

## Proposed design

`NvidiaIGX/backend/app/heartbeat.py` (pure):

```python
def detect_ms(period_ms, beats) -> tuple[float, float]   # (best, worst) after the hang
def stop_latency_ms(window_ms, ledger=STOP_LEDGER) -> float
def false_stops_indep(period_ms, beats, q) -> float       # per year
def false_stops_pauses(window_ms, rate_per_s, tail) -> float
def safety_distance_mm(stop_ms, k_mm_s=2000, c_mm=0) -> float
def plan(target_per_year, model, periods=(2, 5, 10, 20)) -> Plan
```

- `tail` is either an exponential mean or an empirical histogram of
  heartbeat lateness (milliseconds late, counts, hours observed); the
  empirical form is the one the README recommends.
- `detect_ms` returns `((n−1)·P, n·P)`: a hang just after a beat waits
  the full window, one just before the next beat waits one period less.
  The planner reports the worst case.
- `plan` searches periods and beat counts, returns the smallest worst-
  case window meeting the target, and the runner-up with a longer period
  (fewer beats, less CPU), each with stop latency and `K·T`.

UI: a `WindowPanel` beside the stop ledger with the model picker, the
target, the period and beats sliders, and two read-outs moving in
opposite directions: false stops a year and millimetres of distance.
Behind `window_mode = "fixed"` (default, today's trace and digests
unchanged) and `"planned"`, where the stop ledger's window line takes
the planner's choice.

## Implementation steps

1. Read ISO 13855 (current edition) for the formula, `K` values and the
   validity limits, and ISO 13849-1 or IEC 61508 for how a watchdog's
   diagnostic coverage is credited; cite both in the README with what
   was read.
2. Write `heartbeat.py` and its tests: the table above pinned (n from
   the independent model at q = 10⁻² gives 5 beats at every period;
   the 34.5 and 51.8 ms pause windows), monotonicity (more beats never
   raise false stops, a longer window never shortens distance).
3. Add the `"planned"` mode and the `WindowPanel`; keep every digest
   under `"fixed"`.
4. Under `"planned"`, keep the cumulative meaning of `stopLatencyMs`
   (output asserted, then torque removed) and add one test that its last
   value equals `stop_latency_ms(window)`.

## Acceptance criteria

- Under `"fixed"` every golden digest is unchanged.
- The planner reproduces the table's rows exactly from its inputs.
- The panel shows false stops and distance for any period, beat count
  and model, and says which model the reader picked.
- Every constant (`q`, pause rate and mean, `K`, actuation time) is
  labelled estimate or cited.

## Effort estimate

M (about 5 hours). Five closed-form functions and a small search, a
panel, and reading two standards for the distance formula and how
watchdogs are credited.

## Risks

- ISO 13855's formula assumes a protective device and an approach
  speed; using it for a software watchdog is an analogy the README must
  state plainly. The twin teaches the trade, not a certified distance.
- Real lateness is neither independent nor exponential; the empirical
  histogram input is there so the reader does not trust either model.
- Shorter periods cost CPU and bus traffic on the safety island; the
  planner reports beats per second so that cost is visible.

## Status history

- 2026-12-09: Proposed (04:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/heartbeat.py and WindowPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
