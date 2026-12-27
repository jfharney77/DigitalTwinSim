# NvidiaTriton — source verification, 2026-11-27

Every source was fetched directly with `curl` and read as raw text (raw
GitHub files, Discourse raw post, or page HTML with the tags stripped). No
summarising fetch tool was used in this pass.

## Sources

| Source | Outcome | URL actually read | How read | What it settled or changed |
|---|---|---|---|---|
| `model_config.proto` (triton-inference-server/common, `main`) | confirmed | https://raw.githubusercontent.com/triton-inference-server/common/main/protobuf/model_config.proto | raw text | `max_queue_delay_microseconds` comment is verbatim as quoted, "Default is 0". `preferred_batch_size` "will be executed immediately". `preserve_ordering` default false. `default_queue_policy` falls back to default field values. `ModelQueuePolicy`: `timeout_action` default REJECT, DELAY defers; `default_timeout_microseconds` 0 = no timeout; `max_queue_size` 0 = no maximum, full queue rejects immediately. `max_batch_size` comment as quoted. Nothing changed. |
| Batchers documentation | confirmed | https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html and https://raw.githubusercontent.com/triton-inference-server/server/main/docs/user_guide/batcher.md | page HTML and raw Markdown (they agree) | Definition of dynamic batching, default "will not delay when forming batches", the delayed-batching rule ("as long as no request is delayed longer than the configured max_queue_delay_microseconds value", maximum-size batch "sent immediately", on expiry "sends the batch as is"), the recommended process, preferred sizes "should not be used for most models", priority levels, queue policy. Nothing changed. |
| Conceptual guide, part 2 | corrected | https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tutorials/Conceptual_Guide/Part_2-improving_resource_utilization/README.html and https://raw.githubusercontent.com/triton-inference-server/tutorials/main/Conceptual_Guide/Part_2-improving_resource_utilization/README.md | page HTML and raw Markdown (they agree) | All nine figures confirmed: concurrency 16 → 975.048 / 3187.76 / 4134.09 infer/sec, client p95 34035 / 10567 / 8244 usec; concurrency 2 → 955.708 / 998.141 / 1446.26. Corrected: the twin said "16 concurrent clients"; the tool's term is request concurrency, and every request carried two items (`perf_analyzer ... -b 2`). Added that the batched runs used `dynamic_batching { }` (delay 0). Corrected "does not name the GPU": the page says "(A100 in this case)" in passing. "Linear perf scaling will not be achieved in this case" and "not all elements of execution can be perfectly parallelized…" are verbatim. |
| `triton-inference-server/server` README, releases, `model_configuration.md`, `metrics.md` | corrected | https://raw.githubusercontent.com/triton-inference-server/server/main/README.md, https://api.github.com/repos/triton-inference-server/server/releases, and the two docs files under `main/docs/user_guide/` | raw text / JSON | Current release is **2.75.0, container 26.11**, published 2026-11-17 (2.74.0 / 26.10 was published 2026-11-02). Copy updated. BSD 3-Clause, AI Enterprise, backend list, KServe-based protocols, C and Java APIs, sequence batching and implicit state confirmed. "By default, a single execution instance of the model is created for each GPU available in the system." Metric names for request, inference and execution counts and cumulative queue and compute time confirmed. |
| `dynamic_batch_scheduler.cc` (triton-inference-server/core, `main`) — new source | confirmed, and replaces a reading | https://raw.githubusercontent.com/triton-inference-server/core/main/src/dynamic_batch_scheduler.cc | raw text | `BatcherThread` calls `WaitForPayloadSlotAvailable` before `GetDynamicBatch`; `GetDynamicBatch` computes `delay_ns = now_ns - queue_.OldestEnqueueTime()` and sends when `delay_ns >= pending_batch_delay_ns_`, when the batch reaches the maximum size, or when the delay is 0. So the delay runs from enqueue, busy-instance wait counts against it and is not limited by it. This matches the engine's rule and its three dispatch reasons. The copy that called this "the twin's reading" now cites the source. Event order at one instant is not defined by the source (separate threads) and stays the twin's reading. |
| NVIDIA Dynamo-Triton product page | corrected | https://developer.nvidia.com/dynamo-triton | page HTML | "NVIDIA Dynamo-Triton, formerly NVIDIA Triton Inference Server, …" verbatim; backends, non-NVIDIA accelerators, Kubernetes, Prometheus, AI Enterprise wording, 90-day evaluation confirmed. Corrected: the page says Dynamo is "designed for LLM inference and multi-mode deployment", not "multi-node"; the catalog now attributes "multi-node" to the FAQ. The page gives no rename date. |
| NVIDIA Dynamo FAQ (developer forums) | confirmed | https://forums.developer.nvidia.com/raw/327484 and `…/327484.json` | raw post text and topic JSON | Verbatim: "No, NVIDIA remains committed to supporting the Triton Inference Server under the NVIDIA Dynamo Platform brand. Moving forward Triton Inference Server will be referred to as NVIDIA Dynamo-Triton. Dynamo is the successor of Triton, building upon its success…". Thread created 2025-03-18; first post last edited 2025-04-15 (revision 6). The source label now carries both dates. |
| NVIDIA Developer blog, editor's note — new source (was a search summary) | confirmed | https://developer.nvidia.com/blog/fast-and-scalable-ai-model-deployment-with-nvidia-triton-inference-server/ | page HTML | Verbatim: "As of March 18, 2025, NVIDIA Triton Inference Server is now part of the NVIDIA Dynamo Platform and has been renamed to NVIDIA Dynamo Triton, accordingly." Settles the March 18, 2025 date; copy changed from "March 2025" to the day. |
| NVIDIA press release on Dynamo — new source (was "press coverage", second-hand) | confirmed | https://nvidianews.nvidia.com/news/nvidia-dynamo-open-source-library-accelerates-and-scales-ai-reasoning-models | page HTML | Dated March 18, 2025: "NVIDIA Dynamo, the successor to NVIDIA Triton Inference Server™, is new AI inference-serving software…". Does not mention the Dynamo-Triton name. |
| NVIDIA Developer blog, "Introducing NVIDIA Dynamo" | read, not cited | https://developer.nvidia.com/blog/introducing-nvidia-dynamo-a-low-latency-distributed-inference-framework-for-scaling-reasoning-ai-models/ | page HTML | Dated Mar 18, 2025. Says Dynamo "builds on the successes of Triton"; says nothing about a rename. Not the source of the rename date. |
| Internet Archive | still unavailable (for one question) | CDX queries for both pages | JSON | Earliest capture of the FAQ is 2025-05-27 and of the product page 2025-11-07, so the FAQ's wording before its April 15, 2025 edit could not be read. |

