# NvidiaJetsonAGXThor — robot control-loop digital twin

Same architecture as the other twins in this repo, applied to the **NVIDIA
Jetson AGX Thor** developer kit and its **Jetson T5000** module: NVIDIA's
robotics computer, with a 2,560-core Blackwell GPU, 14 Arm Neoverse-V3AE
cores, 128 GB of LPDDR5X shared by the CPU and GPU, and a module power range
of 40 to 130 W (NVIDIA's figures). The developer kit has been generally
available since August 25, 2025 at $3,499.

The one idea: **the robot's control loop closes on the robot.** A robot looks,
decides and moves on a fixed period with a deadline. The deciding is done by a
vision-language-action model (VLA), and the module exists so that the model
runs on the robot and no stage of the loop waits for a radio link. The trace
is one control cycle as a **time ledger** in integer microseconds whose stages
sum exactly to the loop period. Two hero counters exist to be zero and are both
computed: `deadlinesMissed` (the running total against the period) and
`networkHopsInLoop` (stages that light a `network`-kind region of the map).

Beside the real ledger the engine runs a **counterfactual**: the same cycle
with inference offloaded to a faster remote GPU (24.7 ms against the module's
39.9 ms, both NVIDIA's figures), over a 30 ms wireless round trip. It takes
two hops and finishes 15,700 µs late. The counterfactual is not rigged with a
slow server; the round trip is what loses, and `break_even_round_trip_us()`
gives the boundary (14,300 µs) with both sides tested. The secondary lesson is
the power mode: the energy ledger is exact, and a lower module power cap
lengthens inference and lowers the rate the loop can hold.

**Read this before trusting the 39.9 ms.** Since 5 December 2026 (DCI-020)
the default trace uses NVIDIA's own published inference time, not the
independent developer's 41 ms it was built on. The figure is from NVIDIA's
Jetson AI Lab recipe for GR00T N1.7 on Jetson AGX Thor: backbone 13.6 ms,
action head 17.2 ms, 39.9 ms end to end (25.1 Hz), with TensorRT optimized and
mixed NVFP4 quantization, in MAXN on JetPack 7.2, one camera, batch 1, four
denoising steps. The loop closes by 3,100 µs, and it closes **only** in that
kind of configuration:

| NVIDIA's published figure on Thor | Inference | Work in the twin's ledger | Fits 50 ms |
|---|---|---|---|
| N1.7, TensorRT optimized + mixed NVFP4, MAXN (AI Lab recipe; the default) | 39.9 ms | 46.9 ms | yes, by 3.1 ms |
| N1.7, same build, deployment guide's two-camera measurement ("~28 Hz") | 35.6 ms | 42.6 ms | yes, by 7.4 ms |
| N1.7, TensorRT optimized + FP8 | about 44 ms | about 51 ms | no |
| N1.7, TensorRT full pipeline, unquantized | 76.8 to about 81 ms | 83.8 to 88 ms | no |
| N1.7, torch.compile / PyTorch eager | 100.5 to about 126 ms | over 107 ms | no |
| N1.6, TensorRT (the `loop-overruns` scenario) | 92 ms | 94 ms | no |

MAXN is the mode NVIDIA calls experimental and does not recommend for
prolonged heavy workloads; NVIDIA publishes no inference time in the default
120W mode, whose GPU clock is about 12 percent lower. So the signature claim
holds on NVIDIA's numbers, with a thin margin and stated conditions, and the
screen says so: the configuration is under the scenario picker, in the loop
intro, in the `reason`, `actuate` and `slack` steps and in the signature tour
beat. The developer's 41 ms trace is still selectable as the
`developer-engine` scenario, byte-identical to the former default. See
[`trace_decision.json`](trace_decision.json) and `VERIFICATION.md`.

```
backend/   app/{models,anatomy,engine,chunking,sharing,scenarios,developer,catalog,usecases,leveling,tour,viz,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{BoardView,AnatomyPage,
           CatalogPage,UseCasePage,LoopControls,LoopCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8095 background, frontend :5268
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8095` (override with `API_TARGET`).
  Trace endpoint is `GET /api/loop` returning `LoopResponse` (the trace plus an
  `arithmetic` block with the sums and the power-cap table); also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/chunking`, `/api/sharing`, `/api/health`. Pages: `/` (the cycle), `#anatomy`, `#components`,
  `#usecases`, `#chunking`, `#sharing`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N`.

Phase order: `tick → sense → ingest → reason → act → check → actuate → slack`.

| Step | Phase | What runs | Stage µs | Running µs | Offloaded running µs | Module W |
|---|---|---|---|---|---|---|
| 0 | tick | period timer, real-time wake | 500 | 500 | 500 | 45 |
| 1 | sense | camera frames over QSFP28, joint state over CAN | 2,000 | 2,500 | 2,500 | 55 |
| 2 | ingest | vision engines prepare inputs | 1,500 | 4,000 | 4,000 | 60 |
| 3 | reason | vision-language backbone on the GPU (NVIDIA: 13.6 ms) | 13,600 | 17,600 | 30,400 (1 hop) | 118 |
| 4 | act | action head, a 40-action chunk, plus the rest of NVIDIA's 39.9 ms call (max dwell) | 26,300 | 43,900 | 62,700 (2 hops, missed) | 112 |
| 5 | check | limit check on the real-time CPU cores | 2,000 | 45,900 | 64,700 | 62 |
| 6 | actuate | joint targets out on CAN | 1,000 | 46,900 | 65,700 | 50 |
| 7 | slack | derived: period − work | 3,100 | 50,000 | 65,700 | 42 |

Energy for the cycle is 5,077,100 µJ, an average of 101.54 W.

The `act` stage is 26,300 µs because the two inference stages are made to sum
to NVIDIA's end-to-end 39.9 ms: 17,200 µs is NVIDIA's action-head figure and
9,100 µs is the part of the policy call (preprocessing, action decoding) that
NVIDIA's table attributes to neither half. The twin's own sense, ingest and
check stages are charged on top, which counts some preprocessing twice and
errs against the loop, not for it.

## Deadline or buffer (DCI-203)

The trace calls the model every tick. `GET /api/chunking`, shown under the map
(`#chunking`), is the same loop with the model called every h ticks while the
last chunk of actions plays. The trace, the counters and the power table are
unchanged. The proofs, what NVIDIA states about chunk execution, and the
estimates are in [`spec_chunking.md`](spec_chunking.md);
`python3 tools/thor_chunk_tables.py` works the tables independently.

- Synchronous misses are a tail probability: 3.07% of ticks at 39.9 ms with an
  estimated log-normal spread of 0.04; 90.8% for the 120W GPU-bound reading.
- With 40 actions one tick apart the buffer does not run dry at the median for
  any h up to 38; with the 16 actions of the timed LIBERO checkpoint, up to 14.
- Average power is 44.05 W + 57.49 W / h at 39.9 ms: 101.5 W at h = 1, 72.8 at
  h = 2. 90W and 70W do not run at h = 1 and do at h = 2.

## A second model beside the policy (TI-040)

The catalog's second model fits in 128 GB, but the loop has 3,100 µs of slack.
`GET /api/sharing?share=&kernelMs=&horizon=`, shown under the map (`#sharing`),
draws two ticks under three schedules. The trace is unchanged.
`python3 tools/thor_sharing_tables.py` works the figures independently.

| Schedule | Input | Result |
|---|---|---|
| Time-slice | `share` s, permille of the GPU during the call | call = 39.9 ms / (1 − s); the largest s that fits is 72 permille (7.2%) |
| Run to completion | `kernelMs`, the length of an uninterruptible kernel | worst case the call waits it; 3,100 µs fits, 3,101 µs misses |
| Chunked | `horizon` h, NVIDIA's execution horizon | GPU time with no policy call per 100 ms: 20.2 ms at h = 1, 60.1 ms at h = 2 |
| Multi-Instance GPU | none | cannot be computed: no published policy time on a slice |

**Assumption:** all 39.9 ms of NVIDIA's call is GPU-bound. The 7.2% belongs to
this build (N1.7 mixed NVFP4, MAXN, 20 Hz) and is not a product limit; a real
scheduler divides time less cleanly, so it is a lower bound on harm. Kernel
lengths are the reader's estimates.

**What NVIDIA states (read December 12, 2026):** compute preemption in the
developer kit guide's sample deviceQuery output; MPS and green contexts in
CUDA 13.0 for Thor, with some MPS features unsupported on Tegra; MIG on Thor
from JetPack 7.2, as instances of 12 and 8 streaming multiprocessors. No
time-slice length or preemption latency was found.

## Invariants (enforced in `backend/tests/`)

- **The stages sum exactly to the period**: integer microseconds, no
  tolerance; the ledger is a running sum; the slack is derived as
  `period − work` and is positive.
- **No deadline is missed on the robot**: `deadlinesMissed == 0` on every
  step and equals `missed(cumulative)`.
- **No stage leaves the robot**: `networkHopsInLoop == 0` on every step, and
  no stage lights the radio, the round trip or the remote GPU.
  `test_the_hop_counter_can_count` proves the counter is not a constant.
- **The offloaded loop takes two hops and misses**, computed by the same
  ledger; only the two inference stages differ between the ledgers.
- **The remote GPU is faster and still loses**: remote inference is NVIDIA's
  24.7 ms for the same model on an RTX PRO 6000 Blackwell Server Edition,
  less than the module's 39.9 ms, and the round trip plus codec costs more
  than it saves.
- **Offloading fits exactly when the round trip is short enough**: at the
  break-even round trip it fits, one microsecond more and it misses; a 2 ms
  wired tether would beat the module.
- **On-board inference is the longest stage**: the `act` stage (the action
  head) holds the unique max `cycleCost` and the longest duration; inference
  is more than half the period. This is the honest cost of the idea.
- **The inference split is the published one**: 13,600 µs of backbone and
  26,300 µs for the action stage (17,200 µs of action head plus the 9,100 µs
  NVIDIA's table leaves unattributed), summing to NVIDIA's 39,900 µs.
- **NVIDIA's slower published configurations would miss**
  (`test_nvidias_slower_published_configurations_would_miss`): with the
  twin's other stages unchanged, 39.9 and 35.6 ms fit and 44, 76.8, 81, 92,
  100.5 and 106.8 ms do not. No constant was tuned to rescue the loop.
- **The trace matches its decision row** (`test_trace_decision.py`): the
  headline figures in `trace_decision.json` are the default trace's.
- **The former default is intact** (`test_developer.py`): the
  `developer-engine` scenario's trace has the digests the default had before
  5 December 2026, at levels 1, 3 and 5.
- **The power table names NVIDIA's stock modes**: MAXN, 120W (default), 90W
  and 70W; 40 W is labelled as no stock mode.
- Inference runs on the GPU and nothing else does; the check runs on the CPU;
  the loop begins at the sensors and ends at the actuators; the CAN bus is lit
  in both directions; storage is never in the loop.
- **The energy ledger closes**: watts × microseconds as integer microjoules,
  summed with no tolerance. Module power stays inside 40 to 130 W, peaks in
  inference, and the fan runs exactly then.
- **A lower power cap lowers the loop rate**: work per cycle never shrinks as
  the cap falls; 130 W and 120 W fit 20 Hz; 90 W, 70 W and 40 W do not
  (57,561, 72,006 and 123,673 µs of work: 17.37, 13.89 and 8.09 Hz). This
  is the twin's cap model. NVIDIA's documented 120W mode lowers the GPU clock
  (1,386 against 1,575 MHz), so the model's "120 W: unchanged" row is
  optimistic, and the copy says so.
- Geometry (`test_anatomy.py`): a visible gap between everything on the robot
  and everything off it, with no region in the gap; the radio is the last
  thing on the robot; zones read left to right; the GPU is the biggest block
  on the module; the memory strip spans the GPU and the CPU; sensors sit above
  the joint drives and the CAN bus spans both.
- Tour (`test_tour.py`): signature step `loop-closes-on-the-robot` pins the
  `actuate` step by label; it lights exactly the regions the trace passes data
  through and nothing off the robot; only the counterfactual beat lights
  anything past the gap, and its script quotes the engine's numbers.
- Reading levels: the anatomy overview and all 8 trace steps at five levels;
  the tour intro and 8 scripts at 1/3/5. `leveling.py` is the shared file,
  byte for byte.

## Where research changed the brief

- **The loop is a policy cycle, not a servo loop.** The brief suggested one
  control cycle of "sensors, perception, planning, actuation". Research on
  NVIDIA's GR00T models shows a two-part model (a vision-language backbone and
  an action head that emits a chunk of 16 actions), so the trace has two
  inference stages, `reason` and `act`, and the kilohertz joint loop is placed
  in the joint drives, not on the module.
- **The counterfactual's server is faster than the module.** NVIDIA's
  deployment guide gives GR00T N1.7 24.7 ms on an RTX PRO 6000 Blackwell
  Server Edition with TensorRT, against 39.9 ms on Thor in its fastest build.
  The twin gives the remote GPU that 24.7 ms, and the miss comes from the
  round trip alone. On a wired tether the offloaded loop would win, and the
  copy says so. (Until December 2026 the twin used one developer's figures:
  13 ms on an RTX 5090 against 41 ms on Thor.)
- **20 Hz, with thin slack.** The inference time fixes how fast the loop can
  go. The twin uses a 50 ms period, which leaves 3.1 ms of slack on NVIDIA's
  39.9 ms; the copy calls that thin. With NVIDIA's unquantized or N1.6
  figures the loop would not reach 20 Hz at all.
- **Whose inference figure (decided December 2026, DCI-020).** The twin was
  built on an independent developer's 41 ms for GR00T N1.6 with his own
  engine. The November source check found NVIDIA's own figures and that they
  differ. The default trace now uses NVIDIA's N1.7 figure; the developer's
  trace is the `developer-engine` scenario and NVIDIA's N1.6 figure is the
  `loop-overruns` scenario.
- **Power modes (corrected November 2026).** NVIDIA states a 40 to 130 W
  range. The twin was built against JetPack 7.0, whose only stock T5000 modes
  were MAXN and 120W. NVIDIA's developer guide for Jetson Linux 38.4 and 39.2
  lists four: MAXN (mode 0, no power budget), 120W (mode 1, the default), 90W
  (mode 2) and 70W (mode 3). The table's 90 W and 70 W rows now carry those
  names. The work times in every row are still the twin's cap model; NVIDIA's
  modes cap clocks and take cores offline, and NVIDIA publishes no inference
  time per mode. 40 W has no stock mode.
- **The split of the developer's 41 ms (corrected November 2026).** The twin
  first split it 24 / 17 ms, backbone longer. FlashRT publishes the breakdown
  (6.0 ms vision encoder, 8.8 ms language model, 26 ms action head), so the
  `developer-engine` scenario uses 15 / 26 ms. NVIDIA's own tables agree on
  the direction for N1.6 (38 / 49 ms) and for N1.7 (13.6 / 17.2 ms).
- **The family grew.** The T4000 (64 GB, 40 to 70 W) became available in
  January 2026, and on July 15, 2026 NVIDIA announced the T3000 and T2000 for
  the first quarter of 2027. They appear in the catalog, labelled announced.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA):** the T5000's GPU, CPU, memory, bandwidth, TFLOPS ratings,
40 to 130 W range, developer-kit I/O (QSFP28 4× 25 GbE, 5 GbE, two CAN
headers, M.2 NVMe, Wi-Fi 6E), camera limits, PVA, JetPack 7 with Linux 6.8 and
a preemptible real-time kernel, Multi-Instance GPU, the $3,499 price, the
August 25, 2025 availability date, the adopter list, and the T3000/T2000
announcement.

**Sourced (NVIDIA), added by the verification pass:** the four stock power
modes and their clock and core limits; MAXN described as experimental;
GR00T N1.6 at 92 ms and N1.7 at 76.8 / 35.6 ms on Thor; N1.6's action horizon
of 16 and N1.7's of 40; JetPack 7.2.2 as the current release; the T4000's pin
compatibility.

**Sourced (NVIDIA), added on 5 December 2026 and used by the default trace:**
GR00T N1.7 on Thor at 13.6 ms backbone, 17.2 ms action head and 39.9 ms end to
end with TensorRT optimized and mixed NVFP4 in MAXN, and about 44 ms (FP8),
about 81 ms (unquantized TensorRT) and about 126 ms (PyTorch) in the same
table (Jetson AI Lab recipe); 24.7 ms for the same checkpoint on an RTX PRO
6000 Blackwell Server Edition (Isaac-GR00T deployment guide).

**Sourced (not NVIDIA), used only by the `developer-engine` scenario:** 41 ms
of inference for GR00T N1.6 on Jetson AGX Thor at an action horizon of 16, its
split into about 15 and 26 ms, and 12.53 to 13.08 ms on an RTX 5090, from one
developer's forum post and his FlashRT repository (his own engine; nobody
else's reproduction was found). From the GR00T N1 paper: the two-part model
and four denoising steps.

**Illustrative:** the 20 Hz period; every stage time other than the two
inference stages; charging the unattributed 9.1 ms of NVIDIA's call to the
`act` stage; the split of the remote 24.7 ms into 8.4 and 16.3 ms (NVIDIA
publishes no breakdown for it; it keeps the on-board proportion); the 30 ms
round trip and 4 ms codec; every per-stage wattage; the power-cap model
(`t' = t × watts / cap`) and its table. The on-board and remote figures come
from two NVIDIA tables with different camera counts (one and two).

**Unpublished, stated as such:** any adopter's control architecture or loop
timing; the power mode the developer's 41 ms was measured in; NVIDIA's
inference time in any mode but MAXN; a mixed NVFP4 figure for any server GPU; the real-time kernel's worst-case latency; a robot battery
capacity (none is given); T3000/T2000 prices. (An earlier version of this
list said NVIDIA publishes no latency figure for a VLA on Thor. It does; see
above.)

**The twin's own reading, labelled in the copy:** the deterministic limit
check on the CPU between the model and the motors; the kilohertz inner loop
living in the joint drives; that a 40-action chunk, of which NVIDIA's
open-loop evaluation default executes 16 per call, keeps the drives supplied
past one period; the build-the-ledger workflow in the third use case. All three use
cases are representative except the kit, price and emulation facts in the
third.

## Sources

All read as raw text on November 27, 2026 (downloaded page text, PDF text or
raw Markdown; no summarising tool). The three Isaac-GR00T pages were read
again, and the Jetson AI Lab recipe for the first time, on December 5, 2026. `VERIFICATION.md` has one row per source
and `sources.json` has the URLs.

- NVIDIA developer blog, "Introducing NVIDIA Jetson Thor"
- NVIDIA newsroom, August 25, 2025, Jetson Thor general availability
- NVIDIA blog, July 15, 2026, new Jetson Thor computers (T3000, T2000)
- NVIDIA developer blog on the Jetson T4000 and JetPack 7.1
- arXiv 2503.14734, the GR00T N1 paper (PDF text)
- NVIDIA developer forum thread on real-time inference on Thor and RTX
- RidgeRun wiki, Jetson AGX Thor power tuning (JetPack 7.0)
- NVIDIA's Jetson Thor product page
- NVIDIA Jetson Linux Developer Guide, "Supported Modes and Power
  Efficiency", releases 38.2, 38.4 and 39.2
- NVIDIA Isaac-GR00T repository: main README, main deployment guide, and the
  n1d6 branch's deployment guide
- NVIDIA Jetson AI Lab, "GR00T N1.7 on Thor" (the default trace's inference
  figures)
- FlashRT repository: main README and the Thor examples README
- NVIDIA's JetPack downloads page

Still not opened: the Jetson T5000 datasheet (the guessed download URL
returned 404; NVIDIA's download centre needs a sign-in). No claim in the twin
rests on it alone.

## Cross-references

- `DellNativeEdge/` manages estates of edge machines like this one; the radio
  this twin keeps out of the loop is what that twin's orchestrator talks over.
- `DellProMaxPlus/` makes the same refusal on a desk: inference stays on the
  device. There the reason is privacy and cost; here it is a deadline.
- `DellPowerEdgeXR8720t/` is another edge box with a clock to respect: no
  sector on air before the timing source locks.
- `GPU/` explains why inference time is what it is: the roofline and the
  memory-bound regime behind the two inference stages.

No NVIDIA product image or vendor logo ships; the one photograph in
`frontend/public/photos/` is listed under Photos.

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
| `jetson-agx-orin-devkit` | `the-model-runs-on-the-module` | `gpu` | Not Thor: the Jetson AGX Orin Developer Kit, the generation before, with its box. The module with the processor, GPU and memory is inside, under the finned heatsink. No openly licensed photograph of the Jetson AGX Thor kit was found. (Commons file "NVidia Jetson Orin AGX.png") | Auledas · CC BY 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Jetson AGX Thor", "Jetson Thor", "Nvidia Thor", "Nvidia Jetson developer kit" and the category "Nvidia Jetson". No photograph of the Thor kit or the T5000 module was found; the photograph is of the previous generation's kit and is captioned as that.

## Failure scenario: `loop-overruns`

`GET /api/loop?scenario=loop-overruns` serves a second trace beside the happy
path (`GET /api/scenarios` lists all three traces; an unknown id is a 404;
`#scenario=loop-overruns` opens it in the UI, and `&phase=act` pauses it where
the deadline passes). It is the same ledger with NVIDIA's GR00T N1.6 stage
times on Thor with plain TensorRT in place of the default's N1.7 mixed NVFP4
figures: 38,000 µs for the backbone and 49,000 µs for the action head. Its
numbers did not move when the default did on 5 December 2026; its prose now
names the new default.

| Step | Phase | Stage µs | Running total | Deadlines missed | Offloaded total |
|---|---|---|---|---|---|
| 0 to 2 | tick, sense, ingest | 4,000 | 4,000 | 0 | 4,000 |
| 3 | reason | 38,000 | 42,000 | 0 | 35,500 |
| 4 | act (max dwell) | 49,000 | 91,000 | 1 | 69,000 |
| 5 | check | 2,000 | 93,000 | 1 | 71,000 |
| 6 | actuate | 1,000 | 94,000 | 1 | 72,000 |
| 7 | wait | 6,000 | 100,000 | 1 | 100,000 |

What must still hold, enforced in `backend/tests/test_scenarios.py`: the
durations sum exactly to two periods; the miss is counted from the stage whose
running total passes the period and is never reset; network hops stay at 0;
the offloaded ledger, with NVIDIA's 31 ms RTX 5090 figure, also misses one
deadline and takes two hops; the happy path's trace and this trace are each
byte-identical to a pinned digest. The failure states carry two extra fields, `overrunUs` and
`periodsUsed`; the happy path's states do not.

**Documented:** the 38 ms, 49 ms, 92 ms end to end, 10.9 Hz and 31 ms figures
(NVIDIA's Isaac-GR00T `n1d6` deployment guide). **This twin's reading:** the
20 Hz period, every other stage time, the watts, the 30 ms round trip, the
split of the 31 ms (13,500 and 17,500 µs), and the rule that an overrunning
cycle skips the tick it missed, which gives 10 Hz where NVIDIA quotes 10.9 Hz
back to back. NVIDIA's 5 ms of data processing is not added on top of the
twin's own sensing and checking stages, so the work is 94 ms, not 92.

## Counterfactual scenario: `developer-engine`

`GET /api/loop?scenario=developer-engine` (`#scenario=developer-engine`)
serves the twin's default trace as it was until 5 December 2026: 41 ms of
inference for GR00T N1.6 from an independent developer's own engine (15,000 +
26,000 µs), 48,000 µs of work, 2,000 µs of slack, a 16-action chunk, and an
offloaded ledger built on the same developer's 13 ms for an RTX 5090
(54,000 µs, 4,000 µs late, break-even round trip 26,000 µs). Energy
5,162,500 µJ, 103.25 W average. `backend/app/developer.py` holds it and
`backend/tests/test_developer.py` pins its trace to the digests the former
default had. The scenario note on screen says it is not NVIDIA's software and
that NVIDIA's figure for the same model is 92 ms.
