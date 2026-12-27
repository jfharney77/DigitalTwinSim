# DCI-353 Pacing generated frames when render times wobble, in NvidiaDLSS: the trace's 236 frames for 240 slots leave the pacer 1.7 % of headroom, so with a 10 % wobble in render time a pacer that shows every frame queues up to 33 ms of latency (twice the ideal 16.87 ms) and 8.3 ms of judder, about 32 pixels at one screen width a second on a 4K panel; capping output at 225 frames a second brings that to 18.5 ms and 1.5 ms, and Kingman's queueing formula predicts the backlog (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-16

## Summary

NvidiaDLSS's `pace` step says "flip metering spaces 236 frames for 240
slots" and the README notes the order is assumed evenly spaced. That is
true only if every rendered frame takes exactly 16.87 ms (12.5 ms render +
1.05 ms upscale + 3.32 ms frame generation, NVIDIA's RTX 5090 figures). Real
render times wobble. Multi Frame Generation must plan when to show the
three generated frames between two rendered ones before it knows when the
next rendered frame will arrive, so the wobble turns into one of three
costs: a growing queue (latency), uneven spacing (judder), or dropped
frames.

This item adds a pacing model with the render-time wobble as an explicit
input (the reason the earlier G-SYNC stutter idea was dropped, see the
2026-12-13 status note, was that the twin did not model frame timing; here
it becomes the input), and derives the result in closed form where it
exists and by a seeded simulation where it does not.

Headline table, seed 351, 20,000 rendered frames, 10 % wobble (coefficient
of variation), predictor an exponential average with weight 0.25, variable
refresh with a 240 Hz ceiling (fixed 240 Hz in brackets). Latency is the
mean time from a frame's content instant to its display; judder is the RMS
of that time about its mean, and in pixels at 3,840 px/s (one screen width
a second on a 4K panel). All figures are estimates from the twin's own
model.

| Operating point | Pacer | Latency (ms) | Judder (ms) | Judder (px) | Frames dropped |
|---|---|---|---|---|---|
| 4X at 59.3 rendered/s (the trace, 237/s out) | show every frame | 33.0 (35.1) | 8.30 (8.48) | 31.9 | 0 |
| same | plan 5 % short | 23.7 (25.8) | 7.87 (7.91) | 30.2 | 0 |
| same | drop frames that are late | 16.9 (19.0) | 0.89 (1.50) | 3.4 | 12.6 % |
| 4X capped at 225/s out | plan 5 % short | 18.5 (20.6) | 1.54 (1.95) | 5.9 | 0 |
| 3X at 59.3 rendered/s (178/s out) | plan 5 % short | 17.2 (19.3) | 1.26 (1.74) | 4.9 | 0 |
| any, no wobble | any | 16.87 (18.95) | 0 (1.20) | 0 (4.6) | 0 |

What it teaches:

- **Near the ceiling the pacer cannot catch up.** At 236 of 240 slots the
  display is a queue at about 98.8 % utilisation, so any late frame starts a
  backlog that drains slowly. Planning shorter barely helps, because the
  panel's 4.167 ms minimum interval, not the plan, sets the drain rate.
- **Kingman's formula predicts it.** With service at the panel's limit
  (4 x 4.167 = 16.67 ms a batch) and arrivals every 16.87 ms with a 10 %
  wobble, utilisation is 0.988 and Kingman's heavy-traffic waiting time
  ρ/(1−ρ) · (c_a² + c_s²)/2 · E[S] is about 6.9 ms; the simulation's added
  latency for the "plan 5 % short" row is 6.87 ms.
- **Headroom is the fix, not a better predictor.** Capping output 6 %
  below the panel (225/s) or dropping to 3X turns 8 ms of judder into about
  1.5 ms without losing a frame. Dropping late frames gives the lowest
  judder but throws away one generated frame in eight.
- **Fixed refresh adds a floor.** At zero wobble a fixed 240 Hz panel adds
  half a slot of mean delay (2.08 ms) and slot/√12 = 1.20 ms of judder; a
  variable-refresh panel such as DCI-352's AW2725Q (48 to 240 Hz) removes
  both.

## Motivation

- The twin's signature second ends with "236 frames for 240 slots"
  presented as a success. This model shows that operating point is the
  worst place to be when frames wobble, and gives a reason a player would
  set a frame limiter a little below the panel's refresh rate.
- It connects three twins' ideas: NvidiaReflex's sleep margin under jitter
  (DCI-180), GeForce NOW's jitter buffer (DCI-140) and G-SYNC's variable
  refresh, on the DLSS pipeline where none of them is modelled.
- No catalog item covers frame-generation pacing; DCI-190 (fixed frame
  cost) and the DLSS twin's Dynamic mode scenario choose the multiplier,
  not when frames are shown.

## Current state

- `NvidiaDLSS/backend/app/engine.py` (on `add-ai-factory-twins` head
  `5f368ec`): `PANEL_HZ = 240`, `MULTIPLIERS = (1, ..., 6)`, NVIDIA's
  per-frame model costs; the trace at step 4 (`pace`) has
  `renderedFrames = 59`, `generatedFrames = 177`, `framesOut = 236`,
  `displaySlots = 240`, `slotsPerFrame` even, `holdBackIntervals = 3`,
  `holdBackMs = 12.712`. Render time per rendered frame is 737,500 / 59 =
  12,500 µs; with the models, 16,870 µs.
- `scenarios.py` has the input-starved Dynamic-mode scenario (`steady`,
  `heavier`, `ceiling`, `starved` phases); it varies the scene's cost
  between steps, not frame to frame.
- Nothing models a render-time distribution, a pacing predictor, or the
  panel's minimum interval.

## Proposed design

### The model

Rendered frame k completes at c_k = c_{k−1} + T_k, with T_k independent,
mean μ (16.87 ms in the trace), standard deviation σ = CV·μ, truncated
below at μ/4. Its content instant is c_k (the game sampled input and
simulated for it).

Interpolation shows, after R_k completes, the batch
G(k−1→k, 1/M), ..., G(k−1→k, (M−1)/M), R_k. Frame j of batch k has content
time C = c_{k−1} + j·T_k/M (j = 1..M).

The pacer does not know T_{k+1} when it schedules batch k. It predicts
the interval with an exponential average:

P_{k+1} = α·T_k + (1 − α)·P_k

and plans frame j at D = b_k + j·β·P_k/M, where β ≤ 1 is the plan
factor and b_k the batch start. Three policies:

- **queue:** b_k = max(c_k, end of batch k−1); every frame is shown.
- **preempt:** b_k = c_k; frames of batch k−1 not yet shown are dropped.
- **cap:** as queue, with a frame limiter that sets μ so M/μ equals a target
  output rate below the panel.

The panel: on variable refresh, D_i ≥ D_{i−1} + 1/240 s; on fixed refresh,
D_i is rounded up to the next 1/240 s slot boundary and never shares one.

Metrics over the run (after a 100-batch warm-up): latency L = mean(D − C);
judder J = RMS(D − C − L); p99 of D − C; dropped share; frames shown per
second. Judder in pixels = J × v, with v = 3,840 px/s by default.

### Closed forms

1. **Prediction error.** For independent T_k, Var(P) = α σ²/(2 − α), and
   the error e_k = T_k − P_k has Var(e) = σ² + Var(P) = 2σ²/(2 − α). At
   CV 10 %, σ_e = 1.80 ms.
2. **Judder without carry-over** (each batch independent, which the
   preempt policy approximates): frame j's offset is −j·e/M, so
   J² = σ_e² · (M − 1)(2M − 1)/(6M²). At M = 4, CV 10 %: J = 0.84 ms;
   the simulation gives 0.89 ms.
3. **Backlog near the ceiling** (queue policy): batches arrive every T_k
   and need S = max(β P_k, M/240 s) to show; with ρ = E[S]/μ, Kingman's
   approximation W ≈ ρ/(1 − ρ) · (CV² + c_s²)/2 · E[S] gives the added
   latency. At the trace's operating point ρ = 16.67/16.87 = 0.988 and
   W ≈ 6.9 ms (simulated 6.87 ms for β = 0.95). With β = 1 the service time
   equals the arrival mean, ρ → 1 and the queue does not settle; the
   simulated 33 ms is a 20,000-frame snapshot that grows with run length,
   which the spec must say.
4. **Fixed-refresh floor:** rounding up to a slot adds slot/2 = 2.08 ms of
   mean delay and slot/√12 = 1.20 ms of judder.

### Data model

`NvidiaDLSS/backend/app/pacing.py` (pure):

```python
@dataclass(frozen=True)
class PacingInput:
    multiplier: int            # M
    mean_ms: float             # μ, from the engine's per-frame costs
    cv: float                  # render-time wobble
    alpha: float = 0.25        # predictor weight (estimate)
    plan_factor: float = 1.0   # β
    policy: Literal["queue", "preempt"] = "queue"
    refresh: Literal["vrr", "fixed"] = "vrr"
    panel_hz: int = PANEL_HZ
    frames: int = 20_000
    seed: int = 351

@dataclass(frozen=True)
class PacingResult:
    latency_ms: float; judder_ms: float; p99_ms: float
    dropped_share: float; shown_per_s: float; utilisation: float
    kingman_wait_ms: float | None; sigma_e_ms: float; judder_closed_ms: float

def simulate_pacing(inp: PacingInput) -> PacingResult
def sigma_e(cv, mean_ms, alpha) -> float
def judder_no_carry(sigma_e_ms, m) -> float
def kingman_wait(rho, ca, cs, service_ms) -> float
```

`PixelState` gains, on the `pace` step only, `pacing: PacingResult | None`
for CV 0 (reproducing today's numbers exactly) and a `pacingTable` on the
response with the six rows above. A new opt-in scenario `wobble` walks CV
0 → 5 → 10 → 20 % at the trace's operating point, then applies the cap.
The golden trace is unchanged with the scenario off.

### Algorithm

The simulation is one pass over batches, O(N·M), with the display
constraint applied in a second pass over the shown frames (it only ever
moves a frame later, so one pass suffices). Random numbers from a seeded
`random.Random` so tables are pinned in tests. Prototype figures above come
from exactly this algorithm (`seed = 351`, N = 20,000); the implementation
must reproduce them to ±2 % or explain the difference.

## Implementation steps

1. Write `docs/spec_pacing.md` with the model, the four closed forms and
   their derivations, and the assumptions (independence, predictor weight,
   truncation, content instant = completion).
2. Write `pacing.py` with tests: CV 0 reproduces latency 16.87 ms and
   judder 0 on VRR, 18.95 / 1.20 ms on fixed; closed forms 1 and 2 against
   the preempt simulation within 10 %; Kingman within 15 % for the
   β = 0.95 queue row; the six-row table pinned.
3. A property test: latency and judder never fall as CV rises (queue
   policy, fixed seed set).
4. Add the `wobble` scenario and the `pacingTable`; a small chart on the
   `pace` step (latency and judder against CV, one line per policy) through
   the shared chart spec.
5. Leveled prose at five levels; the README section "236 for 240 is the
   edge of the cliff".

## Acceptance criteria

- With CV = 0 every existing trace number and the golden digest are
  unchanged.
- The six-row table is reproduced from `simulate_pacing` with the seed
  given, and every row is labelled an estimate.
- The README states that the β = 1 queue row grows with run length.
- Closed forms are tested against the simulation, not just stated.

## Effort estimate

XL, deep reasoning. The simulation is short; the work is getting the
model right (what "content time" means for an interpolated frame, which
order frames are shown in, how variable refresh and the panel ceiling
interact), checking each closed form against the simulation, and choosing
assumptions NVIDIA does not publish. Expect several long design and
verification passes, roughly 400k to 700k tokens.

## Risks

- NVIDIA does not publish its flip-metering predictor; the exponential
  average and α = 0.25 are assumptions, and a smarter predictor would lower
  the judder rows. The headroom lesson does not depend on the predictor,
  because the backlog is set by utilisation.
- Real render times are correlated (scenes change slowly); independent
  draws overstate frame-to-frame surprise and understate long stalls. Offer
  an AR(1) option and say which the table uses.
- Pixel figures use one screen width a second; slower pans scale down
  linearly.

## Status history

- 2026-12-16: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Table from a scratch prototype of the algorithm above (seed 351,
  20,000 frames), not from repo code; the twin's per-frame costs read from
  `NvidiaDLSS` at `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
