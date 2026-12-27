# NvidiaNIM — NIM container-startup digital twin

A digital twin of **NVIDIA NIM** inference microservices, as documented for
NIM for LLMs and VLMs 2.1.6 (the current release on 2026-11-25; first written
against 2.0.13, see `VERIFICATION.md`): one container image per model, an
OpenAI-compatible API on port 8000, and a startup sequence that adapts the
container to the GPUs it is given.

The subject is software, so the anatomy is an architecture map and the trace
is the life of **one image on two hosts**: `docker run`, the proxy, GPU
detection, profile selection, the download into a cache, the backend load,
ready, a first request, a restart from the cache, the same image on different
GPUs, and the same request again.

## The one idea

**The container decides what to run after it sees the GPU.** The image holds a
manifest of profiles and no weights. At every start it detects its GPUs,
estimates each profile's memory need, and selects one that fits; that choice
decides which files are downloaded and how the backend is launched. The
application is never told.

Two counters exist to be zero on every step:

- `applicationCodeChanges` — a field-by-field diff of the request sent to host
  A and the request sent to host B (six fields), while the two hosts run two
  different profiles.
- `bytesDownloadedOnRestart` — the selected profile's files minus what the
  cache volume already holds, for any start that is not the first on its host.

Neither zero is a constant. `engine.run(first, second, persistent_cache,
expose_profile)` takes the hosts and two switches, and the tests run the trace
three more ways: with the cache inside the container's own filesystem (the
restart fetches 30,000,000,000 bytes), with a served model name that carries
the profile, as a hand-built engine file name does (the request diff is one
field), and with the same host twice (one profile, trivially zero).

The honest cost is the **first download**: 240 of the first start's 279
seconds, the unique longest stage. Choosing the profile at start time means
the weights cannot be in the image. A new host pays again (60 GB on host B),
and the trace reports that as a first-start download, not as a restart.

The idea is carried three ways: the two counters, the geometry (below), and
the signature tour step `profile-chosen-at-startup`, whose `trace_cursor` is
the `select` step.

## Layout and commands

```
NvidiaNIM/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaNIM/frontend/  src/{api,types,level}.ts, App.tsx, components/{StackView,AnatomyPage,CatalogPage,UseCasePage,StartupControls,StartupCounters,LevelControl}.tsx, smoke.json
NvidiaNIM/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8110 background, frontend :5283
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8110` (override with `API_TARGET`).
- Trace endpoint: `GET /api/startup` → `StartupResponse` (trace + ledger +
  leveled intro). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`,
  `/api/tour`, `/api/levels`, `/api/health`. Every prose endpoint takes
  `?level=1..5`.
- Pages: `/` (one container start), `#anatomy`, `#components`, `#usecases`,
  `#tour` and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the
  playback at that step.
- No schematic and no logo ships; the one photograph in
  `frontend/public/photos/` is listed under Photos.

Phase order: `stopped → proxy → detect → select → download → load → ready →
request → restart → rehost → unchanged` (11 phases, 11 steps).

## Invariants (backend/tests)

`test_engine.py` (shared `assert_trace_invariants` with a full `TraceProfile`,
`assert_deterministic`, `assert_engine_is_pure`, then):

- Nothing is selected before the GPUs are detected.
- The same image selects a different profile on different GPUs
  (`vllm-fp8-tp1-pp1` on 1 × 80 GB, `vllm-bf16-tp2-pp1` on 2 × 48 GB), and the
  same profile on the same host every time.
- The memory estimate has NVIDIA's four terms (weights, KV cache, activations,
  overhead): 84, 86, 54, 56 GB.
- All three fit classes (compatible, low memory, incompatible) occur on each
  host; a fitting profile is preferred to a low-memory one. On a host where no
  estimate fits, the preferred selection is empty and `fallback_profile`
  returns a profile the parallelism constraint allows (NVIDIA 2.1.6: a warned
  fallback, not a refusal); `run` does not model a start on it and raises.
- The image tag is 2.1.6, the release the documentation was read at.
- The selected profile decides what is downloaded (30 GB, then 60 GB), and
  only that profile's files reach a cache.
- `applicationCodeChanges` is 0 on every step, is a diff of two real requests
  to two different profiles, and becomes 1 when the served name carries the
  profile. The request contains nothing about the profile.
- `bytesDownloadedOnRestart` is 0 on every step; the restart demonstrably
  restarted (second container start, 30 GB from cache); without the mounted
  volume it is 30 GB; a new host is a first start, not a restart.
