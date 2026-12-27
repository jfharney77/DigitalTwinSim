# DCI-343 Where NvidiaJetsonOrinNanoSuper's tokens come from: a decode-time model of bytes over bandwidth plus work over each clock, fitted to NVIDIA's two published rates, shows the 25 W row raises the memory clock and the GPU clock by the same 1.50 times, so the same model writes about 41 tokens per second there (1.50 times the 15 W row), not the 39.2 (1.42 times) that today's straight line on the GPU clock gives; the fit also bounds the processor's share near zero, splits the gain about 65 % memory and 35 % GPU, and puts the 25 W row's energy per token 11 % above the 15 W row's, not 17 % (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 500k tokens)
- **Added:** 2026-12-15

## Summary

`NvidiaJetsonOrinNanoSuper/backend/app/engine.py` computes the token rate
of Llama 3.2 3B (four-bit weights) in a power-mode row with
`token_rate(mode)`: a straight line **on the GPU clock cap alone** between
NVIDIA's two published figures, 27.7 tokens/s (original configuration) and
43.1 tokens/s (MAXN SUPER). The docstring is honest that anything between
the ends is the twin's interpolation. The trace's signature step is "25 W
mode: the same model on the same parts, 1.4 times the rate", 39.2 tokens/s.

But generating one token reads every weight once, so the rate is set first
by memory bandwidth, and the twin's own table shows the 25 W row raising
the memory clock from 2,133 to 3,199 MHz, exactly as MAXN SUPER does. A
model that only looks at the GPU clock misses the larger half of the gain.

Replace `token_rate` with a physically grounded decode model:

```
t_token = bytes_per_token / B(mem_clock)  +  g / f_gpu  +  h / f_cpu
rate    = 1 / t_token
```

fit `g` and `h` to NVIDIA's two published points under physical
constraints, and let the twin say where the time goes. The headline,
which turns out not to depend on the fit's uncertain parts: **the 25 W
row multiplies the memory clock by 3,199 / 2,133 = 1.4998 and the GPU
clock by 918 / 612 = 1.5000, so whatever the split between memory time and
GPU time, the 25 W row is 1.50 times the 15 W row: about 41.3 tokens per
second.** Only a processor-bound term could pull it lower (the processor
cap falls from 1,497.6 to 1,344 MHz in the 25 W row), and the fit shows
that term is at most about 0.2 ms of a 24 ms token.

## The model

### Quantities