## What changed

No trace number, phase, cycle cost, tour step id or test changed.

| Where | Old | New |
|---|---|---|
| anatomy generation / stats / technical overview, catalog limits and NGC option, source label | release 2.74.0 (container 26.10) | release 2.75.0 (container 26.11), published November 17, 2026; built against 2.74.0 |
| anatomy generation and stat, catalog limits | renamed March 2025 | renamed March 18, 2025 |
| catalog `dynamo-triton` | "an NVIDIA developer blog dates the rename to March 18, 2025" (from a search summary) | the editor's note, described as such, with its unhyphenated spelling noted |
| catalog `dynamo` | product page "designed for LLM inference and multi-node deployment" | FAQ: multi-node distributed environments; product page: "multi-mode deployment", "complements Dynamo-Triton"; press release also says successor |
| use case 1, catalog `perf-analyzer`, anatomy stat, outcome labels | "16 concurrent clients", "2 concurrent clients", "2 to 16 clients" | Performance Analyzer concurrency 16 / 2, two items per request, default (0) delay |
| use case 1, catalog `perf-analyzer`, README | the guide "does not name the GPU" | it mentions an A100 in passing and does not otherwise describe the hardware |
| anatomy `clients` | client libraries for Python, C++ and Java | Python and C++ client libraries, with Java examples (the server README's wording) |
| anatomy `instance` | tutorial "warns that the gain is not linear" | tutorial says of its own example that linear scaling will not be achieved |
| engine step text (burst wait), tour `delay-bounds-the-hold`, engine docstring, README | busy-instance wait being outside the delay is "this twin's reading" | sourced from `dynamic_batch_scheduler.cc`; one sentence added to the batcher region and the non-zero-delay option |

## Sentences no source supports

No fabricated quotation was found. These were wrong or misattributed and are
corrected above:

- "NVIDIA's product page describes it as designed for LLM inference and
  multi-node deployment" — the page's words are "multi-mode deployment".
- "throughput at 16 concurrent clients" / "while 2 to 16 clients send
  requests at once" — the tutorial reports Performance Analyzer request
  concurrency, with two items per request; it never says clients.
- "the guide does not name the GPU used for the runs" — it says "(A100 in
  this case)".
- "NVIDIA's tutorial warns that the gain is not linear" — the tutorial makes
  that statement about its own run only.

## Still the twin's own, and labelled

- The order of events at one instant.
- Reporting batcher hold separately from queue wait (Triton's metrics give
  one queue time).
- One decision point when the instance is free; the real scheduler stages a
  payload that can grow until an instance picks it up.
- Every timing, the cost model, and the arrival sequence.

## Not verified

- The FAQ's wording between March 18 and April 15, 2025.
- NVIDIA's tutorial figures themselves: they are NVIDIA's measurements, on
  an unspecified Triton version and (apparently) an A100.
- Nothing was compiled or run against a real Triton server.

## Inputs of different shapes (added 2026-12-12, TI-076)

Fetched with `curl` and read as raw text.