- Byte ledger, exact: `downloaded + from cache == profile files` on every step
  from the download on; `cacheGb == downloadedTotalGb` on every step; weights
  never enter GPU memory before they are in the cache.
- NVIDIA's startup order: proxy before backend before ready; live follows the
  proxy; no request is served before ready.
- The registry and the network edge are lit exactly on steps that download
  bytes; the application is lit only when it sends a request.
- The first download is the unique longest stage and more than half the first
  start; seconds to ready are 279, 39 and 534; the clock is the sum of what
  happened.
- The prose quotes the numbers the engine computes, labels the twin's own
  reading, states the documented half of the ordering beside it, and dates
  the "excluded" wording to 2.0.13.

`test_anatomy.py`:

- The proxy strip stands between the application and everything that varies
  with hardware, full height, and nothing else is between them.
- The selector sits between the manifest (above) and the GPUs (below), in the
  GPUs' column.
- The cache is in the host zone, below everything in the container zone.
- The downloader is directly above the cache; the backend spans the GPUs and
  the cache.
- The network edge is a narrow full-height strip and the registry is the only
  region beyond it.
- One region per kind; what is unpublished or illustrative is stated.

`test_tour.py`: shared `assert_tour_invariants`; the signature id is
`profile-chosen-at-startup` and pins the `select` step by label; the registry
is lit on exactly one beat; the longest stage and both hero counters each get
a beat at the step that proves them; scripts at levels 1/3/5.

`test_catalog.py`: ids resolve; 10 categories, 3 use cases, each marked
Representative; the $4,500 figure is always attributed to NVIDIA's FAQ;
TensorRT-LLM is always dated to 1.x; "excluded" is always dated to 2.0.13;
both licensing statements are reported and attributed; the documented
fallback is stated and marked not modelled; every map region is reachable
from a category; the sibling twins are named.

`test_leveling.py`: the shared file, with this twin's response model.

## When it goes wrong: `no-profile-fits`

`GET /api/startup?scenario=no-profile-fits` (UI: `#scenario=no-profile-fits`,
listed by `GET /api/scenarios`; an unknown id is a 404) serves a second pure
trace, `backend/app/nofit.py`, built from the engine's own profile
arithmetic. The happy path is byte-identical, pinned by digest in
`tests/test_scenarios.py`.

The image is started on host C, one 40 GB GPU. No profile's estimate fits:
two need two GPUs, bf16 on one GPU has 60 GB of weights, and fp8 on one GPU
is low memory (30 GB of weights fit, the 54 GB estimate does not).

- **What fails:** NIM 2.1.6 warns, takes the fp8 fallback, downloads its
  30 GB and tries to start it at the full context length. The backend stops
  14 GB short. `/v1/health/ready` never returns 200 and 0 requests are served.
  A restart repeats the failure.
- **What still holds:** the byte ledger closes on every step (30 = 30
  downloaded + 0 from cache, then 30 = 0 + 30 on the restart);
  `bytesDownloadedOnRestart` is 0 and is computed (30 GB with the cache
  inside the container); `/v1/health/live` answers throughout.
- **Deviation from the plan.** `future_enhancements/51` expected "nothing is
  downloaded". That is the 2.0.13 behaviour ("excluded from selection"). The
  2.1.6 pages say a predicted shortfall produces "warnings, not startup
  rejections" and that NIM "attempts to download and start the selected
  profile", so the trace downloads the fallback and counts it.
- **This twin's reading:** which fallback is tried, that the backend fails
  after the weights are in (how the open-source vLLM engine behaves when its
  KV cache cannot hold the configured context), that the proxy stays up, the
  restart, and every gigabyte and second.

## When it goes wrong: `probe-too-short`

`GET /api/startup?scenario=probe-too-short` (UI: `#scenario=probe-too-short`)
serves `backend/app/probe.py`, a pure trace on host B built from the engine's
own timings. A startup probe of 30 failures at 10 s gives 300 s; host A's cold
start is 279 s and host B's is 534 s. `POST /api/probe`
(`failureThreshold` 1 to 120, `cache`, `level`) serves the same trace at other
settings, which is what the slider and the cache picker use.

- **This is an operator's override, not a NIM default.** The NIM Operator's
  default is a 30 s delay and 120 failures at 10 s; the Helm page gives 120 at
  30 s. Both pass.
- **Cache inside the container:** every attempt fetches 37 GB from zero and
  nothing is ever ready.
