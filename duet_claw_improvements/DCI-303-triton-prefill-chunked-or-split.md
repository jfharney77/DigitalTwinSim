# DCI-303 Prefill in NvidiaTriton's in-flight batching, chunked or split: a 5.6 ms decode step hides about 175 prompt tokens of arithmetic, so the twin's 512-token prompts cost nothing and prompts up to about 1,900 tokens stay hidden at full decode load; from about 2,000 tokens the prompts set the step, and at 4,096 tokens one GPU doing both serves 8.0 requests/s at a 15.1 ms token gap while a split prefill/decode pool serves 5.0 per GPU at 10.1 ms, so splitting buys the token gap, not throughput (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-14

## Summary

NvidiaTriton's in-flight batching model (DCI-119) runs decode steps only.
Its own README says so: "Not modelled: prefill (the prompt's own pass),
which flatters in-flight batching's time to first token and makes a resume
free." Every server that batches in flight has to decide what to do with a
new prompt: run it whole inside a step (every decoding user stalls), split
it into chunks that ride along with decode steps (chunked prefill), or send
it to separate GPUs and ship the KV cache over (disaggregated serving).

This item adds prefill to the model with a roofline step cost, derives when
chunking is free, and compares chunked and split serving on throughput per
GPU, token gap (time per output token, TPOT) and time to first token (TTFT).
On the twin's own constants (an 8B model at 16 bits, 131,072 KV bytes a
token, 3.35 TB/s) plus one compute rate, the answers are:

| Prompt tokens | Chunk a step | Decode memory time | Chunked step | Chunked req/s per GPU | Split: prefill ms a prompt | Prefill GPUs per decode GPU | Split req/s per GPU | KV per request | Over 400 Gb/s |
|---|---|---|---|---|---|---|---|---|---|
| 512 | 62 | 5.58 ms | 5.58 ms | 21.7 | 13.9 | 0.30 | 16.7 | 67 MB | 1.3 ms |
| 1,024 | 124 | 6.22 ms | 6.22 ms | 19.5 | 28.1 | 0.55 | 12.6 | 134 MB | 2.7 ms |
| 2,048 | 248 | 7.51 ms | 7.78 ms | 15.6 | 57.0 | 0.92 | 8.4 | 268 MB | 5.4 ms |
| 4,096 | 496 | 10.07 ms | 15.14 ms | 8.0 | 117.8 | 1.42 | 5.0 | 537 MB | 10.7 ms |
| 8,192 | 993 | 15.20 ms | 31.21 ms | 3.9 | 250.4 | 2.00 | 2.7 | 1,074 MB | 21.5 ms |

(B = 32 decoding sequences, mean reply R = 264 tokens, compute at 60 % of
H100 SXM dense BF16; every row is an estimate from the model below.)

The pattern: chunking is free while the prompts' arithmetic fits under the
decode step's memory time; past that, the step becomes compute-bound and
every user's token gap grows. Splitting keeps the gap at the memory time,
but the prefill GPUs sit beside the decode GPUs, so requests per GPU fall.

## Motivation

- It closes the gap the twin's README names, and it makes `max_utilization`'s
  resumes cost what they cost (a paused sequence's context is a prefill).
- Chunked prefill and prefill/decode disaggregation are the two current
  answers in serving systems; a reader choosing between them needs exactly
  this table.
- Not a duplicate: DCI-034 (batch delay), DCI-039 (KV fit), DCI-045
  (speculative decoding), DCI-119 (in-flight batching), DCI-154 (HBM
  placement) and DCI-281 (execution strip) all leave prefill out; the GPU
  twin's `llm.py` and `attention.py` model one request's phases, not a
  shared server's scheduling.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `NvidiaTriton/backend/app/models.py`: `GenerateConfig` (`weight_bytes`,
  `kv_bytes_per_token`, `hbm_bytes_per_s`, `prompt_tokens`, `reply_min /
  max`, `step_ms_8`, `step_ms_32`, ...), `GenerateRun` (with `mean_ttft_s`),
  `KvRun` (`recomputed_tokens`, "Its time is not modelled (prefill is not)").
