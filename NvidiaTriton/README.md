# NvidiaTriton — dynamic-batching digital twin

A digital twin of **NVIDIA Dynamo-Triton**, the open-source inference server
NVIDIA called **Triton Inference Server** until March 18, 2025. It loads trained
models from a model repository, serves them over HTTP/REST and gRPC, runs
them through backends (TensorRT, PyTorch, ONNX, OpenVINO, Python, RAPIDS FIL
and more) on GPUs or CPUs, and schedules the requests for each model. The
directory keeps the older name; the copy uses the current one and says what
it used to be. NVIDIA's documentation and GitHub repository still say Triton
Inference Server.

NVIDIA Dynamo is a different thing: a newer framework for serving large
language models across many nodes. NVIDIA's messaging on the relationship is
mixed: its FAQ calls Dynamo "the successor of Triton" and, in the same
answer, says "No" to whether Dynamo replaces it; the March 18, 2025 press
release says "the successor to NVIDIA Triton Inference Server"; the product
page says Dynamo "complements Dynamo-Triton". This twin is about the Triton
mechanism.

## The one idea

**Requests wait a little so they can ride together.** The dynamic batcher
combines separate requests for one model into one batch, and
`max_queue_delay_microseconds` lets it hold a request briefly so a larger
batch can form. One execution of a batch costs little more than one
execution of a single request, so the GPU does more per second; each request
pays a bounded wait.

The trace sends one fixed arrival sequence of 68 requests to one model
configured two ways on one GPU, and reads both ledgers at thirteen instants:

| Segment | Arrivals | Dynamic batching (max 8, delay 2 ms) | Batching off |
|---|---|---|---|
| Lone | 4 requests, 20 ms apart | 4.5 ms each, 4 executions | 2.5 ms each, 4 executions |
| Stream | 48 requests, one per ms | 13 executions, worst 7 ms, 923.1 req/s | 48 executions, worst 73 ms, 400.0 req/s |
| Burst | 16 at one instant | 2 executions, worst 12 ms | 16 executions, worst 40 ms |
| Whole sequence | 68 | 19 executions, 72 ms GPU time | 68 executions, 170 ms GPU time |

Hero counters, both of which exist to be 0 on every step:

- `requestsDropped`: arrived minus served, executing and queued, each counted
  separately from the per-request records.
- `maxQueueDelayExceeded`: requests the batcher held, with the instance free,
  for longer than the configured delay.

The costs are in the trace:

- **A lone request is slower batched**, by exactly the delay: 4.5 ms against
  2.5 ms, with no GPU time saved. The step where a lone request sits queued
  while the instance is idle is the unique longest stage.
- **The delay does not bound total queue time.** In the burst, eight requests
  wait 6 ms for a busy instance under a 2 ms delay. The batcher's own hold
  for them is 0.
- **Most of the gain is the batching, not the delay.** A third run with
  Triton's default delay of 0 is served as a comparison row: 20 executions
  and 74 ms of GPU time, lone requests at 2.5 ms, stream and burst identical.
  In this sequence the 2 ms delay buys one execution.

## Pages

- **Dynamic batching** (`/`) — the trace, with both ledgers side by side and
  the three-configuration comparison table.
- **Inside the server** (`/#anatomy`) — the request-path map, sources, specs.
- **Components & options** (`/#components`) — ten categories: platform and
  naming, protocols, model repository, schedulers, the queue delay, queue
  policy, instances, backends, measuring and tuning, deployment.
