# Pacing generated frames when render times wobble (DCI-353)

The trace's `pace` step spaces 236 frames over 240 slots and treats every
rendered frame as taking the same 16.87 ms. This file states the model that
makes the render interval a random variable, the closed forms that go with
it, what would show the model wrong, and where it differs from the catalog
spec. The arithmetic is in `backend/app/pacing.py`, served at
`GET /api/pacing` and drawn at `#pacing`. `tools/dlss_pacing_tables.py` works
it a second time without importing the twin, and `backend/tests/test_pacing.py`
compares the two.

**Every result here is an estimate from the twin's model.** NVIDIA publishes
the per-frame times the mean interval is built from. It publishes no
render-time spread, no predictor and none of these latencies.

## What NVIDIA states (read December 18, 2026)

| Question | What was found | Where |
|---|---|---|
| Per-frame model times | RTX 5090 at 4k: frame generation 1.72 ms at 2x and 3.32 ms at 4x; Super Resolution Preset M 1.05 ms at 3840x2160 | DLSS Frame Generation programming guide 310.7.0, "Execution Time"; DLSS programming guide 310.6.0 |
| Order of a batch | "The pacer then paces all four frames (three generated frames followed by one rendered frame)" | Frame Generation guide |
| Spacing | Frames "must be presented with roughly equal temporal spacing"; "Aim for roughly equal temporal spacing between all presented frames (generated and rendered)" | Frame Generation guide |
| When the first generated frame is shown | "present this frame immediately to minimize latency. You do not need to wait for the additional generated frames to complete" | Frame Generation guide, "Presenting Generated Frames" |
| Who paces | With the bare SDK, "The DLSS-FG feature itself does not handle timing or presentation; this is the responsibility of your application". Streamline has "an asynchronous presentation mechanism called the SL pacer" | Frame Generation guide; Streamline DLSS-G guide |
| Hardware | "Blackwell uses hardware Flip Metering, which shifts the frame pacing logic to the display engine"; DLSS 3 "used CPU-based pacing with variability that can compound with additional frames" | NVIDIA, DLSS 4 Multi Frame Generation article |
| A queue above the refresh rate | With V-Sync on a low refresh rate monitor, "frames are generated faster than the display can present them, causing frame queue backup" | Streamline DLSS-G guide, section 22 |
| Limiters | "Dynamic MFG is designed to work with the Reflex frame rate limiter"; other limiters "may not work or may produce unexpected results" | Streamline DLSS-G guide |

None of these gives a predictor, a plan margin, a render-time distribution or
a latency in milliseconds.

## Model

Rendered frame k completes at `c[k] = c[k-1] + T[k]`.

- **Render interval.** `T[k] = mu (1 + CV x[k])`, `x` standard normal,
  floored at `mu / 4`. `mu` is the engine's frame cost: 12.5 ms render (the
  twin's standard scene at Performance mode) + 1.05 ms + 3.32 ms = 16.87 ms,
  59.28 rendered and 237.1 shown a second. Draws are independent unless the
  AR(1) option is on (`x[k] = phi x[k-1] + sqrt(1 - phi^2) z[k]`).
- **Batch.** After frame k completes the pacer shows M frames: the M - 1
  generated frames between k-1 and k, then rendered frame k.
- **Content instant.** Frame j of the batch (j = 1..M) belongs to
  `c[k-1] + j T[k] / M`. The rendered frame's content instant is its
  completion.
- **Predictor.** `P[k+1] = alpha T[k] + (1 - alpha) P[k]`, `P[1] = mu`. The
  plan for batch k uses `P[k]`, which does not contain `T[k]`.
- **Plan.** Frame j is planned at `start + (j - 1) beta P[k] / M`. The first
  frame goes out at once, so with no wobble the rendered frame is held back
  M - 1 intervals: 3 x 16.87 / 4 = 12.65 ms at 4X, the trace's three
  intervals (the trace prints 12.712 ms because it counts 59 whole frames,
  3 x 1000 / 236).
- **Policies.** `queue`: `start = max(c[k], start[k-1] + beta P[k-1])`; every
  frame is shown. `preempt`: `start = c[k]`; a frame of batch k that the
  panel has not shown by `c[k+1]` is dropped.