- `NvidiaTriton/README.md`: the constants (16 GB of weights, 131,072 bytes a
  token, 3.35 TB/s from NVIDIA's H100 page, 512-token prompt, `max_tokens`
  512) and the "Not modelled: prefill" line.
- The step-time module `app/generate.py` that the models describe is not in
  `15ddf9c5` (DCI-234's missing files), so it has to land first.

## The model

### Step cost (roofline)

Let N be the parameter count (8 × 10⁹), W = 2N bytes of weights, k the KV
bytes per token (131,072), β the HBM bandwidth (3.35 × 10¹² B/s), and
F = μ·F_peak the achieved arithmetic rate. F_peak = 989 × 10¹² FLOP/s
(NVIDIA lists 1,979 TFLOPS of BF16 "with sparsity" for H100 SXM; dense is
half; to be re-read), and μ = 0.6 is an estimate of the model FLOP
utilisation a large prefill reaches.

One iteration that decodes B sequences of mean context c and also
processes C prompt tokens from prompts of length P costs

- memory time  t_m = (W + B·c·k) / β, because every step reads all the
  weights and every live sequence's cache;
- compute time t_c = [B·2N + C·(2N + 2·L·d·P)] / F, where L = 32 layers and
  d = 4,096 is the model width. The second term in the bracket is causal
  attention averaged over the prompt: a prompt of P tokens costs
  2·L·d·P² FLOP of attention in total, so 2·L·d·P a token on average;

and the step takes t = max(t_m, t_c) (the overlap assumption; a lab shows
how much an additive model changes the table).

### When chunking is free

At P = 512 and c = P + R/2 = 644, t_m = 5.58 ms. The step can carry
F·t_m / 2N ≈ 210 tokens of arithmetic before compute exceeds memory time,
of which B = 32 are the decode tokens, leaving about 175 prompt tokens per
step "under the memory shadow".

In steady state the server must prefill as many prompt tokens as it
finishes requests times P. Requests finish at λ = B / (R·t) per second, so
the chunk needed per step is

  C* = λ·P·t = B·P / R,

independent of t: 62 tokens at P = 512. Since 62 < 175, chunking costs
nothing. The longest prompt that stays hidden at full decode load is where
C* meets what the step can carry: B·2N + (B·P/R)·(2N + 2·L·d·P) =
F·t_m(P), with t_m evaluated at c = P + R/2 because a longer prompt also
makes the cache read longer. Solved by bisection, P ≈ 1,920 tokens (about
1,440 if t_m were held at its 512-token value, which is the mistake to
avoid: the longer cache widens the shadow it hides under). The table's
2,048-token row is just past it, compute-bound by 0.27 ms.

### Time to first token, chunked

A prompt chunked at C per step needs ⌈P/C⌉ steps. With the chunk set to
the steady-state need (62 tokens), a 512-token prompt waits about 8.3
steps, 46 ms; with the chunk raised to the free budget (175), 2.9 steps,
16 ms, at no cost to anyone's token gap. So the chunk size is a dial with a
free region, and the scheduler should run at the top of it.

Under Poisson arrivals at rate λ the prompts queue for the chunk budget:
model the chunk budget as a server of rate F_free = (F·t_m/2N − B)/t_m
tokens a second serving jobs of size P, an M/D/1 queue with load
ρ = λ·P / F_free, giving mean wait ρ·(P/F_free) / (2(1 − ρ)). At P = 512
and full decode load, ρ = 21.7 × 512 / 31,400 ≈ 0.35, so the mean queue
adds about 4 ms to the 16 ms.

### Split serving

A prefill GPU spends P·(2N + 2·L·d·P)/F seconds a prompt (13.9 ms at 512,
118 ms at 4,096); a decode GPU, never interrupted, steps at t_m and
finishes B/(R·t_m) requests a second. The ratio of prefill to decode GPUs
that keeps both busy is that rate times the prefill time (0.30 at 512, 1.42
at 4,096), and requests per GPU are the decode rate divided by (1 + ratio).
Each request's cache, P·k bytes, crosses from the prefill GPU to the decode
GPU: 537 MB at 4,096 tokens, 0.6 ms on 900 GB/s NVLink and 10.7 ms on a
400 Gb/s NIC (50 GB/s), added to TTFT once and overlapped with nothing.

### The finding

Splitting never wins on requests per GPU in this table (16.7 < 21.7 at 512,
5.0 < 8.0 at 4,096): a split pool pays for prefill on GPUs that do nothing
else, while the chunked server gets the first ~175 tokens a step for free
and the rest at the same arithmetic price. What splitting buys is the token
gap: 10.1 ms instead of 15.1 ms at 4,096 tokens. So the decision rule is a
service-level one: if the TPOT target is below the chunked step at the
expected prompt length, split, and buy the ratio of prefill GPUs the table
gives; otherwise chunk at the top of the free budget.

## Data model

```python
class PrefillConfig(CamelModel):
    mode: Literal["none", "whole", "chunked", "split"] = "none"
    chunk_tokens: int | None = None       # None: the free budget
    mfu: float = 0.6                      # estimate
    peak_flops: float = 989e12            # NVIDIA, dense BF16, to re-read
    layers: int = 32
    d_model: int = 4096
    prefill_gpus: float = 0.0             # split mode
    kv_link_bytes_per_s: float = 50e9     # split mode, 400 Gb/s NIC

class PrefillRun(CamelModel):
    mode: str
    prompt_tokens: int
    step_ms: float
    free_tokens_per_step: int
    chunk_tokens: int
    requests_per_s_per_gpu: float
    tpot_ms: float
    mean_ttft_ms: float
    p99_ttft_ms: float
    prefill_gpus_per_decode_gpu: float
```

`mode="none"` reproduces today's trace and goldens exactly.

## Algorithm

1. Closed forms above, in `app/prefill.py`, pure.
2. A seeded event simulation of one server (chunked) and one pool (split)
   on Poisson arrivals with the twin's reply-length distribution, stepping
   by iterations, to check the closed forms and give p99 TTFT.
3. `max_utilization` resumes become prefills of the paused context, so
   `KvRun` gains `resume_ms`.

## Implementation steps

1. Land DCI-234 and `app/generate.py` so the twin imports.
2. Re-read NVIDIA's H100 page for the dense BF16 figure and TensorRT-LLM's
   documentation for chunked context (`enable_chunked_context`) and any
   disaggregated-serving guidance; record names, not numbers, unless the
   page states them.
3. Write `NvidiaTriton/spec_prefill.md` with the derivations, the overlap
   assumption and its additive alternative, and the M/D/1 step.
4. Write `tools/triton_prefill_tables.py` (the generator for the table
   above) and `app/prefill.py`; pin the table within 1 %.
5. Write the event simulation and check: mean TTFT within 10 % of the
   closed form at ρ ≤ 0.7; requests per GPU within 2 %.
6. Add `prefill` to the generate endpoint and a lab: "Chunk, whole or
   split", with the TPOT target as the question.

## Acceptance criteria

- `mode="none"` leaves every golden byte-identical.
- The table above reproduces from `prefill.py` within 1 %.
- The simulation agrees with the closed forms as stated.
- Property tests: chunked step time is non-decreasing in P and in C;
  split requests per GPU never exceed chunked at the same P (under the
  overlap model); TTFT whole ≤ TTFT chunked at C* for a lone request.
- Every estimate (μ, the overlap model, the 400 Gb/s link) is labelled.

## Effort estimate

XL, **Deep reasoning** (~400k to 700k tokens): the derivations must be
checked against a simulation, the free-budget fixed point and the queueing
step need care, and the twin's missing step-time module has to land first.

## Risks

- μ = 0.6 is a guess; the table moves with it, though the free-budget idea
  does not. The lab exposes μ.
- The overlap model (max of memory and compute) is optimistic; real kernels
  overlap partly. The spec states both bounds.
- Attention during decode is ignored in t_c (it is in t_m through the KV
  read), which is fair at these lengths and should be checked at 8k.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-first batch). The table is from a
  scratch script on the twin's README constants and the estimates named
  above.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
