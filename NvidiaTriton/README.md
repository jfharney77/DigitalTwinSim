# NvidiaTriton — dynamic-batching digital twin

A digital twin of **NVIDIA Dynamo-Triton**, the open-source inference server
NVIDIA called **Triton Inference Server** until March 2025. It loads trained
models from a model repository, serves them over HTTP/REST and gRPC, runs
them through backends (TensorRT, PyTorch, ONNX, OpenVINO, Python, RAPIDS FIL
and more) on GPUs or CPUs, and schedules the requests for each model. The
directory keeps the older name; the copy uses the current one and says what
it used to be. NVIDIA's documentation and GitHub repository still say Triton
Inference Server.

NVIDIA Dynamo is a different thing: a newer framework for serving large
language models across many nodes. NVIDIA's messaging on the relationship is
mixed (its FAQ calls Dynamo "the successor of Triton" and also answers "No"
to whether Dynamo replaces it). This twin is about the Triton mechanism.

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
- **Guided tour** (`/#tour`) — eight narrated beats; signature step
  `waits-to-ride-together`.

Deep links: `#phase=<name>`, `#step=N`, `#tour/<stepId>`.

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

## Where research changed the brief

- **The delay bounds the batcher's hold, not the wait.** The brief suggested
  "wait never exceeds the configured delay". Triton's `model_config.proto`
  defines the setting as "the maximum time, in microseconds, a request will
  be delayed in the scheduling queue to wait for additional requests for
  batching". Time spent waiting for a busy instance is separate and
  unbounded by default. `maxQueueDelayExceeded` therefore counts requests
  held past the delay *while the instance was free*, and the trace shows a
  6 ms queue wait under a 2 ms delay. That the definition excludes
  busy-instance time is this twin's reading; the documentation does not
  spell the case out.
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
  Triton Inference Server"; the rename dates to March 2025. Shipping status:
  generally available open-source software; release 2.74.0 (NGC container
  26.10) per the GitHub README when built.

## Sourced, illustrative, unpublished

**Sourced** (NVIDIA documentation, quoted or paraphrased): the definition of
dynamic batching; `max_batch_size`, `max_queue_delay_microseconds`,
`preferred_batch_size`, `preserve_ordering`, `priority_levels`,
`ModelQueuePolicy` and their defaults; a maximum-size batch is sent
immediately; on delay expiry the batch is sent as is; `instance_group` count
defaults to 1; the backend and feature lists; BSD 3-Clause; NVIDIA AI
Enterprise; the tutorial's Performance Analyzer figures (975 / 3,188 / 4,134
inferences a second and 34.0 / 10.6 / 8.2 ms p95 at concurrency 16; 956 /
998 / 1,446 at concurrency 2), which are NVIDIA's measurements of its own
example.

**Illustrative** (this twin's, labelled in the copy): the cost model of 2 ms
per execution plus 0.5 ms per request; the 2,000 µs delay; the arrival
sequence; every latency, throughput and GPU-time figure derived from them;
the model name in the configuration text.

**The twin's own reading**: the order of events at one instant (completions,
then arrivals, then the batcher's decision), which Triton does not publish;
that batcher delay and busy-instance wait are separate quantities; the
"batching off" lane as one request per execution (true when clients send
single items to a model with no `dynamic_batching` block); drawing two
configurations side by side, which a real server would not run together.

**Not published / not modelled**: the GPU used for NVIDIA's tutorial runs is
not named (the page mentions an A100 only in passing); frontend and network
time, multiple instances, sequence batching, priorities, preferred batch
sizes and ensembles are described in the catalog and left out of the
numbers.

## Sources

Opened and read (through a fetch tool that summarises pages, so quotations
were taken from its extracts):

- NVIDIA Developer — NVIDIA Dynamo-Triton product page
- Triton documentation — Batchers
- `model_config.proto` in `triton-inference-server/common` (raw file)
- Triton conceptual guide, part 2 — dynamic batching and concurrent execution
- GitHub — `triton-inference-server/server` README
- NVIDIA Developer Forums — NVIDIA Dynamo FAQ

Read second-hand (search-result summaries only): the NVIDIA developer blog
note dating the rename to March 18, 2025, and press coverage of the Dynamo
announcement at GTC 2025. No source failed to open.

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
