# DellProMaxGB10 — two boxes on one cable

Same architecture as the other twins in this repo, applied to the **Dell Pro
Max with GB10** (model FCM1253), Dell's build of NVIDIA DGX Spark: a
150 × 150 × 51 mm desktop box on the NVIDIA GB10 system-on-chip — a 20-core Arm
CPU (10 Cortex-X925 + 10 Cortex-A725) and a Blackwell GPU sharing 128 GB of
LPDDR5X at about 273 GB/s — with one M.2 NVMe drive, a ConnectX-7 adapter with
two 200 Gb/s QSFP ports, NVIDIA DGX OS 7 and a 280 W USB-C adapter. On sale
since October 2025. Dell's US store page now titles the same model "Dell Pro
Precision with GB10"; the directory keeps the launch name.

The one idea: **two boxes on one cable become one node.** A single unit has one
128 GB pool shared by its CPU and GPU. When a model does not fit, a second unit
is cabled port to port, ConnectX-7 to ConnectX-7, and the model is split across
both, with no switch on the path. Hero counters: `switchesBetweenUnits` exists
to be 0, and `memoryPoolGb` goes 128 then 256 exactly when the link comes up.

The honest cost, and the deliberate contrast with `DellProMaxGB300/` (two
memories, one coherent address space): here the two pools stay **two address
spaces** (`addressSpaces` goes 1 → 2 and never back). Software splits the model
by layer, each token runs through one box, crosses the cable, runs through the
other and comes back, and the boxes take turns. The pair runs a model one box
refuses, slower per token than a model that fits in one box.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PairView,AnatomyPage,
           CatalogPage,UseCasePage,PairControls,PairCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8068 background, frontend :5241
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8068`. Trace endpoint is
  `GET /api/pair` returning `PairResponse`. Pages: `/` (trace), `#anatomy`,
  `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` /
  `#step=N` deep links.

Phases: `off → power → boot → fits → single → refused → cable → linktrain →
split → prefill → decode → steady`.

## Where research changed the brief

The brief suggested computing the per-token cost from the bytes crossing the
cable and the link rate. Doing that arithmetic shows the cable is **not** the
bottleneck: a layer split sends one row of activations per crossing (tens of
kilobytes per token), which is about 0.002% of a 200 Gb/s port. The pair is
slower per token for three other reasons, and the twin says so:

1. the model that needs two boxes is bigger, so each token reads more memory
   (memory bandwidth, 273 GB/s, sets the pace);
2. the two halves run in turn, so a second box adds capacity and no speed for a
   single stream;
3. each token pays two crossings, a small fixed cost (about 1 ms of 74).

One community runbook measured the same shape on real hardware (a 120B-class
model a few percent slower on two units than on one; a 142 GB model that runs
out of memory on one unit and runs at about 13.7 tokens/s on two).

## Split by tensor or by layer (DCI-145, `GET /api/split`)

The trace splits by layer. `backend/app/split.py` adds the other choice with
the same constants, opt-in beside the trace (which is unchanged), and the
trace page draws it in a "Split by tensor or by layer" panel:

| Way to run the 141 GB model | Crossings per token | Tokens/s |
|---|---|---|
| Layer split, one stream (the trace) | 2 | 13.5 |
| Tensor split, 500 µs a crossing | 188 | 7.6 |
| Tensor split, 10 µs a crossing (estimate) | 188 | 25.8 |
| Layer split, two streams | 2 | 26.9 in total, 13.5 each |

A tensor split reads both halves at once (6 GB at 163.8 GB/s, 36.6 ms) but
ends every layer with two all-reduces across the cable. The break-even is
about **199 µs per crossing**: below it the tensor split is faster for one
stream, above it the layer split is. The answer turns on the cable's latency,
not its bandwidth. Two streams through the layer split keep both units busy
and reach the tensor split's best aggregate with two loose crossings a token.

- **Estimates:** `LAYERS = 94` is the layer count in the published config of
  Qwen3-235B-A22B, one 235-billion-parameter mixture-of-experts, used as a
  stand-in for the twin's illustrative model; the 10 µs tensor-split crossing
  is an RDMA-class guess (the chart sweeps 5 to 500 µs). **No Dell or NVIDIA
  source gives a tensor-split rate for this pair.** The community measurement
  below stays the anchor for the layer split.
