# Prefill beside in-flight decode: whole, chunked or split (DCI-303)

The last section of `#generate`, served by `GET /api/prefill`. Code:
`backend/app/prefill.py` (closed forms, the event simulation, the prose),
`tools/triton_prefill_tables.py` (the closed forms again in exact rationals,
with no import from the app), `backend/tests/test_prefill.py` (the two
compared, the simulation against both, the catalog item's table pinned).

Every number below is an estimate from a roofline model. Nothing was measured
on a server, and this is not a description of how TensorRT-LLM schedules.

## What is sourced and what is not

| Input | Value | Standing |
|---|---|---|
| HBM bandwidth, H100 SXM | 3.35 TB/s | NVIDIA's H100 page, read 2026-12-19 |
| BFLOAT16 Tensor Core, H100 SXM | 1,979 teraFLOPS, footnote "* With sparsity" | NVIDIA's H100 page, read 2026-12-19 |
| NVLink, H100 SXM | 900 GB/s | NVIDIA's H100 page (interconnect row), read 2026-12-19 |
| Chunked context exists and is off by default | `enable_chunked_context` "(default= false )" | TensorRT-LLM backend model configuration, read 2026-12-19 |
| Dense BF16 rate `F` | 989.5 teraFLOPS, half the listed figure | **estimate**; the page gives no dense figure |
| Share of it reached, `mu` | 0.6 | **estimate** |
| FLOP a parameter a token | 2 | **estimate** (the usual forward-pass count) |
| Model | 8B parameters at 16 bits, 32 layers, width 4,096, 131,072 KV bytes a token | **estimate** (as `app/generate.py`) |
| Decoding sequences `B`, replies | 32; uniform 16 to 512 tokens, mean `R` = 264 | **illustrative** (as `app/generate.py`) |
| Link for the cache | 50 GB/s (one 400 Gb/s port) | **estimate** |
| Overlap of memory and arithmetic | complete (`max`) | **assumption**; the additive bound is served beside it |

## Step cost

`N` parameters, `W = 2N` bytes of weights, `k` KV bytes a token, `beta` the
bandwidth, `F` the dense rate. One iteration that decodes `B` sequences of
mean context `c` and also runs `C` prompt tokens from prompts of length `P`:

    t_m = (W + B c k) / beta                      every step reads the weights and every live cache
    t_c = (B 2N + C (2N + 2 L d P)) / (mu F)      2 L d P: causal attention averaged over the prompt
    t   = max(t_m, t_c)                           overlap;  t_m + t_c  with none

`c = P + R/2`. A decode-only step is the same roofline with `C = 0`.

## When chunking is free

Requests finish at `B / (R t)` a second and each needs `P` prompt tokens, so
the chunk a step that keeps the slots fed is

    C* = B P / R

whatever `t` is: 62 tokens at `P = 512`. The step hides

    C_free = (mu F t_m - B 2N) / (2N + 2 L d P)

tokens under its memory time: 173.7 at `P = 512`, where `t_m` = 5.58 ms. The
two meet where `B 2N + (B P / R)(2N + 2 L d P) = mu F t_m(P)`, a quadratic in
`P` because `t_m` grows with `P` too:

    (2 L d B / R) P^2 + (2N B / R - mu F B k / beta) P + (2N B - mu F (W + B (R/2) k) / beta) = 0

Its positive root is **1,926 tokens** (the tool solves the quadratic, the
backend bisects, and they agree to nine figures). With `t_m` wrongly held at
its 512-token value the answer is 1,412: the longer cache widens the shadow
it hides under.

| Prompt | Need a step | Free a step | t_m ms | Chunked step ms | Additive ms | Chunked req/s a GPU | Whole step ms | Split prefill ms | Prefill GPUs per decode GPU | Split req/s a GPU | KV MB | Over 400 Gb/s ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 512 | 62 | 174 | 5.58 | 5.58 | 8.13 | 21.7 | 14.8 | 13.9 | 0.30 | 16.7 | 67 | 1.3 |
| 1,024 | 124 | 196 | 6.22 | 6.22 | 10.49 | 19.5 | 28.9 | 28.1 | 0.55 | 12.6 | 134 | 2.7 |
| 2,048 | 248 | 238 | 7.51 | 7.78 | 15.28 | 15.6 | 57.9 | 57.0 | 0.92 | 8.4 | 268 | 5.4 |
| 4,096 | 496 | 320 | 10.07 | 15.14 | 25.21 | 8.0 | 118.7 | 117.8 | 1.42 | 5.0 | 537 | 10.7 |
| 8,192 | 993 | 469 | 15.20 | 31.21 | 46.41 | 3.9 | 251.3 | 250.4 | 2.00 | 2.7 | 1,074 | 21.5 |

`python3 tools/triton_prefill_tables.py` prints it.

## Split serving

A prefill GPU spends `P (2N + 2 L d P) / (mu F)` a prompt. A decode GPU,
never interrupted, steps at `t_d = max(t_m, B 2N / (mu F))` and finishes
`B / (R t_d)` requests a second. Prefill GPUs per decode GPU is that rate
times the prefill time; requests per GPU is the decode rate over one plus the
ratio. The cache, `P k` bytes, crosses once.

**Split never beats chunked on requests per GPU.** Split serves
`B / (R t_d + B P q / mu F)` a GPU with `q = 2N + 2 L d P`; chunked serves
`B / max(R t_m, (B 2N R + B P q) / mu F)`. `R t_d + B P q / mu F` is at least
either branch of the `max`, so the split figure is never larger. What
splitting buys is the token gap, and only past the 1,926-token limit: 10.07
ms against 15.14 at 4,096 tokens.

The decision is a service-level one. With a token-gap target `g`: chunk if
`g >=` the chunked step; split if `t_d <= g <` the chunked step, and buy the
table's ratio of prefill GPUs; otherwise neither meets it at `B` sequences.
The page applies this rule to the served rows (`frontend/src/prefill.ts`).

## Time to first token

The last chunk of a prompt yields the first token. Chunked at `C` tokens a
step, the chunk budget is a server of `C / t` tokens a second and a prompt a
job of `P` tokens. With Poisson arrivals at rate `lambda` below capacity:

    n      = lambda R W / beta / (1 - lambda R c k / beta)      sequences decoding (n = lambda R t_m(n))
    S      = (P / C) t,   rho = lambda S
    TTFT   = t_m / 2  +  rho S / (2 (1 - rho))  +  ceil(P / C) t

The middle term is the M/D/1 wait. The first is the wait for the iteration
in progress to end, and the last rounds the prompt up to whole steps; the
catalog item left both out, and without them the form reads 16% under the
simulation. At 70% load and `C` at the free budget: 21.3 ms closed, 21.7
simulated. At `C` = 63 (the steady need): 98.6 closed, 105.5 simulated, with
nobody's token gap changed. The chunk size is a dial with a free region.

Split: half the M/M/c wait for a prefill GPU (the usual fixed-service
correction), the pass, and the trip.

## The simulation

`serve()` steps one GPU by iterations over seeded requests
(`generate.requests`): decode every live sequence, run up to the chunk budget
of prompt tokens first come first served, take `max(t_m, t_c)` of what the
step really held. A prefilled prompt waits for a slot with its cache; prefill
runs at most `B` prompts ahead. A request is one prefill and `R - 1` decode
steps. The split pool is a first-come queue for whole prefill GPUs, the trip,
and decode GPUs dealt round robin.

| Run | Simulated | Closed form |
|---|---|---|
| Chunked, 512, saturated: requests/s | 21.61 | 21.71 |
| Chunked, 4,096, saturated: requests/s, gap | 7.90, 15.14 ms | 8.01, 15.14 ms |
| Split 3 + 1, 512, saturated: requests/s a GPU | 16.20 | 16.28 |
| Split 2 + 3, 4,096, saturated: requests/s a GPU, gap | 4.81, 10.04 ms | 4.81, 10.07 ms |
| Whole, 512, 70%: token gap mean, p99 | 6.44, 14.78 ms | (none offered) |

Tests hold requests per GPU within 2% and mean time to first token within
10% at loads up to 70%, over four seeds.

What the simulation shows that the closed forms do not:

- Live sequences are length-biased: the mean context is `P + E[L(L+1)] /
  (2 E[L])`, about 683 tokens at `P` = 512, not `P + R/2` = 644. The step is
  0.9% longer than the closed form's.
- Past the limit, a chunk fixed at exactly the need runs on a knife edge and
  about 3% of slot-steps go empty (30.9 of 32 sequences live at 4,096).
- A whole prompt in one step puts a 14.8 ms gap in every decoding user's
  stream; chunking's worst gap stays at the memory time.

## A resume is a prefill

`max_utilization` pauses a sequence and drops its cache. `app/generate.py`
counts the tokens to rebuild (10,996 over 21 pauses in its tight-cache run)
and charges nothing. Priced at the prefill rate with every paused context at
the mean (524 tokens): 14.2 ms a resume, 0.30 s in a 583 s run. The generate
route is unchanged; the price is served on `/api/prefill` (`resume`).

## Differences from the catalog item

| Catalog item | Built | Why |
|---|---|---|
| "about 175 prompt tokens" free at 512 | 173.7 | The item divided the spare arithmetic by `2N`; a prompt token also pays `2 L d P` of attention. `test_where_the_arithmetic_differs_from_the_catalog_item` pins both. |
| Hidden limit "P ~ 1,920"; "about 1,440" with `t_m` frozen | 1,926; 1,412 | Exact root of the quadratic; the item's were rounded from a scratch script. |
| `F_peak` = 989 x 10^12 "to be re-read" | 989.5 x 10^12, labelled an estimate | NVIDIA's page lists 1,979 for BFLOAT16 "with sparsity" and gives no dense figure. Half is this twin's reading. 989 on that page is the TF32 row, also "with sparsity". |
| Split decode rate `B / (R t_m)` always | `B / (R max(t_m, B 2N / mu F))` | At 128 sequences and `mu` = 0.2 decode alone is compute-bound and the item's formula puts split above chunked. No served row changes. |
| TTFT 16 ms + about 4 ms of queue "at full decode load" | 21.3 ms at 70% load, with the half-step wait and whole-step rounding | At full decode load the decode queue itself is critical, so the open-loop figure is given below capacity. |
| Lone 512-token prompt at the need: "8.3 steps, 46 ms" | 9 steps, 50.2 ms | A prompt finishes on a step boundary. |
| `mode` on the generate endpoint, `mode="none"` | A route of its own, `GET /api/prefill` | Keeps `GET /api/generate` byte-identical with no parameter to check. |
| `KvRun.resume_ms` | `resume` on `/api/prefill` | Same reason. |
| A graded lab, "Chunk, whole or split" | Built 2026-12-26 on a grading path of its own (`app/prefill_lab.py`, `/api/prefill/labs`) | This twin's other labs grade a `Scenario` through the trace engine; a prefill configuration is not one, so `/api/labs` and `/api/explain` stay byte-identical. See "The lab" below. |
| "The lab exposes mu" | A slider (0.2 to 0.9) on `POST /api/prefill/attempt`, and a lab criterion `mu <= 0.6` | A higher `mu` would pass the lab by assuming a faster GPU; a lower one is allowed and shows the chunked answer breaking. |
| NVLink "0.6 ms" for 537 MB | served as `kvNvlinkMs` | 900 GB/s is NVIDIA's interconnect figure for the H100 SXM; a cache crossing between servers does not ride NVLink, so the page leads with the 400 Gb/s link. |

## The lab (2026-12-26)

One configuration at full decode load, per GPU that decodes, with `B` slots:

    C* = B P / R                     need, prompt tokens a step
    C  = chunk, or max(floor(free), C*)    the scheduler's rule (prefill.serve)
    a  = min(C, C*),  f = a / C
    mean gap = f t(C) + (1 - f) t(0),   slowest gap = t(C),   t(c) = max(t_m, t_c(B, c))
    requests a second = (a / P) / mean gap

Whole is `C = P`. Split: `min(d B / (R t(0)), p / t_prefill)` over `d + p`
GPUs. With a starved budget or a pool short on one side fewer than `B`
sequences are live and the true memory time is shorter, so those gaps are an
upper bound. `tools/triton_prefill_tables.py` gains `attempt()` (exact
rationals) and `compute_bound_requests_per_s()`; `tests/test_prefill_lab.py`
compares them on 960 configurations (rel 1e-9) and the hidden limit against
the quadratic root at 16 (B, mu) pairs (rel 1e-6).

At the default attempt the outcome is the table's row exactly (15.14 ms,
8.01 requests a second at 4,096 tokens).

