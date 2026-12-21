# Accumulator precision and summation order (DCI-388)

The twin has a `dtype` on every workload and used it for bytes and for the
tensor path's throughput. It never used it for numbers: the C panel showed
exact sums in every format. This adds a replay that rounds every addition the
trace makes, in the trace's own order, and reports what a narrower
accumulator would hold.

Code: `backend/app/numerics.py` (pure). Independent check:
`tools/accumulator_tables.py`. Tests: `backend/tests/test_numerics.py`,
`frontend/tests/numerics.test.mjs`. Routes: `POST /api/numerics`,
`GET /api/numerics/study`. UI: `#numerics` (the Numerics panel and the C grid).

Nothing in `/api/simulate` changed. The replay is a separate route that reads
the trace `simulate()` returns and never alters it.

## Sources

None read for this item. The format parameters (IEEE 754 binary32 and
binary16, and bfloat16 as binary32's exponent with an 8-bit significand), the
rounding rule, Higham's running-sum bound and SplitMix64 are written from
memory. What stands in for a citation is a check: `round_to` agrees with the C
library's own conversions (`struct` codes `e` and `f`) on 100,000 values, and
with exact rational arithmetic in all three formats. The catalog spec cites
Higham, *Accuracy and Stability of Numerical Algorithms*, and Higham and Mary
(2019); neither was opened today, so nothing here is attributed to them beyond
the name of the bound.

## Model

Formats, round to nearest with ties to even; p is the significand's bits and
u = 2^-p the unit roundoff:

| Format | p | u | Whole numbers exact to | Largest finite |
|---|---|---|---|---|
| fp32 | 24 | 2^-24 = 5.96e-8 | 16,777,216 | 3.40e38 |
| fp16 | 11 | 2^-11 = 4.88e-4 | 2,048 | 65,504 |
| bf16 | 8 | 2^-8 = 3.91e-3 | 256 | 3.40e38 |

For a cell C[i][j] = sum over k < K of a_ik b_kj:

1. Inputs are rounded to the workload's dtype (the input format).
2. Each product is formed in fp32. Two significands of at most 11 bits give
   at most 22, so for fp16 and bf16 inputs the product is exact. For fp32
   inputs it is rounded to fp32, and the response counts how often
   (`productsRounded`; zero on the twin's operands).
3. The exact reference is the exact sum of those products, so the reported
   error is the accumulation's alone. Error is always |computed - exact| over
   the sum of |x_k|.
4. **Running order:** s <- fl_acc(s + x_k), one rounded addition a rank.
5. **Chunked order** (the switch "sum each step's ranks first"): a compute
   state that takes r ranks sums its r products in fp32, in rank order, and
   adds that one number to the accumulator: s <- fl_acc(s + fl_32(sum)).
6. **Split-K** (analysis, not a schedule the engine emits): P running sums
   over contiguous shares [K w / P, K (w + 1) / P) in the accumulator's
   format, added in fp32.

Each addition is rounded once. `add()` forms the double sum, recovers what
the double lost with a two-sum, and uses it only to break an apparent tie.

## The order of additions, read off the engine

**Claim.** In every single-die matmul trace, each C cell receives ranks
0, 1, ..., K - 1 in that order, and nothing else touches its accumulator.

*Argument.* `_simulate_serial` loops over output tiles; inside a tile it loops
`for tk, (k0, k1) in enumerate(k_ranges)` and inside that `while kk < k1`,
emitting one compute state per step with `k = kk` after the step and
`ranks_per_step = ranks`. `_simulate_pipelined` first flattens the same two
loops into `events` (tiles outer, k-tiles inner, both ascending) and then
walks `events` in order with the same inner `while`. In both, a tile's cells
are fixed (`tile_cells`), tiles partition C, and a tile's events are
contiguous. So for any cell the compute states that include it are exactly
its tile's, in ascending k, covering [0, K) with no gap. The tile order
(`tile_order`, the L2 plan) permutes tiles, not ranks; the host link adds
states with no tile; `smem_layout` and the L2 change costs only.

**Consequence (question 2).** In the running order the computed C is the same
bits for every tile size, with double buffering on or off, for every tile
order, with or without the L2, and on the scalar and tensor paths alike. The
tests take the SHA-256 of C over ten schedules and three accumulators and get
one digest each. Tiling changes which bytes move and when, never the order of
one cell's additions.

**What the replay enforces.** It raises `ValueError` unless every compute
state starts at the depth its cells are at, and unless every cell ends at K.
A future schedule that reorders k (stream-K in the trace) fails loudly here
and at DCI-390's depth identity, not silently.

**The exception the spec did not state.** With the chunk switch on, the
tile size does matter on the tensor path: a step never crosses a k-tile
(`ranks = min(mma_k, k1 - kk)`), so a tile under 16 ranks shortens the chunk.
Tile 0, 32 and 16 give one answer; 8 and 4 give two others.

## Results on the twin's own operands

`make_operands` gives whole numbers 1 to 9, exact in all three formats;
products are at most 81. Every partial sum is therefore a whole number, and an
accumulator is exact for as long as the sums stay within "whole numbers exact
to" above.

Running order (any tile size, either path):

| N | Largest cell | fp16 accumulator | bf16 accumulator |
|---|---|---|---|
| 8 | 254 | 0 of 64 wrong | 0 of 64 |
| 16 | 503 | 0 of 256 | 210 of 256, worst 0.80% (C[2][5]: 500 -> 496), 17 additions that changed nothing |
| 32 | 970 | 0 of 1,024 | 919 of 1,024, worst 1.29% (C[8][4]: 695 -> 704), 429 |
| 64 | 1,866 | 0 of 4,096 | 4,047 of 4,096, worst 2.74% (C[1][2]: 1,791 -> 1,840), 9,652 |

fp16 is exact because 1,866 < 2,048. bf16 is exact at N = 8 because
254 < 256; the first wrong cells are at N = 10 (21 of 100).

Tensor path (16 ranks a step), bf16 accumulator, chunk switch on:

| N | Tile 0 / 32 / 16 | Tile 8 | Tile 4 | Switch off |
|---|---|---|---|---|
| 16 | 134 wrong, 0.300% | 134, 0.300% | 158, 0.546% | 210, 0.800% |
| 32 | 786, 0.443% | 802, 0.498% | 892, 0.834% | 919, 1.295% |
| 64 | 3,823, 0.583% | 3,984, 0.697% | 3,830, 1.273% | 4,047, 2.736% |

The switch cuts the worst error by a factor of about 4.7 at N = 64 and leaves
most cells still wrong, because a cell between 1,024 and 2,048 must land on a
multiple of 8 whatever the order. On the scalar path the switch does nothing
(a step is one rank).

Split-K, bf16 workers, fp32 reduction: at N = 64, 2 workers leave 4,040 cells
wrong (worst 1.19%), 4 leave 3,676 (0.447%), 16 leave none: each worker then
sums four products and stays under 256, and fp32 adds the partials exactly.

## Bounds (worst case)

For n rounded additions in a format with unit roundoff u,
|computed - exact| <= gamma_n * sum|x|, gamma_n = n u / (1 - n u), valid while
n u < 1.

How many additions round: adding K terms to zero makes K additions, and the
first, 0 + x, is exact only when x is already a value of the format. The
textbook count K - 1 assumes that. A product formed in fp32 is not a value of
a 16-bit format, so:

- running, fp32 accumulator: gamma_{K-1};
- running, fp16 or bf16 accumulator: gamma_K;
- chunked, block b in fp32, B = ceil(K/b) block sums in the accumulator:
  (1 + gamma32_{b-1})(1 + gamma_acc_B) - 1. The served bound uses the number
  of steps the trace took for B;
- blocked all in one format (the study's sqrt(K) column):
  (1 + gamma_b)(1 + gamma_{B-1}) - 1, minimised near b = sqrt(K).

A one-term example shows K - 1 is wrong for a narrow accumulator: x = 1 +
2^-11 - 2^-20 is an fp32 value, and one addition into an empty fp16
accumulator already errs by nearly u, where gamma_0 = 0 would allow nothing.

| K | fp16 running | fp16 in sqrt(K) blocks | fp16, 16-rank fp32 chunks | bf16 running | fp32 running |
|---|---|---|---|---|---|
| 64 | 3.23e-2 | 7.36e-3 | 1.96e-3 | 0.333 | 3.76e-6 |
| 256 | 0.143 | 1.53e-2 | 7.87e-3 | none | 1.52e-5 |
| 1,024 | 1.00 | 3.15e-2 | 3.23e-2 | none | 6.10e-5 |
| 4,096 | none | 6.50e-2 | 0.143 | none | 2.44e-4 |

"none" means n u >= 1: the formula says nothing. Every replay and 300 random
signed sums are checked to sit inside these.

## Stagnation (question 4)

A sum S in [2^e, 2^(e+1)) is a multiple of the spacing d = 2^(e-p+1). A
positive term below d/2 is rounded away; at exactly d/2 the sum sits on a tie
and moves on every second value.

On the twin's operands this is why bf16 additions "change nothing": from 512
up the spacing is 4 and adding 1 is lost.

For terms x = U V with U, V uniform on (0, 1): mean 1/4, P(x < t) =
t - t ln t. A term is rounded to the nearest multiple of d, so the mean step
is the sum over j of j d P((j - 1/2) d < x < (j + 1/2) d).

| Sum in | fp16 spacing | Terms lost | Mean step | Low by |
|---|---|---|---|---|
| [64, 128) | 0.0625 | 14.0% | 0.2492 | 0.3% |
| [128, 256) | 0.125 | 23.6% | 0.2472 | 1.1% |
| [256, 512) | 0.25 | 38.5% | 0.2404 | 3.8% |
| [512, 1,024) | 0.5 | 59.7% | 0.2188 | 12.5% |
| [1,024, 2,048) | 1 | 84.7% | 0.1534 | 38.6% |
| [2,048, ...) | 2 | 100% | 0 | 100% |

bf16 has the same rows 8 times earlier in value: full stall from 256. The
backend uses the closed form; the tool integrates the rounded step against
the density -ln x by Simpson's rule and agrees to 2e-6.

A mean-field walk (each term adds its binade's mean step) ends K = 4,096 at
949.7 for fp16 (7.25% low; the study measures 7.03%) and at 256.1 for bf16
(75.0% low; measured 75.0%). It is a model of the typical end, not a bound.

## Seeded study past K = 64

Data: SplitMix64, seed 388; K products of two draws, each rounded to bf16;
12 trials; mean of |computed - exact| / sum|x|. Both implementations generate
the stream themselves and agree bit for bit on the sums. These are estimates
of typical behaviour on this data.

Positive data, U(0,1) x U(0,1):

| K | fp32 run | fp16 run | bf16 run | fp16 blocks of 16 | fp16 blocks of sqrt(K) | fp16, 16-rank fp32 chunks | fp16 split 16 -> fp32 |
|---|---|---|---|---|---|---|---|
| 16 | 3.1e-9 | 5.1e-4 | 3.8e-3 | 5.1e-4 | 2.6e-4 | 2.3e-4 | 6.7e-5 |
| 64 | 4.3e-8 | 8.1e-4 | 6.9e-3 | 3.7e-4 | 3.6e-4 | 3.1e-4 | 6.0e-5 |
| 256 | 9.1e-8 | 1.4e-3 | 2.5e-2 | 4.8e-4 | 4.8e-4 | 5.1e-4 | 5.3e-5 |
| 1,024 | 2.2e-7 | 6.5e-3 | 0.215 | 7.1e-4 | 4.8e-4 | 9.5e-4 | 1.8e-4 |
| 4,096 | 8.0e-7 | 7.0e-2 | 0.750 | 2.2e-3 | 7.5e-4 | 2.1e-3 | 6.8e-4 |

Centred data, (2U - 1) x (2U - 1), K = 4,096: fp16 running 2.1e-4, in sqrt(K)
blocks 3.6e-5, bf16 running 1.3e-3. No stagnation, because the sum does not
grow.

## Assumptions

- One accumulator per C cell in the stated format, each addition correctly
  rounded once. A machine that adds in fp32 and then narrows to bf16 rounds
  twice and can differ: 1 + (2^-8 + 2^-30) gives 1 + 2^-7 here and 1 that
  way. On the twin's whole-number operands the two agree, because every sum
  is exact in fp32.
- Products exact or fp32-rounded as above; no fused multiply-add.
- No overflow handling beyond IEEE's (overflow goes to infinity and the error
  reads as infinite). It cannot occur at the twin's sizes: the largest cell
  is 1,866.
- The chunk switch is a modelling choice. No vendor's accumulator width or
  chunking is claimed.
- int8, fp8 and fp4 are refused (422): they need saturation and scaling
  rules this item does not have.

## What would falsify it

- A trace in which some cell's ranks do not arrive in order from 0: the
  replay raises, and the tile-size identity would no longer be a theorem.
- `round_to` disagreeing with the C library on any double (the 100,000-value
  test), or with exact rationals in bf16.
- Any replay or random sum outside its bound.
- A measurement on real hardware showing a bf16-output matmul that matches
  the exact sum where this predicts 4,047 wrong cells: that would mean the
  machine accumulates wider than its output format, which is the likeliest
  way this model is wrong about a product, and the reason the page claims
  nothing about one.

## Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| `numerics`, `acc_dtype`, `chunk_sum`, `split_k` as `Workload` fields, read-outs on `SimState` and `Summary` | A separate route, `POST /api/numerics`, with `NumericsParams`; `Workload`, `SimState` and `Summary` untouched | Zero risk to existing answers and golden digests; the MoE and droop items set the pattern |
| Running bound gamma_{K-1}, tabled as (K - 1) u: 3.1e-2, 0.125, 0.50 at K = 64, 256, 1,024 (fp16) | gamma_K for a 16-bit accumulator: 3.23e-2, 0.143, 1.00 | The first addition rounds when the term is an fp32 product; and gamma, not its first-order term, is the bound |
| Blocked bound 2 sqrt(K) u = 6.3e-2 at K = 4,096 | 6.50e-2 | Exact product form with the right addition counts |
| fp16 blocked at sqrt(K), K = 4,096: 0.034% (seed 386, NumPy, not in the repo) | 0.075% (seed 388, 12 trials) | The prototype is not reproducible; the ratio to the running sum is 93, not the spec's 215 |
| Other prototype figures (fp16 run 7.3e-2, bf16 0.749, blocked-16 1.9e-3, split 6.6e-4 at K = 4,096; 7.6e-3 at K = 1,024) | 7.03e-2, 0.750, 2.2e-3, 6.8e-4; 6.5e-3 | Different seed and trial count; same picture |
| Zero-mean data N(0,1) x N(0,1): 1.5e-4, 2.8e-5, 8.3e-4 | (2U-1) x (2U-1): 2.1e-4, 3.6e-5, 1.3e-3 | Uniform draws need no libm, so the stream is bit-identical in both implementations |
| "bf16 is wrong on screen from N = 16" | First wrong at N = 10 (21 of 100) | Computed |
| "the tile-size slider changes nothing" | True in the running order; with the chunk switch on, tiles under 16 ranks change C | Read off the engine: a step never crosses a k-tile |
| `round_to` via `struct`, bf16 by rounding fp32's low 16 bits | Direct rounding from the double with `frexp`/`ldexp`; `struct` is the test's reference | fp32-then-bf16 rounds twice; the spec's bf16 rule is tested on values fp32 holds |
| Identity 6 against NumPy `float16` | Against `struct` `e`/`f` and exact rationals | The venv has no NumPy; the C conversions are the same IEEE operations |
| `stagnation_point(fmt, x_typical)` | `stall_from(fmt, term)`, served for the smallest, mean and largest product | Same idea; three terms say more than one |
| Counters shows the error and the stalled count | The Numerics panel shows them | Keeps `Counters.tsx` untouched |
| A tour step | Not built | GPU's tour is the spec_18 CUDA lesson tour of recordings; it has no place for a simulator step |
| `mlp_step` and `llm_decode` | Not built: 422 | The spec leaves it as a decision |

## Decisions for the owner

1. Should the replay reach `mlp_step` (its operands are small fractions, so
   rounding would change the loss curve) and `llm_decode`?
2. Keep "bf16 accumulator = one correct rounding per addition", or model
   "add in fp32, then narrow"? They differ only off whole-number data.
3. Should the tile-size finding under the chunk switch be a lesson of its
   own, or stay a sentence in the panel?
4. A prebaked static-hosting body for `#numerics` (GPU/scripts/gen_static_json.py)
   would spare the hosted page a Pyodide load; not added.
