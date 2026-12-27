# DCI-119 In-flight batching in NvidiaTriton: for a model that generates tokens, a batch held until its longest reply wastes 43 % of its slots, and a short answer waits eight times longer

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

NvidiaTriton's twin teaches the dynamic batcher: separate requests wait a
little so they can ride together, and one execution of a batch costs
little more than one request. That is right for a model that answers in one
execution. A language model does not: it answers one token per execution,
for as many executions as the reply is long, and replies differ in length
by a factor of thirty. If a batch is formed once and held until its
longest reply finishes, short replies leave their slots empty and new
requests queue behind the longest one. Triton's TensorRT-LLM backend
offers the alternative as a model setting, `batching_strategy`:
`inflight_fused_batching` lets requests join and leave the batch at every
decode step, and `V1` disables it.

Worked out below with an illustrative 8B-class model on an H100-class GPU,
both at a fixed batch of 8 or 32 slots:

- **Throughput:** run-to-completion batching uses 57 % (B = 8) and 52 %
  (B = 32) of its slot-steps; in-flight batching keeps every slot full under
  load and serves 1.72 x and 1.76 x the tokens per second.
- **Latency:** at 85 % of the run-to-completion server's capacity, a reply
  of 64 tokens or fewer takes 1.70 s on average end to end (most of it
  queueing behind other batches' longest replies) against 0.22 s in
  flight, and the p99 over all requests falls from 6.44 s to 2.51 s
  (B = 8).

## Motivation

- The twin's lesson stops exactly where the most common Triton deployment
  today starts. A reader who learns "wait a little so requests ride
  together" will apply it to a chat model and get the slow, wasteful
  behaviour above.
- The fix is one parameter in Triton's own documentation, so the twin can
  show it as configuration, not as a new product.
- It connects two catalog items already built: DCI-034 (the batch delay's
  frontier) and DCI-039 (the KV cache that bounds how many sequences fit).
  The KV cache is what in-flight batching spends, and the
  `batch_scheduler_policy` choice (`guaranteed_no_evict` against
  `max_utilization`) is what happens when it runs out.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaTriton/backend/app/engine.py` and `presets.py`: one arrival
  sequence of 68 requests to one model under dynamic batching (max 8,
  2 ms delay) and with batching off; every request is one execution
  (2.5 ms alone, little more batched). No request has a length in tokens.
- `NvidiaTriton/backend/app/frontier.py`: DCI-034's delay frontier, GPU
  time per request against p99, for single-execution requests.
- `NvidiaTriton/frontend/src/components/PipelineView.tsx`, `FrontierChart.tsx`,
  `BatchCounters.tsx`.
- `NvidiaNIM/` models container startup and profile selection (DCI-039
  added the KV cache context fit). `GPU/backend/app/llm.py` models one
  decode step's memory traffic. Neither schedules many sequences.
- "continuous batching" and "in-flight" appear nowhere in either twin.

## Source

NVIDIA's TensorRT-LLM backend model configuration page (Triton user guide,
read 2026-12-08): `batching_strategy` set to `inflight_fused_batching`
"when enabling in-flight batching support", or to `V1` to disable it;
`triton_max_batch_size` is "the maximum batch size that the Triton model
instance will run with", and the TRT-LLM scheduler may run a larger
runtime batch; `kv_cache_free_gpu_mem_fraction` (default 0.9) and
`max_tokens_in_paged_kv_cache` bound the KV cache; `batch_scheduler_policy`
is `guaranteed_no_evict` (default: "a started request is never paused") or
`max_utilization` ("greedily pack as many requests as possible", with
pause and resume when the cache runs out).

## The model

### Step time

Decode is memory-bound at these batch sizes, so one step reads the weights
once and each live sequence's KV cache once:

```
t_step(S) = (W + κ · Σ_{s ∈ S} ctx_s) / BW
```

- `W` = 16 GB (an 8B-parameter model at 16-bit; illustrative).
- `κ` = 131,072 bytes per token of context: 2 (K and V) × 32 layers × 8 KV
  heads × 128 × 2 bytes, the shape of a Llama-3-8B-class model
  (illustrative, to cite in implementation).
- `BW` = 3.35 TB/s, the HBM bandwidth NVIDIA gives for H100 SXM (to re-cite
  from NVIDIA's datasheet in implementation).
- `ctx_s` = prompt (512 tokens, illustrative) + tokens generated so far.

A step with 8 sequences at mid-reply takes 5.02 ms; with 32, 5.74 ms. The
weights dominate, which is why batching pays: 32 sequences cost 14 % more
time than 8 and produce four times the tokens.

### Two schedulers

- **Run to completion (V1-like):** take up to B requests from the queue,
  run steps until every one has finished, then take the next B. A finished
  sequence's slot stays empty.
- **In flight:** after every step, finished sequences leave and queued
  requests take their slots immediately.

### Slot occupancy, closed form

For reply lengths L uniform on [a, b] and batch B, run to completion uses a
fraction `E[L] / E[max of B]` of its slot-steps. With the continuous
approximation `E[max] = a + (b − a) · B / (B + 1)`: for a = 16, b = 512 this
gives 0.578 at B = 8 and 0.531 at B = 32. The seeded simulation (4,000
requests, integer lengths) gives 0.570 and 0.524. In flight, occupancy is 1
whenever the queue is not empty.

### Results (computed, seeded)

Saturated (queue never empty), tokens per second:

| B | Run to completion | In flight | Ratio |
|---|---|---|---|
| 8 | 932 | 1,601 | 1.72 |
| 32 | 3,209 | 5,646 | 1.76 |

Open loop, Poisson arrivals at a fraction of the run-to-completion
capacity (in requests per second, capacity ÷ 264 mean tokens), 6,000
requests, end-to-end times including queueing:

| B | Load | Scheduler | Mean | p99 | Mean, replies ≤ 64 tokens |
|---|---|---|---|---|---|
| 8 | 0.50 | run to completion | 2.24 s | 4.41 s | 1.14 s |
| 8 | 0.50 | in flight | 1.27 s | 2.47 s | 0.20 s |
| 8 | 0.85 | run to completion | 2.82 s | 6.44 s | 1.70 s |
| 8 | 0.85 | in flight | 1.30 s | 2.51 s | 0.22 s |
| 32 | 0.85 | run to completion | 2.72 s | 4.99 s | 1.61 s |
| 32 | 0.85 | in flight | 1.35 s | 2.64 s | 0.21 s |

What is not modelled here and must be stated: prefill (the prompt's own
pass, compute-bound, which in-flight batching must interleave with decode
steps and which raises the decode steps' time when it does), and the KV
cache limit (the table assumes B sequences always fit).

### The KV cache, and the second policy

DCI-039 computes how many tokens of KV cache fit beside the weights. With
`max_tokens_in_paged_kv_cache` = T, in-flight batching can hold sequences
whose total context is at most T. `guaranteed_no_evict` admits a request
only if its maximum context (prompt + maximum reply) fits alongside the
started ones' maxima; `max_utilization` admits on current context and pauses
a sequence when the cache fills. The twin should show both on one arrival
sequence with a tight T: the first leaves cache unused and queues more, the
second fills the cache and pays pause and resume. The size of that trade is
for the implementation to compute; this spec does not claim a number.

## Proposed design

- `NvidiaTriton/backend/app/generate.py` (pure): the step-time model, the
  two schedulers, and the KV admission rules, on a seeded arrival sequence
  of requests with prompt and reply lengths.
- A second trace kind in the twin, `workload = "generate"`, with
  `batching_strategy` in {`V1`, `inflight_fused_batching`},
  `triton_max_batch_size`, `max_tokens_in_paged_kv_cache` and
  `batch_scheduler_policy`, named as Triton names them. The existing
  single-execution trace stays the default and its digest is unchanged.
- Counters: slot occupancy, tokens per second, time to first token and
  end-to-end time for short and long replies, KV cache use, paused
  sequences. The twin's hero counter `requestsDropped` carries over.
- `PipelineView` gets a slot strip for the generate workload: B rows,
  one column per decode step, each cell coloured by the request in that
  slot, so run to completion shows its staircase of empty cells and in
  flight shows a full strip.

## Implementation steps

1. Re-read the TensorRT-LLM backend's model configuration and the
   TensorRT-LLM batching pages for anything about how V1 batches are
   formed, and cite a model card for the 8B-class shape.
2. Write `generate.py` with tests: occupancy against the closed form within
   2 % at B = 8 and 32; the saturated ratio between 1.6 and 1.9; the
   in-flight scheduler never leaves a slot empty while the queue is
   non-empty; tokens conserved (served = sum of reply lengths).
3. Pin the open-loop table above from a committed seeded script.
4. Add the KV admission rules and a tight-cache preset; pin its results.
5. Wire the second trace kind and the slot strip; leave the default trace
   and digest unchanged.
6. A tour beat after the delay frontier: "for a model that writes, the
   batch should not wait for its longest reply".

## Acceptance criteria

- The existing NvidiaTriton tests and golden digest pass unchanged.
- The generate workload reproduces the saturated and open-loop tables from
  the seeded script.
- The slot strip shows the empty cells of run-to-completion batching and
  none in flight under load.
- The README says which figures are NVIDIA's (parameter names and
  meanings, H100 bandwidth) and which are illustrative (model size, KV
  shape, prompt and reply lengths), and that prefill is not modelled.

## Effort estimate with reasoning

L, about 1.5 days. The scheduler and step model are small; the work is the
KV admission policies, a second trace kind beside an existing one without
disturbing its digest, the slot strip, and pinning seeded tables.

## Risks

- "V1" in Triton's documentation means in-flight batching disabled; exactly
  how a V1 batch is formed and released is not stated on the page read, so
  the twin must call its baseline "run to completion" and say it is the
  twin's reading of V1.
- Leaving prefill out flatters in-flight batching's time to first token;
  the README must say so, or the implementation adds a prefill cost.
- Overlap with NvidiaNIM, which runs TensorRT-LLM inside its containers:
  the scheduling lesson belongs here, where batching is the subject, and
  NIM can link to it.

## Status history

- 2026-12-08: Proposed. NvidiaTriton's README and backend file list read
  on `8a5be8a`; NVIDIA's TensorRT-LLM backend model configuration page read
  the same day. Both tables from a short seeded script (4,000 requests for
  the saturated run, 6,000 Poisson arrivals for the open loop, reply
  lengths uniform on 16 to 512 tokens, 512-token prompts); occupancy
  checked against the closed form.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing generate.py and GeneratePage.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