| Source | Outcome | URL actually read | What it settled |
|---|---|---|---|
| `dynamic_batch_scheduler.cc` (core, `main`) | confirmed | https://raw.githubusercontent.com/triton-inference-server/core/main/src/dynamic_batch_scheduler.cc | The head-of-queue rule, below. |
| `scheduler_utils.cc` (core, `main`) | confirmed | https://raw.githubusercontent.com/triton-inference-server/core/main/src/scheduler_utils.cc | `RequiredEqualInputs::HasEqualInputs` compares the dims of each input that must be equal. |
| Ragged batching | confirmed | https://raw.githubusercontent.com/triton-inference-server/server/main/docs/user_guide/ragged_batching.md | "By default, the requests can be dynamically batched only if each input has the same shape across the requests"; otherwise the client pads. `allow_ragged_batch` per input. ONNX Runtime, TensorFlow, PyTorch and TensorRT backends require ragged inputs as 1-dimensional tensors and concatenate them; batch inputs carry the offsets. |
| `model_config.proto` | confirmed | https://raw.githubusercontent.com/triton-inference-server/common/main/protobuf/model_config.proto | `allow_ragged_batch`: default false, "two requests will only be batched if this tensor has the same shape in both requests". |

**The head-of-queue rule.** `GetDynamicBatch` walks the queue with a cursor
from its head. The first request of a new batch sets the required shapes. At
the first request whose shapes differ it marks the payload saturated, sets
`send_now` and stops, so the pending batch is sent without waiting for
`max_queue_delay_microseconds`. The cursor does not skip past the mismatch, so
nothing is reordered (one priority level). The enqueue path also wakes the
batcher on every request when any input shape must be enforced. The twin's
model matches this and needed no adjustment.

Not verified: which custom or newer backends accept ragged input beyond the
four the page names; no real server was run. The input lengths, the cost model
and the padding factor are the twin's estimates.

## Failure scenario `queue-overflows` (added 2026-12-04)

No source was fetched for this pass. The scenario rests on what the
2026-11-27 pass already read in `model_config.proto`: `ModelQueuePolicy`,
`max_queue_size` 0 meaning no maximum, and a full queue rejecting immediately.
The error a rejected client receives was not read and is not quoted. The
limit of 16, the surge, the timings, the order of events at one instant and
the same limit on the unbatched copy are the twin's own and are labelled so
in the scenario's copy.

## Prefill: whole, chunked or split (added 2026-12-19, DCI-303)

Fetched with `curl` and read as raw text or as page HTML with the tags
stripped.

| Source | Outcome | URL actually read | What it settled |
|---|---|---|---|
| NVIDIA H100 product page | confirmed, and one input relabelled | https://www.nvidia.com/en-us/data-center/h100/ | H100 SXM column: "GPU Memory Bandwidth 3.35TB/s", "BFLOAT16 Tensor Core * 1,979 teraFLOPS", "TF32 Tensor Core * 989 teraFLOPS", "NVIDIA NVLink™: 900GB/s"; footnote "* With sparsity". The page gives no dense BFLOAT16 figure, so the 989.5 teraFLOPS this section uses (half) is an estimate, not NVIDIA's. |
| TensorRT-LLM backend model configuration | confirmed | https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tensorrtllm_backend/docs/model_config.html | `enable_chunked_context`: "Set to true to enable context chunking. (default= false )". No chunk size or timing. |
| TensorRT-LLM `gpt-attention.md` (legacy docs, `main`) | confirmed | https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/legacy/advanced/gpt-attention.md | "This feature splits the context into several chunks. In this way, the context chunks can be batched with more tokens during the generation phase, which is expected to increase the total throughput." Needs the paged KV cache; chunk sizes are multiples of the cache block. |
| TensorRT-LLM `long-sequence.md` (`main`) | confirmed | https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/features/long-sequence.md | "Chunked context allows TensorRT LLM to divide the input tokens into smaller chunks and batch those chunks with the decode requests"; `enable_chunked_prefill` in the `LLM` API; `tokens_per_block` defaults to 32. |
| NVIDIA Dynamo README (`main`) | confirmed | https://raw.githubusercontent.com/ai-dynamo/dynamo/main/README.md | "Disaggregated Prefill/Decode: Separates prefill and decode into independently scalable GPU pools". No ratio or timing. |

No trace number, phase, tour step id or existing served answer changed;
`GET /api/generate` is byte-identical. The section is a roofline model: the
step formula, the 60% utilisation, the model's shape, the overlap assumption
and the 400 Gb/s link are the twin's own and are labelled estimates in the
code, the route's prose at every reading level and the page.

Not verified: how TensorRT-LLM sizes or schedules context chunks; any
measured prefill or decode rate on an H100; Dynamo's disaggregated-serving
design page (two guessed raw paths returned 404 and the documentation site
was not opened); whether a prefill worker's first token is returned before
the cache moves (the twin counts the first token after the trip).