- **Cache on a volume, download resumes (assumption):** ready on attempt 2,
  238 s, after 23 GB more.
- **Cache on a volume, download starts over (assumption):** never ready at
  300 s. A download that finished before the kill is kept.
- **Minimum failureThreshold** at 10 s periods: 28 for host A, 54 for host B.
  A warm start needs 4 and 6.
- Whether an interrupted NIM download resumes is not published. The link, file
  sizes and load rate are illustrative, so the thresholds are too. Restart
  back-off and `initialDelaySeconds` are not counted.

`tests/test_probe.py` runs all 120 budgets against all three caches. The
default trace and `no-profile-fits` are unchanged.

## Many hosts at once (DCI-264)

`backend/app/fleet.py`, served by `GET /api/fleet?hosts=&hostLinkGbps=&uplinkGbps=&cacheGbps=`
and shown beside host A's download step. Every host starts together with an
empty cache, and the time is for the last one to become ready.

```
direct        = P / min(link, uplink / N)
shared cache  = P / min(uplink, cache) + P / min(link, cache / N)
ready         = 4 s (proxy, detect, select) + download + 35 s (load)
```

| Hosts | 1 Gb/s, direct | 1 Gb/s, cache | 25 Gb/s, direct | 25 Gb/s, cache | Registry sends, direct |
|---|---|---|---|---|---|
| 1 | 279 s | 303 s | 63 s | 73 s | 30 GB |
| 4 | 279 s | 303 s | 135 s | 87 s | 120 GB |
| 8 | 279 s | 303 s | 231 s | 111 s | 240 GB |
| 16 | 423 s | 303 s | 423 s | 159 s | 480 GB |
| 32 | 807 s | 303 s | 807 s | 255 s | 960 GB |
| 64 | 1,575 s | 447 s | 1,575 s | 447 s | 1,920 GB |

The cache is faster from 12 hosts on 1 Gb/s links (11 is a tie) and from 2 on
25 Gb/s links. With it the registry sends 30 GB whatever the fleet.

**Invariants** (`tests/test_fleet.py`): one direct host is the trace's own
279 s first start; the profile size and the fixed and load seconds come from
the engine; registry traffic is N profiles direct and one with the cache; more
hosts never finish sooner; a cache no faster than the uplink never wins.

**Sourced:** that model files can be fetched before the service starts (the
NIM Operator's NIMCache, and `download-to-cache` on the air-gap page, both
already cited here). **Illustrative:** every rate, the even shares, and that
hosts wait for the cache's copy to be complete. No per-client registry limit
was found on the pages read. `FleetInputs.registry_client_gbps` holds one if
it is ever published; it slows the cache's own pull too, so a cap moves the
crossover later (31 hosts at 0.5 Gb/s), not earlier.

## How long a context fits (DCI-039)

NVIDIA's "low memory" class means a profile fits "only with a shorter context
length". The twin now says how much shorter. This is the twin's arithmetic,
not a NIM feature: NVIDIA's pages say NIM does not reduce the context length
by itself, and document `NIM_MAX_MODEL_LEN` as the override an operator sets.

**Derivation.** A decoder's KV cache stores, for every token of every
sequence, one key vector and one value vector per layer and per key-value
head, each `head_dim` elements wide:

```
kv_bytes_per_token = 2 x layers x kv_heads x head_dim x bytes_per_element
kv_bytes(S, n)     = kv_bytes_per_token x S x n        S tokens, n sequences
kv_free            = gpu_memory x tp - weights - activations - overhead x tp   (never below 0)
max_context        = floor(kv_free / (kv_bytes_per_token x 16)) x 16
concurrent(S)      = floor(kv_free / kv_bytes(ceil(S / 16) x 16, 1))
```

The shape is **illustrative, not a named NIM**: 48 layers, 8 KV heads
(grouped-query attention), head dimension 128, bf16 elements. One token then
costs 2 x 48 x 8 x 128 x 2 = 196,608 bytes. The twin's full context is set to
102,400 tokens, where the cache is 20,132,659,200 bytes, so the "20 GB" the
estimate always used is now `round(kv_bytes(102_400) / 1e9)` and still 20.
Gigabytes are 10^9 bytes, as everywhere in the engine. Memory is summed over
a profile's `tp` GPUs because the cache shards with the model, the same even
split the estimate already assumed.

