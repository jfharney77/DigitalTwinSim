# DCI-308 A rate controller for NvidiaGeForceNOW's stream on a path that changes: detect the drop from queue delay, back off below the measured capacity, and climb back in steps no larger than the slack allows, so the twin's 42-to-24 Mbit/s drop costs 10 late frames instead of 38, false alarms stay near one in four minutes, and the climb back loses none where jumping straight to 4K loses hundreds (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-14

## Summary

NvidiaGeForceNOW's trace has one capacity drop (100 to 24 Mbit/s against a
42 Mbit/s 4K120 stream) and one reaction: after a fixed
`REACTION_FRAMES = 12` the stream steps down to 18 Mbit/s and stays there.
That reproduces the twin's lesson (9 late frames in the 12 before reacting,
38 in all) but it is not a controller. It has no rule for when to react, by
how much, or how to come back when the path recovers, and the twin never
comes back.

This item designs the controller the twin implies and works out its three
choices from the twin's own constants, with a frame-level model that
reproduces the twin's 9 and 38 exactly before it is used for anything else:

1. **Detect** the drop from the queue delay the receiver measures, with a
   threshold set by the jitter it must ignore.
2. **Back off** to a fraction of the delivery rate the receiver measured,
   chosen by how fast the queue must drain.
3. **Climb back** in steps, with each step's overshoot over the last
   measured capacity bounded by the slack left above the threshold.

Results (twin constants; feedback lag and jitter are estimates):

| Policy | Late frames on the drop | Notes |
|---|---|---|
| Twin today: react after 12 frames, hold 18 Mbit/s | 38 | reproduced exactly by the model |
| Detect at 8 ms, 20 ms lag, back off to 0.75 x measured | 10 | same 18 Mbit/s target, found 7 frames sooner |
| Same, back off to 0.9 x | 21 | slower drain doubles the cost |
| Same, back off to 0.6 x | 7 | |
| Detect at 16 ms (the slack itself) | 14 | |

| Climb policy on a path that stays at 24 Mbit/s (10 s) | Late frames | Mean bitrate |
|---|---|---|
| Hold 18 Mbit/s (twin) | 0 | 18.0 Mbit/s |
| Ladder x1.4, 100 ms dwell, lag 20 / 30 / 40 ms | 0 / 0 / 0 | 21.9 Mbit/s |
| Jump straight back to 42 Mbit/s every 50 to 250 ms | 430 to 230 | 22.3 to 20.3 Mbit/s |

On a path that has recovered (100 Mbit/s), the x1.4 ladder with a 100 ms
dwell averages 37.0 Mbit/s over its first second back.

## Motivation

- The twin teaches "the network is the only stage the stream must adapt
  to" and then adapts once, by a script. A controller makes adaptation a
  mechanism the reader can push against.