| Symbol | Meaning | Value and source |
|---|---|---|
| `M` | memory clock cap | 2,133 MHz (15 W rows, original MAXN) or 3,199 MHz (25 W, MAXN SUPER): twin's mode table |
| `B(M)` | peak bandwidth | 68 GB/s at 2,133, 102 GB/s at 3,199: NVIDIA's claim, in the twin's `anatomy.py` |
| `f_gpu` | GPU clock cap | 624.75 (original 15 W), 612 (Super 15 W), 918 (25 W), 1,020 MHz (MAXN SUPER) |
| `f_cpu` | CPU clock cap | 1,510.4, 1,497.6, 1,344, 1,728 MHz in the same rows |
| `W` | weight bytes read per token | about 1.6 GB (the twin's own figure, "about 1.6 GB of weights") |
| `K(L)` | KV-cache bytes read per token at context `L` | `2 · layers · kv_heads · head_dim · 2 B · L` = 114,688 B · `L` for Llama 3.2 3B (28 layers, 8 KV heads, head dim 128, 16-bit cache), from Meta's published model config; to be re-read |
| `g`, `h` | GPU-side and CPU-side work per token | fitted, in seconds × MHz |
| `η` | achieved fraction of peak bandwidth | constrained to (0, 1] |

### Why bytes over bandwidth

Batch-1 decode of a dense transformer multiplies each weight once per
token: two operations per weight, which at four bits a weight is about
four operations per byte, far below the Orin's arithmetic-to-bandwidth ratio, so the
weight stream bounds the step. Attention reads the KV cache, which grows
with context. Kernel launch, sampling and the dequantize arithmetic run at
the GPU clock; tokenizer and runtime glue run on the CPU. The three terms
are summed, not overlapped, because a batch-1 decode step is a chain of
dependent kernels with little to overlap; the overlapped variant
(`max` of the terms) is checked in step 4 and gives a gain ratio at least
as close to 1.50.

### Fitting with two points

NVIDIA publishes two rates for this model on this module: 27.7 tokens/s
at the original 15 W configuration (M 2,133, GPU 624.75, CPU 1,510.4) and
43.1 at MAXN SUPER (M 3,199, GPU 1,020, CPU 1,728). Two points cannot pin
three unknowns (`η` with `W`, `g`, `h`), so treat the fit as a feasible
set and report what holds across it.

**Result 1: the published points sit on the bandwidth boundary.** With
`h = 0` and `W / η` free, an exact fit needs `W / η = 1.37 GB`. With
`W = 1.6 GB` that is `η = 1.17`, which is impossible. With `η = 1` and
`W = 1.6 GB`, least squares on `g` reproduces both points within 0.6 %
(`g` about 7.80 s·MHz; at MAXN SUPER 15.7 ms of memory and 7.6 ms of GPU
work). So either fewer than 1.6 GB are read per token (tied embeddings,
weights kept in a smaller format than the twin assumes) or NVIDIA's two
figures were not measured identically. The model therefore takes
`W / η` as one fitted quantity bounded below by the weights' size at
peak bandwidth and above by the exact-fit value, and flags the tension
in the twin's text.

**Result 2: the processor term is near zero.** Solving exactly for `g` and
`h` with `W / η` from 1.3 to 1.6 GB gives `h` from +0.31 to −1.07 s·MHz:
negative for every `W / η` above about 1.37 GB. With `h ≥ 0` the CPU
contributes at most about 0.23 ms of a 24 ms token in the 25 W row. So the
falling CPU cap in that row costs almost nothing.

**Result 3: the 25 W prediction is stable.** Across the feasible set the
25 W row writes 41.0 to 41.3 tokens/s and the Super 15 W row 27.4 to
27.6, a ratio of 1.494 to 1.503. The twin today says 39.2 (1.42).

### Attribution (Shapley)

Splitting the log of the 15 W to 25 W gain between the memory-clock change
and the GPU-clock change, averaged over both orders (Shapley values),
with `W = 1.6 GB`, `η = 1`, `h = 0`:

```
gain = t(612, 2133) / t(918, 3199) = 1.500
memory share = ½ [ln t(612,2133)/t(612,3199) + ln t(918,2133)/t(918,3199)] / ln gain ≈ 65 %
GPU share ≈ 35 %
```

From the original configuration to MAXN SUPER (gain 1.54) the memory
share is about 62 %. The twin can show this as a two-part bar under the
rate counter.

### Context length

Adding `K(L)` to the bytes read per token (and keeping `g`):

| Context `L` | Bytes per token | 15 W | 25 W | MAXN SUPER |
|---|---|---|---|---|
| 0 | 1.600 GB | 27.6 | 41.3 | 42.9 |
| 1,024 | 1.717 GB | 26.3 | 39.5 | 40.8 |
| 4,096 | 2.070 GB | 23.2 | 34.7 | 35.8 |
| 8,192 | 2.540 GB | 20.0 | 29.9 | 30.7 |

tokens/s, estimates. The ratio between the rows stays 1.50, because both
clocks moved by the same factor; what changes is the absolute rate, which
is the number a user watching a long chat sees fall.

### Energy per token

The trace's module power is 14.5 W in the 15 W row and 24.0 W in the 25 W
row. Energy per token is 0.523 J at 27.7 tokens/s; at 25 W it is 0.612 J
with today's 39.2 (17 % more) and 0.581 J with the model's 41.3 (11 %
more). The README's "the honest cost is energy and heat" stays true, at a
smaller price.

## Data model

- `DecodeModel` (pydantic, in `engine.py`): `weight_gb`, `bytes_scale`
  (`1 / η`), `g_s_mhz`, `h_s_mhz`, `kv_bytes_per_ctx_token`, each with a
  `source` string and an `estimated` flag (the `Constant` pattern the
  physics apps use, so `scripts/sensitivity.py` can sweep it later).
- `RateBreakdown`: `memory_ms`, `gpu_ms`, `cpu_ms`, `total_ms`, `rate`,
  `joules_per_token`.
- `PowerState` gains `rateBreakdown` (optional, so older clients ignore it).

## Algorithm

1. `fit_decode(points, weight_gb, kv)`:
   solve the non-negative least-squares problem in `(g, h)` for a grid of
   `bytes_scale` from `1.0` down to the exact-fit value; keep every
   solution whose residuals are under 1 % at both points; return the
   central fit and the envelope.
2. `decode_time(mode, model, context)`: the three terms.
3. `token_rate(mode)`: `1 / decode_time` for the central fit at context 0,
   rounded to 0.1, replacing the straight line.
4. `shapley_split(before, after)`: the two-factor Shapley split above
   (memory, GPU; CPU folded into GPU when `h` is zero).
5. A self-check, run in tests: the envelope's 25 W prediction spans less
   than 1 token/s; if a source update makes it wider, the test fails and
   says the published points no longer pin the model.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `NvidiaJetsonOrinNanoSuper/backend/app/engine.py`: `MODE` table (budget,
  cores, CPU, GPU and memory clocks per row), `RATE_ORIGINAL_TOK_S = 27.7`,
  `RATE_SUPER_TOK_S = 43.1`, `token_rate(mode)` (straight line on
  `gpu_max_mhz`), `power_ledger`, `steady_temp`, `next_temp`, the trace
  (step 3 "15 W mode — 27.7 tokens per second", step 5 "25 W mode — ...
  1.4 times the rate", 39.2 tokens/s, module 24.0 W).
- `anatomy.py`: "68 to 102 GB/s" memory bandwidth as NVIDIA's claim.
- "1.4 times" appears 23 times in six files: `engine.py` (5),
  `tour.py` (7, including the signature step `same-silicon-new-budget`),
  `tests/test_tour.py` (6), `README.md` (2), `frontend/smoke.json` (2) and
  `usecases.py` (1).
- `VERIFICATION.md`: the source list for the two rates (NVIDIA's JetPack
  6.2 Super Mode blog post).
- No catalog item touches this twin's rate model (DCI-141 is a drawing of
  the mode rows).

## Implementation steps

1. Re-read NVIDIA's JetPack 6.2 post for how the two rates were measured
   (runtime, prompt and output length, whether the original figure was at
   15 W) and Meta's Llama 3.2 3B config for layers, KV heads and head
   size; record both in `VERIFICATION.md`.
2. Write `decode.py` in the twin's backend with the data model and the
   algorithm above, and a scratch notebook-free script that prints the
   envelope table.
3. Replace `token_rate` with the fitted model; update the trace text from
   "1.4 times" to the model's ratio (1.5) and 39.2 to the model's rate;
   update the README table and the tour step text.
4. Check the overlapped variant (`max` of memory and GPU terms plus the
   CPU term) and record that its 25 W ratio is within 1 % of 1.50.
5. Tests: the fit reproduces both published points within 1 %; `h` is
   non-negative and under 0.5 ms at 25 W; the 25 W prediction envelope is
   narrower than 1 token/s; the 15 W to 25 W ratio is 1.50 ± 0.01; rates
   fall monotonically with context; Shapley shares sum to 1.
6. Frontend: a two-part "where the token's time goes" bar under the rate
   counter (memory, GPU), and the context slider if DCI-141's KitView work
   has landed by then.

## Acceptance criteria

- `token_rate` for the 25 W row is the model's (about 41.3), not 39.2, and
  every place that says "1.4 times" says what the model gives.
- The twin states in one sentence that the two published rates imply about
  1.37 GB read per token at peak bandwidth, and that the twin cannot tell
  whether that is fewer bytes or a measurement difference.
- The breakdown, Shapley split and energy per token are in the trace and
  tested as above.
- The happy path's other invariants (`hardwareChanged == 0`,
  `wattsOverModeBudget == 0`, `model_fits` independent of mode) hold.

## Effort estimate

XL, **Deep reasoning** (~300k to 500k tokens). The code is small, but the
work is in the identifiability analysis: deciding which constraints are
physical, checking the overlapped and serial variants, re-sourcing how
NVIDIA measured the two figures, and rewriting a signature lesson's text
consistently across trace, README and tour without overstating a model
pinned by two points.

## Risks

- NVIDIA's two figures may come from different software versions; then
  the fit is pinned by a difference that is not the mode, and the twin
  should say the 25 W figure is a model estimate with that caveat.
- If NVIDIA later publishes a 25 W figure for this model, it replaces the
  estimate and becomes a third fit point; the code should take any number
  of points.
- Changing "1.4 times" touches the twin's signature tour step; John may
  prefer to keep the published-figure framing and add the model as a
  second reading. That choice is his.

## Status history

- 2026-12-15: Proposed (catalog run, 16:00 ET slot). All fit results,
  tables and shares computed in a scratch script from the twin's own
  constants and mode table; the KV sizes use Llama 3.2 3B's published
  configuration as remembered and must be re-read (step 1).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
