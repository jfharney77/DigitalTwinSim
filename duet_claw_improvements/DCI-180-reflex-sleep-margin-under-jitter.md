# DCI-180 Reflex when frame times wobble, in NvidiaReflex: the sleep needs a safety margin, the GPU's lost time is a normal loss function of that margin, the best margin is a quantile (a newsvendor rule), and even a 2.3 ms margin keeps most of the 10 ms the queue used to cost

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The Reflex twin's `frame_timing()` runs a frame loop with fixed CPU and GPU
times (4 ms CPU span, 10 ms GPU) and sizes the Reflex sleep so each frame
lands exactly as the GPU frees: queue 0, click to photons 23.5 ms against
40 ms with Reflex off. With fixed times that sleep is exact. Real frames
vary, so a sleep sized on predicted times either starts the CPU too late
(the GPU waits, frames are lost) or adds a margin (latency comes back).

This item adds jitter to the frame loop and derives the trade:

- Let the prediction error be e = (c − C) − (g − G), with c and g the
  actual CPU span and GPU time and C, G their predicted means. With
  independent normal jitter σ_c and σ_g, e ~ N(0, σ), σ = √(σ_c² + σ_g²).
- With a margin m (the CPU starts m ms earlier than the exact sleep), the
  GPU idles max(0, e − m) per frame. Expected idle per frame is the normal
  loss function **E[idle] = σ φ(m/σ) − m Q(m/σ)**, and the probability a
  frame idles is Q(m/σ).
- Mean latency grows by about m. Weighing a millisecond of latency at w
  against a millisecond of GPU idle at k, the cost w·m + k·E[idle] has
  derivative w − k Q(m/σ), so the **best margin solves Q(m/σ) = w/k**: a
  quantile, the newsvendor result.

## Worked check (scratch script)

σ_c = 1.0 ms and σ_g = 1.5 ms (estimates), so σ = 1.803 ms; C = 4 ms,
G = 10 ms, lead 0.5 ms as in the twin; 40,000 frames, seed 7, predictor =
previous GPU start + mean G.

| Margin m | Mean sample-to-GPU-end | p99 | GPU idle (sim) | GPU idle (closed form) |
|---|---|---|---|---|
| 0 | 14.23 ms | 18.58 ms | 6.69 % | 7.19 % |
| 1.0 | 14.84 | 19.46 | 3.15 % | 3.27 % |
| 2.0 | 15.63 | 20.44 | 1.18 % | 1.21 % |
| 3.0 | 16.55 | 21.44 | 0.35 % | 0.36 % |
| 4.0 | 17.52 | 22.44 | 0.08 % | 0.08 % |

The closed form slightly overstates idle at small margins because the
simulator clips frame times at a floor. Quantile margins: idle probability
20 % → m 1.52 ms; 10 % → 2.31 ms (0.85 % of GPU time lost); 5 % →
2.97 ms; 1 % → 4.19 ms. Each is still well under the 10 ms the render
queue costs with Reflex off.

## Motivation

- The twin explains why the queue disappears, but with fixed times it
  cannot show why a real implementation must leave some slack, or what
  that slack costs. NVIDIA's own wording, which the twin quotes, is that
  Reflex "empties" the queue rather than disabling it; a margin is one
  reason an empty queue is not a free lunch.
- It is a small, exact piece of queueing math with a simulation that
  agrees, in a twin the catalog has never extended.

## Current state

- `NvidiaReflex/backend/app/engine.py` on `add-ai-factory-twins` (head
  `5a22ed8`): `SIM_MS 2.0`, `SUBMIT_MS 2.0`, `DRIVER_MS 1.0`, overlaps
  0.5 ms each, CPU span 4 ms; `GPU_MS 10.0`; `DRIVER_GPU_LEAD_MS 0.5`;
  `frame_timing(mode, cpu_ms, gpu_ms, lead_ms)` settles a deterministic
  loop in modes `off`, `driver-ultra`, `reflex`. Every figure is labelled
  illustrative. `trace_decision.json` and `VERIFICATION.md` record the
  DCI-020 decision on overlapping stages.
- No randomness anywhere in the twin.

## Proposed design

`NvidiaReflex/backend/app/jitter.py` (pure, seeded):

```python
def run(margin_ms, sigma_cpu, sigma_gpu, cpu_ms=CPU_SPAN, gpu_ms=GPU_MS,
        lead_ms=DRIVER_GPU_LEAD_MS, frames=40_000, seed=7) -> JitterStats
def idle_closed_form(margin_ms, sigma) -> float     # sigma*phi(z) - m*Q(z), per frame
def margin_for(idle_probability, sigma) -> float    # sigma * Q^-1(p)
@dataclass class JitterStats: mean_latency_ms; p99_latency_ms; gpu_idle_fraction
```

- The frame loop reuses `frame_timing`'s start/ready/first/GPU-start
  logic with sampled durations, so with σ = 0 it returns exactly the
  deterministic Reflex timeline (a test).
- A `jitter` scenario with a margin slider (0 to 4 ms) shows the latency
  and idle curves, the closed-form idle beside the simulated one, and the
  Reflex-off queue latency as a fixed line for comparison.
- Copy: the margin rule is the twin's model of the trade, not a statement
  of how NVIDIA's driver sizes its sleep.

## Implementation steps

1. Write `jitter.py` and its tests: σ = 0 reproduces the deterministic
   loop; the table above to two decimals with seed 7; closed-form idle
   within 0.6 percentage points of the simulation for m ≥ 0 and within
   0.05 for m ≥ 2; `margin_for(0.10, 1.803)` = 2.31.
2. Add the `jitter` scenario to `scenarios.py` and a `JitterPanel.tsx`
   with the two curves.
3. Add a VERIFICATION note that the jitter magnitudes are estimates and
   that no NVIDIA source describes a margin.

## Acceptance criteria

- The default trace and golden digest are unchanged.
- With σ_c = σ_g = 0, `run()` gives 0 % idle and the deterministic latency.
- The simulated idle fraction falls monotonically with the margin and
  matches the closed form to the tolerances above.
- The panel labels σ values and the latency weight as illustrative.

## Effort estimate with reasoning

M (about 4 to 6 hours). The closed form and the simulation are done in
scratch; the work is reusing the engine's loop rather than a copy of it,
the scenario and a two-curve panel.

## Risks

- **Correlated jitter** (a heavy scene slows both CPU and GPU) shrinks σ
  below √(σ_c² + σ_g²); the module can take a correlation ρ and use
  σ² = σ_c² + σ_g² − 2ρσ_cσ_g.
- **Better predictors** (an EWMA of past frames) reduce σ; the panel should
  show the predictor used.

## Status history

- 2026-12-10: Proposed (04:00 ET slot). Engine constants read on
  `add-ai-factory-twins`; table from a seeded scratch simulation checked
  against the closed form; NvidiaReflex had no item of its own before (DCI-020 only settled its trace).
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