| Attempt (P = 4,096, mu = 0.6) | Slowest gap | Requests/s per GPU | Grade |
|---|---|---|---|
| Chunked, B = 32 (start) | 15.14 ms | 8.01 | fails the gap, 46 |
| Chunked, B = 24 (reference) | 11.36 ms | 8.01 | 100 |
| Chunked, B = 25 (largest that passes) | 11.83 ms | 8.01 | 100 |
| Chunked, B = 26 | 12.30 ms | 8.01 | fails |
| Whole, B = 24 | 118.4 ms (mean 18.7) | 4.86 | fails the gap |
| Split 2 + 3 | 10.07 ms | 4.82 | 73 |
| Split 5 + 7, B = 32 (best pool up to 8 + 12 at 32 slots) | 10.07 ms | 4.95 | 74 |
| Split 3 + 5, B = 43 (best on eight GPUs, slots free) | 11.89 ms | 5.14 | 75 |
| Split 10 + 16, B = 43 (best the inputs allow) | 11.89 ms | 5.22 | 76 |
| Chunked, B = 24, mu = 0.4 | 17.03 ms | 5.34 | fails the gap |
| Split 5 + 7, mu = 0.4 | 10.07 ms | 3.30 | fails the work floor |

From B = 16 to 32 the step is compute-bound and the rate is 8.006 requests a
second whatever B is: `mu F / (2N R + P q)` = 593.7e12 / 74.1e12. This
narrows the page's decision rule (served in `finding`, unchanged so
`/api/prefill` stays byte-identical; the page prints the limit beside it): "split if t_m <= target < chunked
step" holds at 32 slots, but cutting the slots meets the same target at
about 1.5 to 1.7 times the split pool's requests per GPU, and at every length
in the table the best chunked slot count is never beaten by a split pool. What the split pool keeps
is a gap that does not depend on `mu`. Not modelled here: the KV memory a
slot count needs, and queueing for the first token.

## Not modelled

Attention's arithmetic during decode (it is in `t_m` through the cache read);
prefix or KV reuse; batching several prompts on a prefill GPU (under this
model it would not change the rate, the pass being compute-bound); partial
overlap of memory and arithmetic between the two bounds; KV block sizes
(TensorRT-LLM asks for chunks in multiples of the cache block); anything
NVIDIA Dynamo's planner or router does.