- **Bounds and simplifications:** no overlap of communication with compute
  (real runtimes overlap, which moves the break-even up); even 6 + 6 GB reads
  per unit (mixture-of-experts routing makes a tensor split's reads uneven);
  each stream in the two-stream case reads its own experts. A tensor-split
  crossing moves its 16 kB at the community-measured 14 GB/s per port.

## The boxes take turns (DCI-266)

`token_segments()` in `backend/app/engine.py` lists one token's time in order,
and `seconds_per_token()` is its sum, so the strip and the rate counter cannot
disagree. `GET /api/pair` carries both cases as `tokenSegments`, beside the
trace; no step changed. Under the map, `TurnStrip` draws them to one scale on
`single`, `decode` and `steady`:

| Segment | Time |
|---|---|
| Unit 1 reads its 6 GB | 36.63 ms |
| Cable, out | 0.50 ms |
| Unit 2 reads its 6 GB | 36.63 ms |
| Cable, back | 0.50 ms |
| One token | 74.26 ms, 13.5 tokens/s |

Each unit is idle 50.7% of every token and the cable takes 1.3%. The one-box
model's token is 18.32 ms (54.6 tokens/s): the pair's is four times that
because it reads four times the bytes (12 GB against 3), in turn.

`MemoryBars` draws each powered unit's 128 GB on `fits`, `refused`, `cable` and
`split`: 71 GB of weights and 49 free on unit 1, 70 and 50 on unit 2, with the
8 GB reserve hatched. On `refused` the 141 GB model runs 21 GB past the 120 one
unit can give.

**Sourced:** 128 GB, 273 GB/s and the 200 Gb/s port. **Estimates:** the GB read
per token, the 60% achieved bandwidth, the 0.5 ms crossing and the 8 GB reserve.
Invariants are in `backend/tests/test_turns.py` (segment times, strip rate equal
to the counter, a changed constant moving both) and `frontend/test/` (`npm test`:
segments tile the row, idle and cable shares, common scale).

## The second unit is lost (TI-012, `#scenario=peer-lost`)

Two boxes make one node and also one failure domain. `GET /api/pair?scenario=peer-lost`
(listed by `GET /api/scenarios`; any other id is a 404) starts from the trace's
steady state: the second unit drops, the request fails, the unit boots, the
link retrains, both halves are loaded again, and the pair is steady. A last
step loses the unit again for good and serves the 60 GB model on the survivor.
The default trace and its wire format are unchanged; the extra fields
(`outageSeconds`, `tokensLost`, `unitsAbleToServe`, `partialModelGb`) are only
on the scenario's steps.

| Quantity | Value | From |
|---|---|---|
| Outage | 95 s | boot 38 + link 10 + split load 47, read off the trace's clock |
| Tokens not produced | 1,282 | 95 s at 13.5 tokens/s |
| Cable pulled only, no reboot | 57 s | link + load (stated in prose, not traced) |
| Fallback | 20 s read, then 54.6 tokens/s | a different, smaller model |

A switch would not help: it adds a path and no copy of the weights.

**Assumed, not documented:** the serving software cannot continue without its
peer and reloads both halves; a supervisor restarts it as soon as the link is
up; detection time is not counted. NVIDIA's Spark Stacking page, read
2026-12-12, says nothing about link loss, reboot or auto-restart. The claim
that holds for any runtime is only that no half can serve alone.

## Invariants (enforced in `backend/tests/`)

- **Zero switches** — `switchesBetweenUnits` is 0 on every step (the model
  field is constrained to zero), and `test_the_switch_count_is_what_the_drawing_says`
  derives the same zero from the drawn path between the two adapters.
- **The pool doubles exactly when the link comes up** — `memoryPoolGb` is 0,
  then 128, then 256; the 128 → 256 step is `linktrain` and no other; a cabled
  but untrained link pools nothing.
- **Two address spaces, never merged** — `addressSpaces` is one per booted unit
  and reads 2 on every step where the pool reads 256.
- **The refusal is computed** — `fits(141, 1)` is false (141 + 8 > 128),
  `fits(141, 2)` is true; the `refused` step's flag is that function's answer,
  with nothing loaded and nothing read.
- **Dell's parameter claims depend on precision** — 200B fits one unit and 400B
  fits two at 4 bits per weight, and neither fits at 8.
- **Slower per token than the model that fits** — both rates are
  `seconds_per_token()` for their placement (bytes read per unit over
  273 GB/s × 0.6, plus crossings); pair < single.
- **A second box does not speed up one stream** — the same model in one
  hypothetical pool is at least as fast, and splitting the model that already
  fits makes it slower.
- **Every token crosses the cable, and the cable is not the bottleneck** —
  `cableKbPerToken` is nonzero exactly while the split model runs; the wire
  rate is recomputed from bytes and token time, is under 0.01% of the port,
  and crossings are under 5% of each token's time.
- **Half the model crosses the cable exactly once**, bound by the drive, not
  the port.
- **Splitting the model is the longest stage** (unique max `cycleCost`).
- The second unit is dark until it is cabled; the cable lights only with the
  link up; both units light as twins while the pair generates; power stays
  under 280 W per powered unit.
- **Geometry carries the lesson** (`tests/test_anatomy.py`) — the units are
  identical mirror twins; the cable is the only region in the gap and runs
  exactly from adapter to adapter; there is no switch kind, id or label; each
  memory pool spans its own CPU and GPU and stops at its box, and no region
  spans both units; the cable is drawn no thicker, relative to a pool, than
  25 GB/s is to 273 GB/s.

The signature tour step is `two-boxes-one-node` (trace cursor 8, the split).

## Sourced, claimed, illustrative, unpublished

**Sourced** (URLs below, all opened): 128 GB LPDDR5X unified memory and the
64 GB option; 273 GB/s (NVIDIA, StorageReview); 20-core Arm CPU split; GB10
TDP 140 W; ConnectX-7 with two QSFP ports capped at 200 Gb/s each, Ethernet
only, two PCIe Gen5 x4 links to the SoC; "1 required to connect to another"
(Dell); approved 400–500 mm cables and Dell's 50 cm option; up to three units
cabled directly and four through a switch (NVIDIA); 280 W USB-C adapter (Dell;
NVIDIA's own unit is 240 W); DGX OS 7; 1/2/4 TB drives; dimensions and weight.

**Dell's and NVIDIA's claims, labelled as such:** up to 200 billion parameters
on one unit and 400 billion on two; "a single node" (Dell's blog). Neither
states a precision; the twin shows they hold at about 4 bits per weight.
NVIDIA's "up to 1 PFLOP FP4" is footnoted by NVIDIA as theoretical, using
sparsity.

**Community measurement, not vendor data:** about 14 GB/s per port, and the
one-node-versus-two token rates, from the llama_cpp_ex DGX Spark runbook. The
engine's constants were chosen so its rates land near those figures. That is
calibration, not validation.

**Illustrative:** both models (120B at 4 bits, 60 GB; 235B at about 4.8 bits,
141 GB), the 71/70 split, bytes read per token (3 GB and 12 GB), the 8 GB
per-unit reserve, the 60% achieved bandwidth, 16 kB per activation row, the
0.5 ms per-crossing overhead, the 3 GB/s drive rate, 400 prompt tokens/s in
prefill, every wattage and every timing.

**The twin's reading, not documented vendor behaviour:** that the second
unit's half of the weights is pushed over the cable from the first unit's
drive (how llama.cpp's RPC backend distributes a model; other runtimes have
each unit read its own copy); the layer split with two crossings per token
(tensor-parallel runtimes exchange far more and can run both units at once;
listed in the catalog, not modelled); the fit check with a fixed reserve.

**Unpublished or not found:** Dell states no quantization for its parameter
figures, no token rates for a pair, and no description of how the "single
node" is formed in software.

## Sources (opened)

- Dell, FCM1253 configuration page — https://www.dell.com/en-us/shop/desktop-computers/dell-pro-max-with-gb10/spd/dell-pro-max-fcm1253-micro
- Dell blog, How Dell Pro Max with GB10 transforms AI development (October 14, 2025) — https://www.dell.com/en-us/blog/how-dell-pro-max-with-gb10-transforms-ai-development
- NVIDIA, DGX Spark — https://www.nvidia.com/en-us/products/workstations/dgx-spark/
- NVIDIA docs, Spark Stacking — https://docs.nvidia.com/dgx/dgx-spark/spark-clustering.html
- NVIDIA, Connect Two Sparks playbook overview — https://build.nvidia.com/spark/connect-two-sparks/overview.md
- StorageReview, Dell Pro Max with GB10 review — https://www.storagereview.com/review/dell-pro-max-with-gb10-review
- llama_cpp_ex, DGX Spark runbook (community measurements) — https://llama-cpp-ex.hexdocs.pm/dgx-spark.md
- Qwen, Qwen3-235B-A22B config.json (num_hidden_layers 94; read 2026-12-10 for DCI-145's layer count) — https://huggingface.co/Qwen/Qwen3-235B-A22B/raw/main/config.json
- IT Brief, Dell unveils Pro Max with GB10 (October 14, 2025) — https://itbrief.co.uk/story/dell-unveils-pro-max-with-gb10-for-on-site-large-scale-ai-work

## Leads not opened (unverified, not cited in the app)

- Dell brochure PDF, "Top 5 reasons to choose Dell Pro Max with GB10" (fetched as unreadable binary) — https://www.delltechnologies.com/asset/en-in/products/workstations/briefs-summaries/top-5-reasons-to-choose-dell-pro-max-with-gb10-for-ai-workstation-development-brochure.pdf
- Dell spec sheet hosted by Connection (HTTP 403) — https://www.connection.com/media/304j10im/dell-pro-max-with-gb10-workstation-brochure-and-spec-sheet-en-dl1m2r9-original.pdf
- NVIDIA, Connect Two Sparks step-by-step page (HTTP 404 at the URL tried) — https://build.nvidia.com/spark/connect-two-sparks.md
- Notebookcheck: no announcement article for the Dell unit was found; only its DGX Spark price coverage appeared in search and was not opened — https://www.notebookcheck.net/Nvidia-GB10-powered-DGX-Spark-with-128-GB-LPDDR5X-memory-gets-700-price-hike.1236870.0.html
- HotHardware, DGX Spark 64 GB (seen in search results only) — https://hothardware.com/news/nvidia-dgx-spark-64gb-release

Cross-references: `DellProMaxGB300/` (the sibling whose two memories are one
address space — the contrast this twin is built on), `DellProMaxPlus/` (weights
cross a link exactly once into a discrete card; here half of them cross a cable
once into a second computer), `GPU/` (single-box decode is its memory-bound
roofline regime).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.