- **Panel.** Variable refresh: each flip at least 1/240 s after the one
  before. Fixed refresh: each flip on the next free 1/240 s grid point.
- **Cap.** Two versions. "Capped" moves the mean interval to M / 225 s and
  keeps the wobble about it (the catalog spec's version). "Limiter that
  waits" keeps the 16.87 ms mean and floors every interval at M / 225 s.
- **Measures**, over frames of batches after the first 100: latency
  `L = mean(D - C)`; judder `J = RMS(D - C - L)`; the 99th percentile of
  `D - C` (nearest rank); dropped share; frames shown a second. Judder in
  pixels is `J x 3,840 px/s`.

Table inputs: seed 351, 20,000 rendered frames, CV 10%, alpha 0.25,
beta 1 or 0.95, independent draws.

## Results (seed 351, 20,000 frames, CV 10%)

Variable refresh first, fixed 240 Hz in brackets.

| Operating point | Pacer | Latency ms | Judder ms | Judder px | Dropped | Shown/s |
|---|---|---|---|---|---|---|
| 4X as in the trace | show every frame | 28.82 (30.87) | 8.34 (8.52) | 32.0 | 0 | 237.3 |
| same | plan 5% short | 19.61 (21.62) | 7.88 (7.90) | 30.3 | 0 | 237.3 |
| same | drop late frames | 13.76 (14.74) | 1.00 (1.45) | 3.8 | 1.78% | 233.0 |
| 4X capped at 225/s | plan 5% short | 14.25 (16.32) | 1.55 (1.95) | 5.9 | 0 | 225.2 |
| 4X, limiter that waits | plan 5% short | 13.23 (15.31) | 0.42 (1.27) | 1.6 | 0 | 221.2 |
| 3X at the same rendered rate | plan 5% short | 11.85 (13.93) | 1.26 (1.74) | 4.8 | 0 | 177.9 |
| 3X at its own 16.07 ms | plan 5% short | 11.29 (13.38) | 1.20 (1.70) | 4.6 | 0 | 186.8 |
| 4X, no wobble | show every frame | 12.65 (14.74) | 0 (1.20) | 0 | 0 | 237.1 |
| 4X, no wobble | plan 5% short | 12.58 (14.66) | 0.06 (1.20) | 0.2 | 0 | 237.1 |

Of the frames the drop-late pacer loses, 99% are rendered frames: a batch
ends on its rendered frame, so that is the one still waiting when the next
batch arrives.

## Closed forms

1. **Prediction error.** For independent intervals `Var(P) = alpha sigma^2 /
   (2 - alpha)`. `T[k]` and `P[k]` are independent, so `e = T - P` has
   `Var(e) = 2 sigma^2 / (2 - alpha)`. At CV 10%: sigma_e = 1.803 ms;
   measured 1.798 ms.
2. **Judder with no carry-over.** If every batch starts at its own
   completion, frame j waits `T (1 - j/M) + P (j-1)/M`. The mean is
   `mu (1 - 1/M)` for every j, and the variance is
   `sigma^2 (1 - j/M)^2 + Var(P) ((j-1)/M)^2`. Both sums over j are
   `(M-1)(2M-1)/(6M)`, so `J^2 = sigma_e^2 (M-1)(2M-1) / (6 M^2)`.
   At M = 4: 0.844 ms. The drop-late pacer with the panel limit removed
   gives 0.842 ms (0.2% of frames dropped). Checked at M = 2, 3, 4, 6 within
   1%. At 240 Hz the minimum interval raises the simulated figure to 1.00 ms.
3. **Backlog near the ceiling.** With beta = 0.95 the plan asks for 4.007 ms
   between frames and the panel allows 4.167 ms, so the panel is the server
   and a batch takes 16.667 ms every time. Kingman's formula
   `W = rho/(1-rho) x (c_a^2 + c_s^2)/2 x E[S]` with `rho = 16.667/16.87 =
   0.988`, `c_a = 0.10`, `c_s = 0` gives 6.83 ms. The simulation adds 7.03 ms
   over the same pacer with no wobble (12.58 ms), 3% more.
   With the service time the catalog spec names, `S = max(beta P, 16.667)`,
   the mean of the maximum is 16.71 ms, `rho = 0.9906` and the formula gives
   8.90 ms, 27% over. Kingman takes arrivals and service as independent;
   here a long plan follows long intervals.
4. **Fixed-refresh floor.** A frame whose plan lands at a uniformly spread
   phase of the grid waits half a slot on average, 2.083 ms, with
   slot / sqrt(12) = 1.203 ms of spread. Simulated with no wobble: 2.083 ms
   and 1.203 ms.

### The show-every-frame row and run length

With beta = 1 the planned service time equals the arrival mean
(`E[max(P, 16.667)] / mu = 1.0098`), so Kingman has no value and the queue
has no steady state. It does not run away either. The plan backlog is
`W[k] = max(0, W[k-1] + P[k-1] - T[k])`, and the sum of `P[i-1] - T[i]`
telescopes to `-(P[k+1] - mu)/alpha - (P[k] - mu)`: a stationary quantity
with a standard deviation of about 3 ms, not a random walk. A stationary
sum reflected at zero has a mean that rises like `sqrt(2 ln n)`.

| Rendered frames | Show every frame | Plan 5% short |
|---|---|---|
| 2,000 | 26.61 ms | 19.40 ms |
| 20,000 | 28.82 ms | 19.61 ms |
| 100,000 | 29.26 ms | 19.05 ms |

Fifty times the run adds 2.65 ms to the first column
(3 x (sqrt(2 ln 100000) - sqrt(2 ln 2000)) = 2.7). The second column settles.

### Correlated render times

Plan 5% short, CV 10%, variable refresh: AR(1) with phi 0 (the table)
19.61 / 7.88 ms; phi 0.5, 32.38 / 21.36 ms; phi 0.8, 64.51 / 50.82 ms.
Correlation leaves the spread of a single interval alone and lengthens the
slow spells, which is what a queue at 98.8% is sensitive to.

## Assumptions

- A 10% coefficient of variation, normal, independent. No NVIDIA figure.
- An exponential-average predictor with weight 0.25. NVIDIA does not
  publish its pacer.
- The first frame of a batch is shown at once and the rest at equal planned
  steps (NVIDIA's guide says to present the first at once and to aim for
  equal spacing).
- A frame's content instant is evenly spaced between the two rendered
  frames, and a rendered frame's is its completion. Input sampling, the
  game's simulation time and Reflex are not in the model.
- Frame generation finishes with the rendered frame: the 3.32 ms is inside
  the interval, and the first generated frame is available at `c[k]`.
- The panel accepts a flip any time 4.167 ms or more after the last one
  (variable refresh above its lower limit; nothing here goes below it).
- A pan of one screen width a second for the pixel figures.
- 3X at 2.52 ms is the twin's straight line between NVIDIA's 2X and 4X
  times. NVIDIA publishes no 3X time.

## What would falsify it

- **Frame-time captures.** NVIDIA's FrameView reports `MsBetweenDisplayChange`.
  A capture at 4X near a panel's ceiling with the measured render-interval
  spread would give the judder directly. If judder near the ceiling is no
  worse than with 6% headroom, the queue is not there and the model is wrong
  about the mechanism, not just the numbers.
- **A published or measured predictor.** A pacer that sees the next frame's
  progress, or that uses a longer average, lowers closed form 2 (it scales
  with sigma_e). The backlog rows depend on utilisation and on CV, not on
  the predictor: a different predictor that left them unchanged would
  confirm that, one that removed them would refute it.
- **Pacers that bend content time.** If generated frames are re-timed to
  when they will be shown (the model interpolates at fixed fractions), the
  content instants move and judder as defined here overstates what is seen.
- **Correlation.** Real render times are correlated. The AR(1) rows say the
  independent table understates the backlog; a measured autocorrelation
  would replace the guess.
- **The fixed-refresh floor** assumes the plan's phase against the grid is
  uniformly spread. A pacer locked to the refresh would have none.

## Where this differs from the catalog spec

| Catalog spec (DCI-353) | Built | Why |
|---|---|---|
| Frame j planned at `start + j beta P / M`; no-wobble latency 16.87 ms | `start + (j-1) beta P / M`; 12.65 ms | The spec's timing holds the rendered frame back four intervals. The trace holds it three (`holdBackIntervals = 3`, 12.712 ms) and NVIDIA's guide says to present the first generated frame at once. `delay_first=True` keeps the spec's timing for the comparison below. |
| Show every frame: 33.0 (35.1) ms, 8.30 (8.48) ms | 28.82 (30.87), 8.34 (8.52) | Same backlog, one interval (4.22 ms) less. Under the spec's timing: 33.03 (35.09), 8.30 (8.48). |
| Plan 5% short: 23.7 (25.8), 7.87 (7.91) | 19.61 (21.62), 7.88 (7.90) | As above. Spec's timing: 23.74 (25.76), 7.87 (7.91). |
| Capped at 225/s: 18.5 (20.6), 1.54 (1.95) | 14.25 (16.32), 1.55 (1.95) | As above. Spec's timing: 18.49 (20.57), 1.54 (1.95). |
| 3X: 17.2 (19.3), 1.26 (1.74) | 11.85 (13.93), 1.26 (1.74) | 3X is held back two intervals of three. Spec's timing: 17.19 (19.26), 1.26 (1.74). |
| Drop late: 16.9 (19.0) ms, 0.89 (1.50) ms, 12.6% dropped, "one generated frame in eight" | 13.76 (14.74), 1.00 (1.45), 1.78% dropped, rendered frames | Under the spec's timing the rendered frame is planned a whole interval after it completed, so the next completion overtakes it half the time: 16.90 (18.86), 0.90 (1.53), 13.4% dropped, and 98% of those are rendered frames, not generated ones. Did not reproduce to 2%; the spec's drop rule is not stated precisely enough to say why. |
| "Any pacer, no wobble: 16.87 (18.95), 0 (1.20)" | show every frame 12.65 (14.74), 0 (1.20); plan 5% short 12.58 (14.66), 0.06 (1.20) | Planning short changes the no-wobble row: the panel stretches the plan back out unevenly. |
| Closed form 2 = 0.84 ms beside a simulated 0.89 ms | 0.844 ms beside 0.842 ms | The form is right for the built timing. For the timing the spec simulated the predictor's term is larger (0.902 ms), and dropping half the rendered frames moves it to 0.933 ms with no panel limit (`drop_late_delayed_closed`, simulated 0.932). |
| Kingman: rho 0.988, about 6.9 ms, against a simulated 6.87 ms | 6.83 ms against 7.03 ms | 6.83 ms needs `c_s = 0` and `E[S] = 16.667 ms`, the panel as the server. With the spec's `S = max(beta P, 16.667)` worked out, rho is 0.9906 and the formula gives 8.90 ms. The spec's 6.87 ms is latency less 16.87 ms; less the same pacer's no-wobble latency it is 7.16 ms under its timing. |
| The beta = 1 row "grows with run length" and "does not settle" | Grows like sqrt(ln n): 26.61, 28.82, 29.26 ms at 2,000, 20,000 and 100,000 frames | The predictor follows the intervals, so the backlog is a reflected stationary sum, not a random walk. |
| A `pacing` field on the `pace` step and a `wobble` scenario | A separate route, `GET /api/pacing`, and a `#pacing` page; the walk over CV is the page's chart | `/api/pixels` and the scenario list stay byte-identical. A trace step's fields are whole-second ledgers; a 20,000-frame simulation is not one. |
| Chart "through the shared chart spec" | A small SVG on the page, helpers unit-tested | The shared `ChartSpec` plots trace fields against trace steps. |
| `docs/spec_pacing.md` | `NvidiaDLSS/spec_pacing.md` | Where the other components keep theirs. |
| Cap modelled as a slower mean | Both that and a limiter that waits | A limiter cannot speed a slow frame up; it clips the fast ones, which removes most of the wobble that reaches the pacer (0.42 ms of judder against 1.55). |
| 3X "at 59.3 rendered/s" | That row, and 3X at the engine's own 16.07 ms | At 3X the frame costs less, so the game renders 62.2 a second. |
