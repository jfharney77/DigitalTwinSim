# Rate control on a path that changes (DCI-308)

Status: built on 2026-12-19, on `GET /api/ratecontrol` and the panel under the
map. The trace, `/api/stream` and the tour are unchanged.

Code: `backend/app/ratecontrol.py` (pure), a second implementation that shares
no code with it in `tools/geforce_now_rate_tables.py`, and the page's copy of
the frame loop in `frontend/src/ratecontrol.ts`. Tests:
`backend/tests/test_ratecontrol.py`, `test_ratecontrol_tool.py` (the two
Python implementations, number for number), `test_frontend_fixture.py` and
`frontend/test/ratecontrol.test.ts` (the page's copy against 216 saved runs).

## What is given and what is assumed

| Input | Value | Standing |
|---|---|---|
| Frame rate | 120 fps | the trace's mode (NVIDIA lists 4K at 120 fps) |
| Stream bitrates | 42, 18, 12 Mbit/s | the trace's illustrative figures |
| Path capacity | 100, then 24 Mbit/s | the trace's illustrative figures |
| Slack S | 16 ms | the trace's illustrative figure |
| Feedback lag D | 20 ms (10 to 40 offered) | estimate: one trip there and back at the trace's 10 ms one way |
| Jitter on the reported wait | 2 ms | estimate; Gaussian σ here, an exponential mean in `jitter.py` |
| Threshold θ | 8 ms | choice |
| Back-off α | 0.75 | choice (0.75 × 24 is the trace's own 18 Mbit/s) |
| Dwell | 100 ms, at least 2.5 lags | choice |
| Quiet level q0 | mean reported wait under 1 ms | choice |
| Margin m | 0.7 | choice, under the proved 0.725 |
| Two-state path | 20 s good, 5 s bad on average | estimate |
| Weight w | 20 late frames a second at 18 Mbit/s | a value judgement |

NVIDIA publishes none of these and does not describe GeForce NOW's rate
control. Nothing here is attributed to NVIDIA.

## The model

Per frame n, at rate r_n on capacity C_n, in whole bits and microseconds, as
`engine.run_queue` does it:

```
b_n = r_n // fps            d_n = C_n // fps
late_n      = B · 10^6 > S · C_n
reported_n  = B · 10^6 // C_n  (+ a jitter draw)
delivered_n = min(B + b_n, d_n) · fps
B          <- max(0, B + b_n − d_n)
```

The sender holds frame n − L's report after it has sent frame n, and may
change the rate of frame n + 1. L = round(D · fps): 1, 2, 4, 5 frames for 10,
20, 30, 40 ms.

- **Detect and back off.** If the report is over θ, the rate becomes
  max(floor, α · delivered) rounded down to 0.1 Mbit/s, and never goes up by
  this rule. With a queue, `delivered` is the capacity.
- **Climb.** Otherwise, if the rate has stood for the dwell W and the mean
  report over the last W − L frames is at most q0, the rate steps up.

The trace's script (twelve frames at 42 Mbit/s, then 18) is this controller
with L = 9, a 75 ms lag: both give 38.

## The onset, in closed form

42 Mbit/s onto 24 grows the wait by Δ = (b − d)/C = 6.25 ms a frame.

```
n_θ  = first n with n·Δ > θ
n_s  = n_θ + L                      the last frame at the old rate
late = #{n ≤ n_s : n·Δ > S}  +  ⌈((n_s + 1)·Δ − S) / δ⌉
```

where δ = (d − b')/C is the drain per frame at the backed-off rate. At θ = 8
ms, L = 2, α = 0.75: n_θ = 2, n_s = 4, two frames late on the way up, a peak
of 31.25 ms, eight late on the way down: 10. The continuous estimate (peak
θ + (r/C − 1)·D = 23 ms) gives about 4.5; sending whole frames more than
doubles it.

| Policy | Late frames | Peak wait |
|---|---|---|
| Trace today (react after 12 frames) | 38 (9 before reacting) | 75 ms |
| θ 8 ms, α 0.75 | 10 | 31.25 ms |
| θ 8 ms, α 0.9 | 21 | 31.25 ms |
| θ 8 ms, α 0.6 | 7 | 31.25 ms |
| θ 16 ms, α 0.75 | 14 | 37.5 ms |

The closed form equals the frame loop for every θ in {4, 8, 16} ms, L in 1 to
5 and α in {0.6, 0.75, 0.9}, and for four other rate and capacity pairs.

## The threshold against jitter

False triggers a second on an idle queue, one report a frame:

| θ | Gaussian, σ 2 ms | Exponential, mean 2 ms | Exponential, three in a row |
|---|---|---|---|
| 4 ms | 2.73 a second | 16.2 a second | one in 3.4 s |
| 6 ms | one in 6.2 s | 6.0 a second | one in 68 s |
| 8 ms | one in 263 s | 2.2 a second | one in 22.6 min |
| 10 ms | one in 8.1 h | 0.81 a second | one in 7.6 h |

The catalog spec read DCI-140's 2 ms as a Gaussian σ. `jitter.py` uses it as
the mean of an exponential tail, and on that reading a single report over 8 ms
fires twice a second. The two are shown side by side. A controller on the
exponential reading needs several reports in a row, and each one adds a frame
to the lag. That filter is not built.

## The climb: the bound on a step

Take a step to a rate that overshoots the capacity by a fraction x. The wait
then grows x·T a frame (T = 1/fps). Let frame k be the first whose report is
over θ. Frame k − 1's was not, so frame k's wait is at most θ + x·T. Its
report lands after frame k + L, so frames up to k + L go out at the high
rate, and the wait peaks at frame k + L + 1:

```
peak ≤ θ + x·T + (L + 1)·x·T = θ + (L + 2)·x·T
```

No frame is late when the peak is at most S:

```
x ≤ (S − θ) / ((L + 2)·T)              the bound
```

At θ = 8 ms: 32%, 24%, 16%, 13.7% for L = 1, 2, 4, 5. The catalog spec's
bound, (S − θ)/D, is 80%, 40%, 26.7%, 20%. The two extra frame intervals are
one for the frame that first crosses the threshold (it may be over by a whole
frame's growth) and one because the peak is the frame after the last at the
old rate.

**What the quiet test cannot see.** A rate that is over the capacity by a
small ε passes the quiet test if the mean of W − L growing waits is still
under q0: ε ≤ 2·q0 / ((W − L − 1)·T). A step of γ from there lands at
(1 + ε)(1 + γ) of the capacity, so the step must satisfy

```
(1 + ε_max)(1 + γ) ≤ 1 + bound
m_max = ((1 + bound)/(1 + ε_max) − 1) / bound
```

| Lag | L | W | Bound | Proved margin | Largest margin with no late frame in the sweep |
|---|---|---|---|---|---|
| 10 ms | 1 | 12 | 32.0% | 0.903 | 0.95 |
| 20 ms | 2 | 12 | 24.0% | 0.866 | 0.99 |
| 30 ms | 4 | 12 | 16.0% | 0.760 | 0.84 |
| 40 ms | 5 | 13 | 13.7% | 0.725 | 0.76 |

The argument is sufficient, not tight, and the sweep agrees: every margin it
finds clean is at or above the proved one. The twin uses m = 0.7 at every lag.

The proved margin falls as the threshold rises, because the bound shrinks and
the unseen overshoot does not. Over the thresholds the page offers:

| θ | 10 ms | 20 ms | 30 ms | 40 ms |
|---|---|---|---|---|
| 4 ms | 0.928 | 0.902 | 0.829 | 0.806 |
| 6 ms | 0.918 | 0.887 | 0.801 | 0.773 |
| 8 ms | 0.903 | 0.866 | 0.760 | 0.725 |
| 10 ms | 0.879 | 0.830 | 0.691 | 0.645 |
| 12 ms | 0.830 | 0.758 | 0.552 | 0.483 |

Wherever 0.7 is at or under the proved margin, the sweep (all three back-offs)
makes no late frame. In the four cells where it is over, 10 ms is still clean
and 12 ms is not: 16 late frames at a 30 ms lag and 55 at 40 ms. The page says
so when the reader picks such a setting. The margin does not depend on the
back-off.

**The check.** From every start rate in {12, 18, 24, 30, 36, 42} Mbit/s at or
under the capacity, lags of 10, 20, 30 and 40 ms and capacities of 18 to 100
Mbit/s in steps of 1 (1,752 runs of 4 s, jitter off), the bounded climb makes
0 late frames. The same climb with the catalog spec's bound and margin 1
makes 773, at worst 15 in one run.

Ten seconds on a path that stays at 24 Mbit/s, from 18:

| Way back up | Late at 20 / 30 / 40 ms | Mean bitrate at 20 ms |
|---|---|---|
| Hold 18 Mbit/s | 0 / 0 / 0 | 18.0 Mbit/s |
| Climb by the bound | 0 / 0 / 0 | 22.0 Mbit/s |
| Fixed steps of 1.4 times, dwell only | 168 / 324 / 384 | 23.5 Mbit/s |
| Fixed steps of 1.3 times, dwell only | 0 / 108 / 170 | 22.8 Mbit/s |
| Jump back to 42 after 50 ms | 600 / 720 / 748 | 24.0 Mbit/s |
| Jump back to 42 after 250 ms | 340 / 576 / 682 | 21.4 Mbit/s |

The fixed ladders are not monotonic in the ratio because what matters is
where the ladder lands against the capacity: from 18, 1.3 lands at 23.4 and
then 30.4 (27% over), 1.4 at 25.2 (5% over) and then 35.2 (47% over) if the
slow growth of the first has not been seen by the next step.

Back on a 100 Mbit/s path, the bounded climb reaches 42 Mbit/s after 72
frames (0.6 s) and averages 33.2 Mbit/s over its first second, with no late
frame.

The bounded climb does not remember the capacity it last measured. On a path
that stays at 24 Mbit/s it saws 18, 21, 24.5, 28.6 and back about every 0.4 s.
A controller that held under the last measured capacity for a while would
keep more picture; that is not built.

## The frontier and the probing comparison

On the seeded two-state path (120 s, jitter on, lag 20 ms) the default
settings give 28.5 late frames a minute at 35.3 Mbit/s, and are in the Pareto
set of the 48-point grid. A gentler back-off always costs late frames (19.5,
28.5, 60.5 a minute at 60%, 75%, 90%).

Jumping back on a timer costs (T_b/T_p)·L + w·T_p/2 a bad spell, least at
T_p = √(2·T_b·L/w): 2.24 s and 44.7 late-frame equivalents at T_b = 5 s,
L = 10, w = 20. The climb pays only for the picture it has not regained in
its first second back: 7.3 on the same weight. The weight is a choice.

## Deviations from the catalog spec

| The spec | Built | Why |
|---|---|---|
| `rateControl` block on `/api/stream`; the trace's `degrade` and `adapt` counters read from the controller | A new route, `/api/ratecontrol`; the trace still shows 9 and 38 | The default trace and its golden answers stay byte-identical |
| The controller's three knobs in `StreamControls`, each a request | Four selects in the panel; the page reruns the frame loop itself (`ratecontrol.ts`), checked against 216 saved backend runs | One snapshot a reading level for static hosting, not hundreds |
| Step bound (S − θ)/D, 0.4 at 20 ms | (S − θ)/((L + 2)·T), 0.24 at 20 ms | The spec's bound makes 773 late frames in the sweep |
| "finding m" | m_max in closed form, 0.725 to 0.903; m = 0.7 used | |
| Step from Ĉ, the highest delivery rate measured with an empty queue | Step from the current rate | With an empty queue the delivery rate is the send rate, so the two are the same number |
| Quiet: reported wait under 1 ms throughout the dwell | Mean reported wait at most 1 ms over the last W − L frames | With 2 ms of jitter a per-frame test almost never passes |
| Ladder × 1.4, 100 ms dwell: 0 / 0 / 0 late, 21.9 Mbit/s | Plain 1.4 ladder: 168 / 324 / 384, 23.5 Mbit/s. Bounded climb: 0 / 0 / 0, 22.0 / 21.9 / 21.8 Mbit/s | The spec does not say what its ladder did between steps; its figures could not be reproduced |
| × 1.3 at a 40 ms lag: 144 late | 170 | Same |
| Jump back every 50 to 250 ms: 430 to 230 late | 600 to 340 at a 20 ms lag | Same; here a jump also waits for the reports to fall under θ |
| Recovered path: 37.0 Mbit/s in the first second | Bounded climb 33.2; plain 1.4 ladder 37.2 | The bounded step is 16.8%, not 40% |
| Ladder cost "about 4" late-frame equivalents a spell | 7.3 | From the 33.2 above |
| Jitter: Gaussian σ = 2 ms, "DCI-140's figure read as σ" | Gaussian in the runs; the exponential reading shown beside it | `jitter.py` uses an exponential tail |
| `frontier(path, grid)` over (θ, α, m, dwell) | Built, 48 points, 120 s, one seed | |
| Events `detect`, `backoff`, `step`, `hold` per frame | `backoff` and `step`, as changes | Detection and back-off are the same frame |

The onset table (10 / 21 / 7 / 14), the false-alarm table, the 9 and 38, the
continuous 23 ms and 4.5 frames, and the probing optimum (2.24 s, 44.7) are
the spec's and were reproduced.

## For scale

The IETF draft of Google Congestion Control for WebRTC
(draft-ietf-rmcat-gcc-02, read 2026-12-19) is a published controller of the
same family: it thresholds an estimate of the delay's trend (12.5 ms to
start, then adapted), backs off to 0.85 of the measured incoming rate (0.8 to
0.95 allowed), and raises the rate by at most 8% a second in its
multiplicative phase. The climb here takes up to 16.8% every tenth of a
second. That is safe in this model because the path has a fixed capacity and
one stream on it; it is not a claim about what a real controller should do.