- **Use cases** (`/#usecases`) — NVIDIA's tutorial text-recognition example
  (sourced, NVIDIA's figures); a quiet internal service (representative); a
  busy endpoint with a latency budget (representative).
- **Delay frontier** (`/#frontier`): what the delay buys across load, a
  sweep of the same scheduler. See "What the delay buys" below.
- **Generate** (`/#generate`): in-flight batching for a model that writes
  tokens. See "A model that writes" below.
- **Guided tour** (`/#tour`) — nine narrated beats; signature step
  `waits-to-ride-together`.

Deep links: `#phase=<name>`, `#step=N`, `#tour/<stepId>`, `#scenario=queue-overflows` (and `#scenario=queue-overflows&phase=<name>`).

## Run

```
./NvidiaTriton/scripts/start_all.sh   # backend :8111, frontend :5284
./NvidiaTriton/scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

Vite proxies `/api` to `http://localhost:8111`. The trace endpoint is
`GET /api/batch`, returning `BatchResponse`: the trace, the `settings` it
runs, the dynamic run's `batches`, the three-row `comparison`, and the
`configText`.

## Key invariants (backend/tests/)

- Engine purity (AST-checked, `random` banned); the playback clock lives in
  `App.tsx`. Arrivals are fixed arithmetic and time is whole microseconds.
- Phase order `idle→load→lone→stream→backlog→burst→drain→done` never
  regresses.
- **The ledger closes on every step, in both configurations**: arrived =
  served + executing + queued, and `requestsDropped == 0`. The counter is
  shown able to count: the same scheduler with a queue limit of 4 rejects
  requests.
- **The batcher never holds a request past the delay**:
  `maxQueueDelayExceeded == 0` and `maxBatcherHoldUs <= 2000` on every step,
  with the bound reached by the lone requests. Measured against a stricter
  limit the same records do exceed it, and a run with delay 0 holds nothing.
- **Queue wait can exceed the delay; the hold cannot** (the burst: wait
  6,000 µs, hold 0).
- **Latency = queue wait + batch execution**, per request, no tolerance.
  Every request is in exactly one batch; one instance runs one batch at a
  time, first come first served; batch size never exceeds 8.
- **Every dispatch has a documented reason**: the batch is full, the oldest
  request's delay ran out, or the instance came free with the delay already
  spent.
- **The lone request is slower batched by exactly the delay**, and GPU time
  for the lone segment is equal in both copies.
- **Three requests inside one delay window share one execution** (holds
  2,000 / 1,000 / 0 µs; 3,500 µs against 7,500 µs).
- **The hold is the unique longest stage** (`cycleCost`): one request queued,
  nothing executing, the instance not lit.
- A lane is lit only when it has work or finished some since the last step;
  nothing arrives before the model is loaded.
- Geometry (`test_anatomy.py`): the request path reads strictly left to
  right; the batcher is the only thing between the queue and the instance;
  the baseline lane is the same queue and instance, same size and column,
  with nothing where the batcher would be; clients, frontend and GPU span
  both lanes; the model repository and metrics lie below the lanes.

## Inputs of different shapes

The trace's 68 requests are identical, the best case for batching. A panel
under the trace (`GET /api/shapes`, `backend/app/shapes.py`, tests in
`backend/tests/test_shapes.py`) runs the same arrivals with a variable-length
input. `run_schedule` takes an optional shape per request: a batch is the run
of equal-shape requests at the head of the queue, up to `max_batch_size`, a
queued request of another shape sends it at once, and nothing is reordered.
With `shapes=None` or one shape the schedule is the trace's, unchanged.

| Mix | Executions | GPU time | p99 latency |
|---|---|---|---|
| One shape (64 tokens) | 19 | 72 ms | 12 ms |
| 64 and 128 alternating | 68 | 170 ms | 72.5 ms |
| 32/64/96/128 at random (seed 7) | 56 | 146 ms | 54.5 ms |
| The same, padded to 128 (x1.68) | 14 | 85.1 ms | 17.4 ms |

- **Sourced:** the same-shape rule and `allow_ragged_batch` ([Triton's ragged
  batching page](https://github.com/triton-inference-server/server/blob/main/docs/user_guide/ragged_batching.md)
  and `model_config.proto`); that a mismatch sends the pending
  batch without waiting and that the batcher does not reorder
  (`GetDynamicBatch`); that the ONNX Runtime, TensorFlow, PyTorch and TensorRT
  backends take ragged inputs as concatenated 1-D tensors.
- **This twin's estimates:** the lengths and mixes; a per-request cost that
  does not depend on length when nothing is padded; padding cost as padded
  length over mean length sent, applied to the per-request part only. The
  padded row runs fewer, larger batches than one shape because the slower
  server leaves more requests queued.
- Bucketing into separate models and ragged batching are described, not
  simulated.

## Executions strip (DCI-281)

Under the map on the trace page, both configurations' GPU executions sit on
one clock: 19 with dynamic batching (72 ms of GPU time) against 68 with
batching off (170 ms). A block is as wide as its run and as tall as its
batch; the line above it is how long its oldest request waited, drawn
higher the longer the wait. Blocks after the cursor are hollow. A
filled block's outline says why the batch left. `frontend/src/executions.ts` lays
out whatever response is live, so the overflow scenario and lab runs draw
their own.

- `/api/batch` serves `singleBatches` beside `batches`; both come from the
  engine's one scheduler.
- Widths in a lane add to that lane's GPU busy time, and the batching-off
  wait peaks at 70.5 ms (execution 51).
- The run times are this twin's illustrative cost model (2 ms plus 0.5 ms a
  request), not a measurement. The reasons a batch leaves follow Triton's
  documented batcher settings.

## When it goes wrong: `queue-overflows`

`GET /api/batch?scenario=queue-overflows` (UI: `#scenario=queue-overflows`,
listed by `GET /api/scenarios`; an unknown id is a 404) serves a second pure
trace, `backend/app/overflow.py`, built with the engine's own scheduler. The
happy path is byte-identical, pinned by digest in `tests/test_scenarios.py`.

The model gets a queue policy, `max_queue_size: 16`, and a surge of 96
requests at 2,000 a second, above the 1,333.3 a second one instance serves at
a full batch of 8. Read at seven instants:

| | Dynamic batching | Batching off, same limit |
|---|---|---|
| Answered | 77 | 35 |
| Rejected (queue full) | 19 | 61 |
| Longest queue wait of an admitted request | 11.5 ms (bound 12 ms) | 39.5 ms |
| Held by the batcher past the delay | 0 | n/a |

- **What fails:** the server refuses work. `requestsDropped`, which exists to
  be 0 on the happy path, counts every rejection.
- **What still holds:** `arrived = served + executing + queued + rejected` on
  every step in both copies; rejections are counted two ways that must agree;
  a request is rejected only when the queue holds 16; no admitted request is
  held by the batcher past 2 ms; every admitted request is served.
- **Documented:** `ModelQueuePolicy.max_queue_size`, 0 meaning no maximum, and
  immediate rejection of a request that would exceed it
  (`model_config.proto`). **This twin's reading:** the limit of 16, the surge,
  every timing, the order of events at one instant, and putting the same
  limit on the copy with batching off. With Triton's default queue the same
  surge rejects nothing and the last request waits 26 ms.

The first hero counter also carries the unbatched count beside its own
(`counterfactualField: singleRequestsDropped`).

## Side by side: `#compare`

`GET /api/counterfactual` (`backend/app/counterfactual.py`) serves the same
map with the two lanes' roles swapped by `twinkit.compare.swap_roles`
(`ghost_kind="baseline"`, published as `ghostKind`). The `#compare` page draws
dynamic batching on the left and batching off on the right, each pane
lighting only its own lane from the one trace and the one cursor. It adds no
number.

## What the delay buys: `#frontier`

`GET /api/frontier` (`backend/app/frontier.py`, tests in
`backend/tests/test_frontier.py`) runs the engine's own `run_schedule`,
unchanged, over generated arrival lists and reduces each run to one point.
The trace is one fixed sequence and cannot show how the value of the delay
depends on load. The sweep can. Nothing in `engine.py` changed and both
traces keep their digests.

**What is computed.** For each request rate (300, 600, 900, 1,200 a second)
and each `max_queue_delay_microseconds` (0, 500, 1,000, 2,000, 4,000), one
run of 2,000 requests with `max_batch_size` 8 on one instance:

- `gpuUsPerRequest` = total GPU time / requests. With the twin's cost line
  this is exactly `500 + 2,000 / mean batch` microseconds, because total GPU
  time is `2,000 x executions + 500 x requests` (pinned per point).
- `p50Us`, `p99Us`: the latency at rank `floor(q x (n - 1))` of the sorted
  latencies, an observed value with no interpolation.
- `meanBatch` = requests / executions; `throughputPerS` = requests / (last
  completion - first arrival).
- **Warmup.** The first 50 requests are left out of the percentiles only,
  while the queue fills from empty. GPU time, executions and mean batch
  count every request, which is why `point` on the trace's fixed arrivals
  gives the trace's own 19 executions and 72 ms.

`recommend(points, rate, p99_target_ms)` returns the point with the least GPU
time per request whose p99 meets the target; ties go to the smaller delay;
`None` if no swept delay meets it. The response carries the same rule as a
lookup table (`picks`), and the page reads that table, so the rule is written
once. A test checks the table against `recommend` at every threshold.

Seed 7, Poisson arrivals (p99 in ms, GPU time in microseconds per request):

| Rate | Delay 0 | Delay 2,000 | Delay 4,000 |
|---|---|---|---|
| 300/s | 6.40, 2,080 | 6.91, 1,700 | 8.50, 1,388 |
| 600/s | 8.88, 1,504 | 8.86, 1,307 | 9.91, 1,073 |
| 900/s | 12.42, 1,083 | 12.54, 1,026 | 12.20, 909 |
| 1,200/s | 17.56, 820 | 17.55, 815 | 17.61, 795 |

At 600 a second a 4,000 microsecond delay spends 28.7% less GPU time per
request for 1.03 ms more p99. At 1,200 it saves 3.0%, because the queue is
already full when the instance comes free. Throughput is within 0.5% of the
offered rate at every delay: on one instance the delay does not buy
throughput.

**What it does not capture.**

- **One instance.** `run_schedule` serves one batch at a time. With several
  instances an idle one takes a batch at once and the picture changes, so
  `sweep` and `point` raise `ValueError` for any instance count but 1.
- **Poisson is a choice**, not a claim about real traffic. The response also
  carries a second arrival model, bursts of 16 at one instant (the trace's
  own burst) at the same mean rate. Under it every delay gives the same run,
  750 microseconds per request and 12 ms, because a burst fills two batches
  of 8 at once and the batcher never holds. The page offers both.
- **The cost line is illustrative.** `2,000 + 500 x batch` microseconds is
  this twin's stand-in, and every figure in the sweep inherits it. The page
  says so under the table.
- **One seed, one run per point.** A p99 from 1,950 latencies is noisy: at
  300 a second delay 1,000 has a lower p99 than delay 500 (6.40 against
  6.61 ms), and at 900 a second p99 is not monotone in the delay. GPU time
  per request is non-increasing in the delay at every rate, which is tested
  with a message naming the breaking point.
- No frontend or network time, no queue limit, no priorities, no preferred
  batch sizes.

**Randomness.** `frontier.py` is the only backend module that imports
`random`, and only as `random.Random(seed)`. Gaps are `-log(1 - u) / rate`
from `Random.random()`, the same arithmetic as `Random.expovariate`, summed
and rounded to whole microseconds. It is deliberately not held to
`assert_engine_is_pure`, which bans `random`; `test_frontier.py` instead
checks the syntax tree for the other banned imports and for any use of
`random` except a seeded `Random(...)`. `engine.py` is still checked with
`random` banned.

## A model that writes: `#generate` (DCI-119)

The trace's requests are each one execution. A language model answers one
token per execution, for as many executions as the reply is long.
`backend/app/generate.py` (pure; its only randomness is `random.Random(seed)`,
as in `frontier.py`) runs two schedulers over the same seeded requests, and
`GET /api/generate` serves every run in one answer for the `#generate` page.
`/api/batch` and its digests are unchanged.

- **Run to completion**, this twin's reading of TensorRT-LLM's
  `batching_strategy: V1` ("to disable in-flight batching, set to V1"; the
  page does not say how a V1 batch is formed or released): up to
  `triton_max_batch_size` requests run until the longest finishes.
- **`inflight_fused_batching`**: finished sequences leave and queued requests
  join after every decode step.
- Step time is memory-bound decode, `(W + κ·Σcontext) / BW`: 5.02 ms for 8
  sequences at mid-reply, 5.75 ms for 32.

Seeded results (4,000 requests saturated; 6,000 Poisson arrivals at a share of
run to completion's capacity; replies uniform on 16 to 512 tokens):

| B | Load | Strategy | Slots used | Tokens/s | Mean | p99 | Replies ≤ 64 tokens |
|---|---|---|---|---|---|---|---|
| 8 | saturated | run to completion | 57.8% | 944 | | | |
| 8 | saturated | in flight | 99.9% | 1,601 (1.70x) | | | |
| 32 | saturated | run to completion | 53.1% | 3,249 | | | |
| 32 | saturated | in flight | 99.1% | 5,641 (1.74x) | | | |
| 8 | 0.50 | run to completion | | | 2.27 s | 4.37 s | 1.17 s |
| 8 | 0.50 | in flight | | | 1.29 s | 2.48 s | 0.19 s |
| 8 | 0.85 | run to completion | | | 2.87 s | 5.85 s | 1.83 s |
| 8 | 0.85 | in flight | | | 1.31 s | 2.51 s | 0.20 s |
| 32 | 0.85 | run to completion | | | 2.70 s | 4.92 s | 1.52 s |
| 32 | 0.85 | in flight | | | 1.37 s | 2.64 s | 0.21 s |

The closed form for run to completion's slot use, E[L] / E[max of B], is
0.578 at 8 and 0.531 at 32; the simulation agrees within 2%. These are this
module's seeds, not the spec's script, which was not committed: the spec's
p99 of 6.44 s at B = 8 and 85% load is 5.85 s here, and the short reply waits
about nine times longer, not eight.

**The KV cache as the limit.** 32 slots in flight at 85% load with
`max_tokens_in_paged_kv_cache` = 16,384 (room for 16 requests at prompt plus
`max_tokens`). `guaranteed_no_evict` reserves each request's largest context,
peaks at 12,786 tokens, never pauses, and queues more: mean 1.57 s, p99
3.27 s. `max_utilization` admits on current context, fills the cache (peak
16,362), pauses 21 sequences that must rebuild 10,996 tokens of context, and
matches the unbounded run (1.37 s, 2.64 s), because a resume costs nothing
here. That flatters it.

**NVIDIA's:** the parameter names and what they mean (TensorRT-LLM backend
model configuration page), and the H100 SXM's 3.35 TB/s (H100 product page).
**Illustrative:** the 16 GB of weights (an 8B model at 16 bits), the KV shape
(2 × 32 layers × 8 KV heads × 128 × 2 bytes = 131,072 bytes a token, a
Llama-3-8B-like shape; the model card is gated and was not read), the
512-token prompt, the reply lengths, `max_tokens` = 512, the cache size and
the loads. **Not modelled in these runs:** prefill (the prompt's own pass),
which flatters in-flight batching's time to first token and makes a resume
free. The next section prices it.

Sources: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tensorrtllm_backend/docs/model_config.html
and https://www.nvidia.com/en-us/data-center/h100/ (both read 2026-12-10).
The tour gained a beat, `writes-without-waiting`, after the burst (nine in all).

## Prefill: whole, chunked or split (DCI-303)

The last section of `#generate`, served by `GET /api/prefill`
(`backend/app/prefill.py`). `GET /api/generate` is unchanged. Derivation,
tables and the differences from the catalog item: [`spec_prefill.md`](spec_prefill.md).

A decode step is memory-bound (5.58 ms to read the weights and 32 caches) and
its arithmetic is mostly idle; prefill is compute-bound. So a slice of a
prompt can ride along with each decode step for nothing.

- **512-token prompts cost nothing chunked.** 32 slots need 62 prompt tokens
  a step (`B P / R`); about 174 fit under the step's memory time.
- **From about 1,926 tokens the prompts set the step.** At 4,096 tokens one
  GPU doing both serves 8.0 requests a second at 15.1 ms between tokens.
- **Splitting buys the token gap, not throughput.** A split pool at 4,096
  tokens holds 10.1 ms and serves 5.0 requests a second a GPU, with 1.42
  prefill GPUs per decode GPU and 537 MB of cache to move per request. Split
  never beats chunked on requests per GPU under this model, at any length.
- **A whole prompt in one step** stalls every decoding user for 14.8 ms.
- **A `max_utilization` resume** is a prefill of the paused context: 14.2 ms
  each, 0.30 s over the 21 pauses of the tight-cache run.

The page's token-gap buttons apply the rule to each row: chunk if the chunked
step meets the target, split if only the decode step does.

**Checked three ways.** `tools/triton_prefill_tables.py` recomputes every row
in exact rationals with no code shared; a seeded event simulation in
`prefill.py` steps the servers (requests per GPU within 2%, mean time to
first token within 10% at loads up to 70%); and the catalog item's table is
pinned within 1%. Invariants in `backend/tests/test_prefill.py`: the chunked
step never falls as the prompt or the chunk grows; split requests per GPU
never exceed chunked; a lone request's first token is never later whole than
chunked at the need; every simulated request finishes.

**Sourced** (NVIDIA's H100 page, H100 SXM column, read 2026-12-19): 3.35 TB/s,
"BFLOAT16 Tensor Core * 1,979 teraFLOPS" with the footnote "* With sparsity",
NVLink 900 GB/s. TensorRT-LLM's backend configuration lists
`enable_chunked_context` (default false), and its documentation says chunks
are batched with decode tokens; NVIDIA Dynamo's README names disaggregated
prefill and decode. None of these pages gives a number this section uses
beyond the three above.

**Estimates, all of them:** the dense arithmetic rate (half the listed
with-sparsity figure; the page gives no dense one), the 60% of it a prefill
reaches (the limit moves from 979 to 3,234 tokens between 40% and 80%), 2 FLOP
a parameter a token, the model's shape, complete overlap of memory and
arithmetic (with none, the 512-token step is 8.13 ms), and the 400 Gb/s link.
**The lab and the utilisation control** (DCI-303, 2026-12-26): under the
tables, "Try it: chunk, whole or split" prices one configuration of your own
(mode, prompt length, decode slots, chunk, split pool, and the utilisation
estimate on a slider from 0.2 to 0.9) on the same roofline
(`POST /api/prefill/attempt`), and the graded lab "Chunk, whole or split"
asks for 4,096-token prompts with no token gap over 12 ms
(`GET /api/prefill/labs`, `POST /api/prefill/labs/{id}/grade`,
`GET /api/prefill/explain`; `backend/app/prefill_lab.py`). The
table's rule, split, holds at its 32 slots and passes at about 5 requests a
second per GPU (5.22 at best with the slots free); cutting the slots to 25 or
fewer passes at 8.01, because past the hidden limit a chunked GPU's rate is
`mu F / (2N R + P q)`, with no B in it. At `mu` = 0.4 the same cut breaks the
12 ms promise while the split pool's gap does not move, and it takes 16 slots
to keep it. The page states the rule's limit beside the table. The lab refuses a
`mu` above the twin's 0.6. **Not modelled:**
attention's arithmetic during decode, cache reuse, KV block sizes, and
anything a real scheduler or NVIDIA Dynamo's planner does.

Sources: https://www.nvidia.com/en-us/data-center/h100/,
https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tensorrtllm_backend/docs/model_config.html,
https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/legacy/advanced/gpt-attention.md,
https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/features/long-sequence.md
and https://raw.githubusercontent.com/ai-dynamo/dynamo/main/README.md (all read 2026-12-19).

## Where research changed the brief

- **The delay bounds the batcher's hold, not the wait.** The brief suggested
  "wait never exceeds the configured delay". Triton's `model_config.proto`
  defines the setting as "the maximum time, in microseconds, a request will
  be delayed in the scheduling queue to wait for additional requests for
  batching". Time spent waiting for a busy instance is separate and
  unbounded by default. `maxQueueDelayExceeded` therefore counts requests
  held past the delay *while the instance was free*, and the trace shows a
  6 ms queue wait under a 2 ms delay. The documentation does not spell
  the case out. The scheduler's source does (`dynamic_batch_scheduler.cc`
  in `triton-inference-server/core`, read 2026-11-27): the batcher thread
  waits for an instance slot before it forms a batch, and compares the
  delay with the time since the oldest queued request was enqueued. So time
  spent waiting for a busy instance counts against the delay and is not
  limited by it, and a request that has already waited that long leaves as
  soon as the instance is free. The engine's rule (`now - oldest arrival >=
  delay`, evaluated only when the instance is free) is the same one.
- **The default delay is 0.** By default the dynamic batcher does not hold
  requests at all and batches only what queued while the instance was busy.
  NVIDIA's recommended process is to measure that default first and try a
  non-zero delay afterwards. The twin runs the default as a third
  configuration and reports that it captures nearly all of the gain here.
- **The ledger has a third term.** The brief's identity was arrived = served
  + queued. A request on the GPU is neither, so the identity is arrived =
  served + executing + queued (+ dropped).
- **Nothing is dropped because of a default, not a guarantee.** Triton's
  default queue policy has no size limit and no timeout. With a
  `ModelQueuePolicy` set, requests can be rejected; the catalog says so and
  a test exercises it.
- **Name.** The product page says "NVIDIA Dynamo-Triton, formerly NVIDIA
  Triton Inference Server". The date is from an editor's note on NVIDIA's
  older Triton developer-blog posts: "As of March 18, 2025, NVIDIA Triton
  Inference Server is now part of the NVIDIA Dynamo Platform and has been
  renamed to NVIDIA Dynamo Triton, accordingly." Shipping status: generally
  available open-source software. The twin was built against release 2.74.0
  (NGC container 26.10, published November 2, 2026); the current release on
  November 27, 2026 is 2.75.0 (container 26.11, published November 17,
  2026), and the copy now says so. No batcher setting or default the twin
  uses differs on `main`.

## Sourced, illustrative, unpublished

**Sourced** (NVIDIA documentation, quoted or paraphrased): the definition of
dynamic batching; `max_batch_size`, `max_queue_delay_microseconds`,
`preferred_batch_size`, `preserve_ordering`, `priority_levels`,
`ModelQueuePolicy` and their defaults; a maximum-size batch is sent
immediately; on delay expiry the batch is sent as is; `instance_group` count
defaults to 1; the backend and feature lists; BSD 3-Clause; NVIDIA AI
Enterprise; the tutorial's Performance Analyzer figures (975 / 3,188 / 4,134
inferences a second and 34.0 / 10.6 / 8.2 ms client p95 at Performance
Analyzer concurrency 16; 956 / 998 / 1,446 at concurrency 2), which are
NVIDIA's measurements of its own example. Each request in those runs carried
two items (`-b 2`) and the batched runs used an empty `dynamic_batching { }`
block, so the delay was the default 0. That the delay is measured from the
oldest request's enqueue time and a batch is formed only when an instance
slot is available is sourced from the scheduler's code.

**Illustrative** (this twin's, labelled in the copy): the cost model of 2 ms
per execution plus 0.5 ms per request; the 2,000 µs delay; the arrival
sequence; every latency, throughput and GPU-time figure derived from them;
the model name in the configuration text; the whole of the delay frontier
(rates, delays, arrival models, seed, and every figure it reports).

**The twin's own reading**: the order of events at one instant (completions,
then arrivals, then the batcher's decision); Triton's scheduler is
multi-threaded and defines none. Reporting the batcher's hold (time queued
with the instance free) as a quantity separate from queue wait is the twin's
bookkeeping; Triton's metrics report one queue time. The real scheduler
stages a batch as a payload that can still grow until an instance picks it
up; the twin decides once, when the instance is free. The
"batching off" lane as one request per execution (true when clients send
single items to a model with no `dynamic_batching` block); drawing two
configurations side by side, which a real server would not run together.

**Not published / not modelled**: NVIDIA's tutorial does not describe its
hardware beyond "(A100 in this case)" in a sentence about GPU utilization;
frontend and network
time, multiple instances, sequence batching, priorities, preferred batch
sizes and ensembles are described in the catalog and left out of the
numbers.

## Sources

All read directly on 2026-11-27 (raw files and page HTML, no summarising
tool); `VERIFICATION.md` has one row per source with the URL and what it
settled, and `sources.json` carries the same per source.

- NVIDIA Developer — NVIDIA Dynamo-Triton product page (page HTML)
- Triton documentation — Batchers (docs page HTML and the raw Markdown in
  `triton-inference-server/server`)
- `model_config.proto` in `triton-inference-server/common` (raw file)
- Triton conceptual guide, part 2 (docs page HTML and the raw Markdown in
  `triton-inference-server/tutorials`)
- GitHub — `triton-inference-server/server` README, releases API,
  `model_configuration.md`, `metrics.md` (raw)
- `dynamic_batch_scheduler.cc` in `triton-inference-server/core` (raw)
- NVIDIA Developer Forums — NVIDIA Dynamo FAQ (raw post text; opened March
  18, 2025, last edited April 15, 2025)
- NVIDIA Developer blog — the editor's note dating the rename (page HTML)
- NVIDIA press release, March 18, 2025 — NVIDIA Dynamo (page HTML)

Nothing is second-hand any more and no source failed to open. The Internet
Archive has no capture of the FAQ before its April 15, 2025 edit, so the
March wording of that post was not seen.

## Cross-references

- `GPU/` — why a batch is cheaper: its roofline shows a larger matmul doing
  more arithmetic per byte moved.
- `PhysicsStorage/` — the queueing knee the unbatched lane runs into when
  arrivals exceed its 400-per-second ceiling.
- `DellDesksideAgenticAI/` — another twin where the queue is the price.
- `DellDataLakehouse/` — the template: a request through a software pipeline
  with a computed ledger.
- `NvidiaNIM/` — NVIDIA's packaged model containers, a separate product
  built in parallel with this twin; named, not depended on.

## Photos

Each photograph is a local file under `frontend/public/photos/`, fetched from
Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's
[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest
is [`images.json`](images.json), the record of source, licence, author and
hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected
in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before
the file was added. A photograph shows on the tour beat named (behind the
"Show the photo" button) and on the anatomy page for the region named.

| Image | Tour beat | Region | What it actually shows | Credit |
|---|---|---|---|---|
| `hgx-b200-board` | `waits-to-ride-together` | `gpu` | An NVIDIA HGX B200 baseboard on show at COMPUTEX 2024: eight data-centre GPUs under tall heatsinks. An example of the GPU hardware an inference server's model instance runs on; the twin names no GPU model. (Commons file "AI助手能帮我超频？COMPUTEX NV展区体验 (极客湾Geekerwan) 05.png") | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia HGX", "GPU server Nvidia", "Supermicro GPU server", "Nvidia Tesla T4". Triton is software; the photograph is an example of GPU hardware an instance runs on, and is captioned as that.

Looked at and declined (also under `declined` in `images.json`):

- "AI助手能帮我超频？COMPUTEX NV展区体验 (极客湾Geekerwan) 02.png": Another frame of the same HGX boards from the same video, but this file is still in Commons' 'License review needed' category. The frame used instead (05) has a completed licence review.