- The three choices trade against each other in ways that are not obvious:
  a lower threshold reacts sooner but fires on jitter (DCI-140's subject),
  a deeper back-off drains faster but costs picture, and a faster climb
  recovers sooner but can make a burst of late frames every time it
  probes a path that has not recovered. Working them out is the item.

## Current state

On `add-ai-factory-twins` (`5f368ec`), `NvidiaGeForceNOW/backend/app/engine.py`:

- Constants: `FPS = 120`, `FPS_FLOOR = 60`, `BITRATE_4K = 42_000_000`,
  `BITRATE_ADAPTED = 18_000_000`, `CAPACITY_GOOD = 100_000_000`,
  `CAPACITY_DEGRADED = 24_000_000`, `PROPAGATION_US = 10_000`,
  `NETWORK_LIMIT_US = 80_000`, `SLACK_US = 16_000`, `REACTION_FRAMES = 12`.
- `run_queue(...)` and `run_queue_dropping(...)`: a FIFO queue over frames
  that counts frames whose wait exceeds the slack; `arithmetic()` holds the
  counterfactuals; `simulate()` the 13-step trace (`degrade`, `adapt`).
- `LoopView`, `StreamControls`, `StreamCounters` draw and drive it.
- DCI-140 (Approved) sizes the jitter buffer from the path; DCI-136
  (Approved) draws the loop. Neither has a rate controller.

## Model

### Frame-level queue (reproduces the twin)

Per frame n at rate r_n on capacity C_n, frame size b_n = r_n / fps, backlog
B before the frame:

```
wait_n  = B / C_n                   (the frame's queue wait)
late_n  = wait_n > S                (S = SLACK_US = 16 ms)
B      <- max(0, B + b_n - C_n / fps)
```

With r = 42, C = 24 Mbit/s the wait grows by
Δ = (r - C) / (C · fps) = 6.25 ms a frame. Holding 42 for 12 frames and then
18 gives 9 late frames in the first 12 and 38 in all, with a 75 ms peak:
the twin's numbers.

### Onset, closed form in frames

Detection fires when the wait observed L = round(D · fps) frames ago exceeds
θ. With drain per frame δ = (1 - α) / fps after backing off to α · C:

```
n_θ  = min{ n : n·Δ > θ }
n_s  = n_θ + L                               (last frame at the old rate)
late = #{ n ≤ n_s : n·Δ > S } + #{ k ≥ 0 : (n_s + 1)·Δ - k·δ > S }
```

θ = 8 ms, D = 20 ms (L = 2), α = 0.75: n_θ = 2, n_s = 4, two late frames on
the way up, a 31.25 ms peak, eight on the way down: 10. The twin's policy is
the same formula with n_s = 11: 9 + 29 = 38. The continuous version
(q_peak = θ + (r/C - 1)·D) gives 23 ms and about 4.5 frames, so at 120 fps
the frame quantisation more than doubles the cost; the spec pins the
discrete form.

### Threshold against jitter

If the measured delay carries Gaussian jitter with σ = 2 ms (an estimate;
DCI-140's figure read as σ), the false-trigger rate on an idle queue is
fps · P(J > θ):

| θ | per second | one in |
|---|---|---|
| 4 ms | 2.73 | 0.37 s |
| 6 ms | 0.162 | 6.2 s |
| 8 ms | 0.0038 | 263 s |
| 10 ms | 3.4e-5 | 8.1 h |

8 ms is the lowest threshold that leaves false alarms rarer than one every
few minutes; it also leaves S - θ = 8 ms of slack for the climb.

### Climb: the bound on a step

A step from r to β·r against true capacity C ≥ r grows the wait at
(β·r / C - 1) s per second. It is caught when the observed wait passes θ,
L frames late, so the wait peaks near θ + (β·r / C - 1)·D. No frame is late
when

```
β·r / C - 1  ≤  (S - θ) / D        (= 0.4 at θ = 8 ms, D = 20 ms)
```

Two things make this the design problem rather than the answer, and the
event model shows both:

- The overshoot is against the capacity, not the current rate, so a fixed β
  lands differently depending on where the ladder sits: from 18 on a
  24 Mbit/s path, β = 1.3 lands at 23.4 (under) and then 30.4 (27 % over),
  while β = 1.4 lands at 25.2 (5 % over) and is caught. In the model β = 1.3
  with a 100 ms dwell and a 40 ms lag loses 144 frames in 10 s where β = 1.4
  loses none.
- A small overshoot grows the queue slowly and is invisible for a while; a
  dwell shorter than the time to see it lets the next step compound it. In
  the model a 50 ms dwell fails at a 30 ms lag (β = 1.4: 320 late frames)
  and a 100 ms dwell does not.

The controller therefore steps by overshoot, not by ratio: the next rate is
min(r_max, Ĉ · (1 + (S - θ)/D · m)), where Ĉ is the highest delivery rate
measured with an empty queue and m < 1 a margin, and it steps only after a
dwell of at least 2.5·D with the observed wait under q0 = 1 ms throughout.
The deep work is proving that this rule bounds the late frames for every
starting rate and lag in the twin's range, and finding m.

### Why the climb beats probing back up

A controller that jumps straight back to 42 Mbit/s every T_p while the path
stays bad pays L_ep = 10 late frames per failed probe (the onset cost
again), and while the path is good again it loses on average T_p / 2 of
full picture. With a bad spell of mean length T_b and a weight w (late
frames a second of 18 instead of 42 is worth), the cost per spell is
(T_b / T_p)·L_ep + w·T_p / 2, minimised at T_p* = sqrt(2·T_b·L_ep / w). At
T_b = 5 s and w = 20 that is T_p* = 2.24 s and about 45 late-frame
equivalents per spell, against about 4 for the ladder (no late frames and a
recovery of about 0.3 s). The weight is a choice the twin exposes, not a
fact.

## Data model

```python
class PathModel(CamelModel):        # two-state Markov path
    capacity_good_bps: int          # 100_000_000
    capacity_bad_bps: int           # 24_000_000
    mean_good_s: float              # e.g. 20.0
    mean_bad_s: float               # e.g. 5.0
    jitter_sigma_us: int            # 2_000 (estimate)
    feedback_lag_us: int            # 20_000 (estimate)

class RateController(CamelModel):
    threshold_us: int               # θ, 8_000
    backoff: float                  # α, 0.75
    step_margin: float              # m
    dwell_us: int                   # >= 2.5 * feedback_lag_us
    quiet_us: int                   # q0, 1_000
    rate_max_bps: int               # BITRATE_4K
    rate_floor_bps: int             # lowest ladder rung

class RateFrame(CamelModel):        # one row per frame
    n: int; capacity_bps: int; rate_bps: int
    wait_us: int; observed_us: int; late: bool
    event: Literal["", "detect", "backoff", "step", "hold"]
```

## Algorithm

`app/ratecontrol.py` (pure, seeded):

1. `onset_late_frames(r, C, theta, L, alpha, S, fps)`: the closed form
   above; tested against the event model for every θ in {4, 8, 16} ms,
   L in {1..5} and α in {0.6, 0.75, 0.9}.
2. `run(path, controller, seconds, seed)`: frame loop. Draw the path's
   state changes from exponential dwells (seeded); per frame update the
   backlog, record the wait, form the observed wait as the wait L frames
   earlier plus a jitter draw; on detect set the rate to α times the
   delivery rate observed L frames earlier; otherwise step up when the
   dwell and quiet conditions hold.
3. `frontier(path, grid)`: late frames per minute against mean bitrate
   over a grid of (θ, α, m, dwell), keeping the Pareto set.
4. The trace's `degrade` and `adapt` steps read their counters from `run`
   with a fixed seed; the existing 9 and 38 stay as the "twin today" row
   in `arithmetic()`.

## Implementation steps

1. Write `NvidiaGeForceNOW/spec_ratecontrol.md` with the derivations above,
   and `tools/geforce_now_rate_tables.py` that prints every table in this
   spec.
2. Add `app/ratecontrol.py` with `onset_late_frames`, `run` and
   `frontier`; first test: the twin's policy gives 9 and 38.
3. Prove or refute the overshoot rule: for every start rate on the ladder,
   lags 10 to 40 ms and capacities 18 to 100 Mbit/s, the rule's late frames
   are 0 with jitter off; record the m that achieves it.
4. Add a `rateControl` block to `StreamResponse` and a fourth counterfactual
   row; add the controller's three knobs to `StreamControls`.
5. Draw the ladder (rate against time, capacity behind it, late frames as
   ticks) under `LoopView`.

## Acceptance criteria

- The event model reproduces the twin's 9 and 38 exactly, and the onset
  table (10 / 21 / 7 / 14) within one frame.
- The closed-form onset count equals the event model's for every case in
  step 1's grid.
- The overshoot rule gives 0 late frames on the 24 Mbit/s path for lags of
  20, 30 and 40 ms; the jump-back controller's 230 to 430 late frames are
  shown beside it.
- Existing goldens unchanged except the new `rateControl` block; trace
  invariants (`roundTripUs` sums) still hold on every step.

## Effort estimate

XL, Deep reasoning (about 3 days and 400k to 700k tokens): the bound on a
climb step under frame quantisation and feedback lag is not a known
closed form, the fixed-ratio ladder's failures are non-monotonic in β and
need explaining rather than tuning away, and every figure must be
cross-checked between the closed form and a seeded simulation.

## Risks

- Feedback lag and jitter are estimates; the twin gives only the one-way
  propagation (10 ms). The tables move with them; the structure (detect,
  back off, bounded climb) does not.
- Real cloud-gaming controllers also change resolution and frame rate and
  use forward error correction; this models bitrate only, as the twin does.
- The weight w in the probing comparison is a value judgement; the spec
  shows it as a knob, not a result.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-second batch). Tables computed
  for this spec with a frame-level model that reproduces the twin's 9 and
  38 late frames from its constants on `5f368ec`; lag and jitter are
  estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