| Host, profile | Class | KV free | Longest context | At 102,400 tokens | At 8,192 tokens |
|---|---|---|---|---|---|
| A (1 x 80 GB), bf16 tp1 | low memory | 16 GB | 81,376 (79 %) | 0 | 9 |
| A, fp8 tp1 (selected) | compatible | 46 GB | 233,968 | 2 | 28 |
| B (2 x 48 GB), bf16 tp2 (selected) | compatible | 30 GB | 152,576 | 1 | 18 |
| B, fp8 tp1 | low memory | 14 GB | 71,200 | 0 | 8 |
| B, fp8 tp2 | compatible | 60 GB | 305,168 | 2 | 37 |
| C (1 x 40 GB), fp8 tp1 (the failure scenario's fallback) | low memory | 6 GB | 30,512 | 0 | 3 |

`tests/test_context.py` pins every row from hand calculations and checks the
limits: no memory, no GPUs, weights that do not fit and a profile that wants
more GPUs than exist all give 0 and never a negative number; the result is
always a whole number of blocks, never more than fits, and one more block
never fits; it grows by exactly 16 tokens per extra 3,145,728 bytes;
`concurrent(S) x S x kv_bytes_per_token <= kv_free`.

**The block size.** 16 tokens is `CacheConfig.DEFAULT_BLOCK_SIZE` in vLLM
0.32.0, read in the source on 2026-12-05:
https://raw.githubusercontent.com/vllm-project/vllm/v0.32.0/vllm/config/cache.py
0.32.0 is the vLLM version the NIM 2.1.6 release notes name. It is not the
default of every vLLM release: 0.34.0 sets it to 64
(https://raw.githubusercontent.com/vllm-project/vllm/v0.34.0/vllm/config/cache.py).
Whether a NIM image overrides the block size is not documented on the pages
read.

**What changed on the wire, and what did not.** `ProfileVerdict` gains
`maxContextTokens` and `concurrentAtFullContext`; `StartSummary` gains
`concurrentAt8k`; each step gains `contextNote`, which is empty except on the
ready step; the response gains `contextFit` (the Explain entry: formula,
numbers, worked rows, sources). The ready step's sentence lives in
`contextNote` so that no existing `description` changed. Every class, every
selection, every estimate and every existing field is the same:
`tests/test_scenarios.py` strips the added keys and gets the digests taken
before this work, for the happy path and for `no-profile-fits`.

**What the model does not capture.**

- Real backends reserve memory differently. vLLM gives the executor a
  fraction of GPU memory (`gpu_memory_utilization`), holds memory for CUDA
  graphs, and shares blocks between sequences with prefix caching. None of
  that is modelled, and the 2 GB of activations and 2 GB of overhead per GPU
  are illustrative.
- The classes still compare whole gigabytes with the cache rounded to 20,
  while the context arithmetic uses the exact 20.13 GB. They disagree in two
  narrow bands, neither holding a host the twin plays, and a test states
  both: a GPU of exactly 54 GB is "compatible" for fp8 tp1 and is 688 tokens
  short of the full context; a GPU of 31 to 34 GB is "low memory" for fp8
  tp1 (the weights fit) with no room left for any context.
- `max_context` is not capped at the model's trained maximum. A figure above
  102,400 means the full context fits with room over.
- A KV cache kept in fp8 would halve the bytes per token and lift host A's
  bf16 profile to 162,752 tokens. That is an engine argument (`kv_dtype`)
  with tests and no control in the UI: no profile in the manifest uses it
  and no verdict depends on it.
- Concurrency is memory only. It says nothing about throughput or latency.

## Where research changed the brief

- **No pre-built engine per GPU model in the current line.** The brief
  described a profile as "a pre-built optimised engine for that GPU and count,
  or a generic fallback". That is NIM for LLMs **1.x**, which shipped
  TensorRT-LLM engines tagged for particular GPUs and preferred
  `tensorrt_llm > vllm > sglang`. NVIDIA's 2.0 documentation calls vLLM the
  sole inference backend ("one container, one backend"), lists the 1.x
  backend-priority and tag selectors as removed, and has archived the 1.x
  docs. In 2.x a profile is backend, precision, tensor parallelism, pipeline
  parallelism and LoRA, and selection is memory-aware. The twin follows 2.x:
  what varies between the two hosts is precision and GPU count, not an engine
  build. The one idea survives unchanged. (Verification added: 2.x still has
  *optimized* profiles, listed per GPU model with a tuning objective in the
  support matrix and ranked ahead of generic ones in 2.1.6. They are
  configurations run by the image's one engine, not separate engines. The
  twin's manifest has none.)
- **The proxy comes up first.** NVIDIA's documented sequence is proxy, select
  profile, download, launch backend, report ready, so the trace has a `proxy`
  phase before `detect` and the liveness probe answers before anything is
  chosen.
- **No API key in the basic command.** The quickstart (2.0.13 and 2.1.6) says
  an NGC API key is needed only for Production Branch models or releases
  before 2.0.10. The 2.1.6 quickstart's example command still shows the
  `-e NGC_API_KEY` line and says it can be omitted.
- **Licensing is not simply "NVIDIA AI Enterprise".** Two NVIDIA pages, both
  read on 2026-11-25, quoted exactly:
  - NIM Offerings (2.1.6): "NIM is available at no charge under the
    applicable license terms." "NIM Certified Feature Branch is available at
    no charge under the applicable license terms." "NIM Certified Production
    Branch requires an active NVIDIA AI Enterprise subscription." Its table
    gives Feature Branch as best for "Production deployments that prioritize
    newer capabilities and can adopt frequent software updates". This page is
    about the three container offerings: what each costs to obtain and who
    supports it.
  - NIM General FAQ (docs.api.nvidia.com, updated 2026-08-06): "Using NIM in
    production requires an NVIDIA AI Enterprise license." "To use NIM In
    production, your organization must have an NVIDIA AI Enterprise license.
    These licenses start at $4500 per GPU per year or ~ $1 per GPU per hour in
    the cloud." Developer Program access is "for prototyping, research,
    development and testing purposes only". This page is about Developer
    Program access to build.nvidia.com endpoints and downloadable NIMs, and
    what use the licence permits.
  - Not settled. "No charge" and "requires a licence for production" are
    compatible for base NIM if the applicable licence terms restrict
    production use, but the offerings page calls the no-charge Feature Branch
    a production offering, which the FAQ's sentence contradicts on its face.
    The 2.1.6 legal page names the governing document as the "NVIDIA AI
    Product Agreement", which was not opened. The catalog reports both pages
    and does not reconcile them.
- **Moving hosts costs a download.** The brief's `bytesDownloadedOnRestart`
  holds, but a second host has its own empty cache and a different profile
  means different files. The trace shows the 60 GB and does not count it as a
  restart.
- **The API is constant; the output is not.** fp8 and bf16 can produce
  different tokens. The final step says so.

- **The memory estimate became advisory (found in verification).** The
  2.0.13 and 2.1.4 pages say "Profiles that do not fit in available GPU
  memory are excluded from selection." The 2.1.6 page says the selector
  "Prefers profiles estimated to fit available GPU memory, with a compatible
  fallback when none fit or estimates are unavailable", that "predicted memory
  shortfalls and unavailable or stale estimates produce warnings, not startup
  rejections", and that NIM starts the profile "without automatically
  reducing context length". The class definitions moved with it: low memory
  was "Model weights fit, but full context length exceeds available memory"
  and is now "The estimated allocation fits only with a shorter context
  length". The trace's two selections are the same under either wording,
  because a fitting profile exists on both hosts.

Shipping status: shipping. 2.1.6 is the current release (the docs' version
selector lists 2.1.6, 2.1.5, 2.1.4, 2.0.13 … 2.0.8, 2.0.4-pb6); the quickstart
image tag is `:2.1.6`. No release dates are printed on the pages read. No
name moved.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA's NIM for LLMs and VLMs 2.1.6 documentation unless
noted):** the five-stage startup sequence; proxy on port 8000 and backend on
loopback 8001; the endpoints and health probes; profile definition and the
64-character ID; precisions bf16, fp8, mxfp4, nvfp4; the selection chain and
the three fit classes; the four terms of the memory estimate ("model
weights, KV cache, activations, and overhead", read on the 2.0.13 and 2.1.6
pages); fitting profiles preferred, optimized ahead of generic, non-LoRA
first; the warned fallback when no estimate fits; what the support matrix
lists per model; `list-model-profiles`, `download-to-cache`,
`create-model-store`; the cache path and the quickstart mount; download
sources and checksum verification; the air-gap procedure and "do not set
NGC_API_KEY or HF_TOKEN"; model-specific and model-free NIMs; one engine per image,
vLLM or SGLang; supervision of the two processes; the 1.x selection order (archived
1.15.0 page); the offerings; $4,500 per GPU per year and the 16-GPU Developer
Program limit (NVIDIA's NIM FAQ); vLLM 0.32.0 and SGLang 0.5.22 in 2.1.6.

**Illustrative (the twin's, labelled in the copy):** the model
(30 billion parameters, `example/model-30b-instruct`), its four-profile
manifest, 60 GB / 30 GB of weights (arithmetic on bytes per parameter), the
model shape behind the KV cache (48 layers, 8 KV heads, head dimension 128),
the 102,400-token full context and the 20 GB cache derived from them, the
8,192-token reference conversation, activations 2 GB, overhead 2 GB per GPU, both hosts (1 × 80 GB,
2 × 48 GB, no GPU model named), 1 Gb/s download, 2 GB/s load, every second on
the clock.

**The twin's own reading:** between generic profiles that both fit, the first
in manifest order wins, with the manifest ordered highest precision first;
"fits with a shorter context" is modelled as the weights alone fitting (the
2.0.13 definition); the memory estimate is split evenly across
tensor-parallel GPUs; when nothing fits, the fallback tried is a low-memory
profile before one whose weights do not fit, then manifest order; profile
files equal the weights; the application's request has six fields.

**Unpublished or not found:** a rule between two generic profiles that both
fit (NVIDIA documents the preferences above and no precision order); which
fallback profile is attempted when none fit; what happens when no profile
passes the hardware and parallelism constraints at all; any startup or
download timing; release dates.

## Sources

All reads are through a page-summarising fetch that returns short exact
quotes, not whole pages verbatim. `VERIFICATION.md` has the per-source table.

Opened and read on 2026-11-25 (verification pass), 2.1.6 unless noted:
Architecture; Model Profiles and Selection (2.1.6, 2.1.4 and 2.0.13);
Quickstart; Get Started index; Model Download; Air-Gap Deployment; Overview;
NIM Offerings; Support Matrix (first 100,000 of about 172,000 characters);
Environment Variables; API Reference; Troubleshooting GPU memory errors;
Release Notes (first 100,000 of about 168,000 characters); Legal; the
`latest/` URLs `profiles.html`, `getting-started.html`, `deploy-air-gap.html`
and `index.html`, which now serve the 2.1.6 pages; the 2.0.13 Architecture
page; NVIDIA's NIM General FAQ (docs.api.nvidia.com/nim/docs/product).

Opened on 2026-12-05 for the context arithmetic: vLLM's
`vllm/config/cache.py` at tags v0.32.0 and v0.34.0, downloaded whole from
raw.githubusercontent.com and read as source; and the 2.1.6 Environment
Variables page again (through the summarising fetch) for `NIM_MAX_MODEL_LEN`.

Opened at build time and not re-read: the 2.0.13 1.x Migration Guide,
Model-Free NIM, Model Signature Verification and Release Notes pages; the
archived 1.15.0 Model Profiles page. Claims resting on these (PEFT-format
LoRA adapters, the removed nvext object, OpenSSF model signing, the 1.x
selection order) keep their build-time sourcing.

Second-hand (search summaries only): the vision-language and
visual-generative NIM air-gap pages, and third-party pricing articles (not
used for any figure). The 2.0.0 Model Profiles page is no longer relied on.

Not opened: the NVIDIA AI Product Agreement (the licence text itself); the
tails of the support matrix and release notes; the 2.1.5 pages; the NGC
catalog's container tag listings; the 3.0.0 Model Profiles URL a search
returned at build time (404 then, not retried).

## Related twins

- `DellPowerEdgeXE9712/` — its software catalog names NIM; multi-node is where
  a rack-scale system meets this container.
- `DellPrivateCloud/` — the same argument one layer down: the hypervisor as a
  swappable layer, here the GPU.
- `DellProMaxPlus/` — the opposite binding time: a model compiled ahead of
  time for one fixed card, then loaded once.
- `DellDesksideAgenticAI/` — an agent's inference route points at a local
  endpoint of this shape.
- `NvidiaTriton/` — NVIDIA's general-purpose inference server, a sibling built
  in the same round (named, not depended on).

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
| `h100-card-side` | `profile-chosen-at-startup` | `gpu` | An NVIDIA H100 PCIe card, a data-centre GPU with 80 GB of memory. An example of what a NIM container finds when it inspects its host at startup; the twin itself names no GPU model. (Commons file "NVIDIA H100 (极客湾Geekerwan) 010.png") | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia H100", "Nvidia L40S", "Nvidia L4 GPU", "GPU server Nvidia". NIM is software; the photograph is an example of a GPU a container finds, and is captioned as that.
