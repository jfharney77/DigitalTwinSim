# NvidiaJetsonAGXThor — source verification, November 27, 2026

Every source below was downloaded with `curl` and read as raw text: page
text stripped of tags, PDF text extracted with `mutool`, or raw Markdown from
`raw.githubusercontent.com`. No summarising fetch tool was used for any claim.
One web search was run, only to look for a change in T3000/T2000 shipping
status; it found none and settled nothing else.

## What changed

| Item | Before | After | Why |
|---|---|---|---|
| `reason` stage | 24,000 µs, `cycleCost` 5 (unique longest) | 15,000 µs, `cycleCost` 4 | The source of the 41 ms publishes its breakdown: 6.0 ms vision encoder + 8.8 ms language model, then 26 ms action head |
| `act` stage | 17,000 µs, `cycleCost` 4 | 26,000 µs, `cycleCost` 5 (unique longest) | Same |
| **Unique longest stage** | `reason` | **`act`** | Forced by the published breakdown; NVIDIA's own N1.6 table on Thor has the same direction (38 ms backbone, 49 ms action head) |
| Running total after `reason` | 28,000 µs | 19,000 µs | Follows |
| Offloaded running total after `reason` | 29,600 µs | 26,800 µs | Remote split re-proportioned |
| Remote split | 7,600 + 5,400 µs | 4,800 + 8,200 µs (still 13,000) | Kept in the on-board proportion; no RTX 5090 breakdown is published |
| Energy per cycle | 5,216,500 µJ, 104.33 W average | 5,162,500 µJ, 103.25 W average | Per-stage watts unchanged, durations moved |
| Work at a 70 W cap | 74,658 µs, about 13 Hz | 73,886 µs, 13.53 Hz | Follows |
| Work at a 40 W cap | 128,313 µs, about 7.8 Hz | 126,963 µs, 7.88 Hz | Follows |
| Work at a 90 W cap | (not quoted in copy) | 59,023 µs, 16.94 Hz | Follows |
| Power-table row labels | "MAXN (reported stock mode)", "120W (reported stock mode)", "illustrative cap" ×3 | MAXN (mode 0, no power budget), 120W (mode 1, default), 90W (mode 2), 70W (mode 3), 40 W "no stock mode" | NVIDIA's developer guide, releases 38.4 and 39.2 |
| Stock power modes in copy | "MAXN and 120W (RidgeRun's wiki; read second-hand)" | MAXN, 120W (default), 90W, 70W, from NVIDIA's own page | The twin was built a release behind (JetPack 7.0) |
| MAXN described as | "removes the cap", "no cap below the module's 130 W ceiling" | unconstrained, no power budget, experimental, not recommended for prolonged heavy workloads (NVIDIA's words) | NVIDIA's developer guide |
| Tour beat titles | "The longest stage: the model, on the module" / "A chunk of sixteen actions" | "The model starts, on the module" / "The longest stage: a chunk of sixteen actions" | Longest stage moved. Step ids unchanged |
| README "Unpublished" list | "NVIDIA's own control-rate or latency figure for a VLA on Thor" | removed; NVIDIA publishes them | Isaac-GR00T repository |

Unchanged: phase order, the 50,000 µs period, the 41,000 µs inference total,
48,000 µs of work, 2,000 µs of slack, the 54,000 µs offloaded total, the
4,000 µs overrun, the 26,000 µs break-even round trip, both hero counters,
every per-stage wattage, the signature tour step id
(`loop-closes-on-the-robot`) and its trace step, and `leveling.py` (byte
identical to `DellXPS14/backend/app/leveling.py`).

## The two findings a reader should know

1. **The 41 ms is not NVIDIA's number and NVIDIA's own are different.** The
   forum post is real and says what the twin said. It was made with the
   poster's own engine (FlashRT, hand-written CUDA kernels). NVIDIA's
   Isaac-GR00T repository gives GR00T N1.6 on Thor 92 ms end to end with
   TensorRT (10.9 Hz), which would not fit the twin's 20 Hz loop, and the
   current GR00T N1.7 76.8 ms with TensorRT or 35.6 ms with TensorRT and mixed
   NVFP4 in MAXN ("~28 Hz"), which would. The copy now says so in the `reason`
   and `act` trace steps (levels 1 to 5), the GPU and remote-GPU regions, the
   map statistics, the catalog, the first use case, the tour and the counters
   panel.
2. **NVIDIA's documented power modes contradict one row of the twin's cap
   model.** The model says a 120 W cap leaves the ledger unchanged because the
   peak is 118 W. NVIDIA's 120W mode, the default, holds the GPU to 1,386 MHz
   against 1,575 MHz in MAXN, so GPU-bound inference would be slower in it.
   The model was kept (it is the twin's and labelled so, and NVIDIA publishes
   no inference time per mode), and the contradiction is stated in the `slack`
   trace step, the power region, the 120W catalog option, the tour and the
   counters panel.

## Sources

| Source | Outcome | Date | URL actually read | How read | Claims settled or changed |
|---|---|---|---|---|---|
| NVIDIA developer forum thread 368788 | confirmed, and narrowed | 2026-11-27 | `https://forums.developer.nvidia.com/raw/368788` and the thread's `.json` | Raw post text | Post of May 2, 2026 by an independent developer: "GROOT N1.6 — Jetson AGX Thor: 45 ms (T=50) / 41 ms (T=16) → 22 / 24 Hz"; "RTX 5090: 13.08 ms (T=50) / 12.53 ms (T=16) → 76 / 80 Hz". The 41 ms and "about 13 ms" stand. New: the figures come from his own engine; copy now says so. An NVIDIA moderator replied without disputing the numbers |
| FlashRT repository (the poster's) | new source; corrected the split | 2026-11-27 | `raw.githubusercontent.com/LiangSu8899/FlashRT/main/README.md`, `.../examples/thor/README.md`, `.../examples/blackwell/README.md` (repository now `flashrt-project/FlashRT`) | Raw Markdown | Stage breakdown on Thor at T=16: SigLIP 6.0 ms, Qwen3 16L 8.8 ms, DiT 32L × 4 steps 26 ms, 41 ms end to end. "T is the action horizon." Replaced the illustrative 24/17 split with 15/26 and moved the longest stage. No RTX 5090 breakdown exists |
| NVIDIA Isaac-GR00T, `n1d6` branch, `scripts/deployment/README.md` | new source; contradicts a README statement | 2026-11-27 | `raw.githubusercontent.com/NVIDIA/Isaac-GR00T/n1d6/scripts/deployment/README.md` (and the branch README) | Raw Markdown | GR00T-N1.6-3B, 4 denoising steps: Thor TensorRT 5 + 38 + 49 = 92 ms, 10.9 Hz; RTX 5090 TensorRT 31 ms, 32.1 Hz. Default action horizon 16 |
| NVIDIA Isaac-GR00T, `main`, `README.md` and `scripts/deployment/README.md` | new source | 2026-11-27 | `raw.githubusercontent.com/NVIDIA/Isaac-GR00T/main/...` | Raw Markdown | "GR00T N1.7 runs at ~40 Hz on NVIDIA RTX PRO 6000 Blackwell Server Edition and ~28 Hz on Jetson AGX Thor with TensorRT". Table: AGX Thor (MAXN) 106.8 / 100.5 / 76.8 / 35.6 ms. `action_horizon` 16 → 40 in N1.7. Tested with JetPack 7.2 |
| NVIDIA Jetson Linux Developer Guide, "Supported Modes and Power Efficiency" | corrected (was never opened) | 2026-11-27 | `docs.nvidia.com/jetson/archives/r39.2/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonThor.html`; also `r38.4` and `r38.2` | Raw page text | r38.2: MAXN and 120W only. r38.4 and r39.2: MAXN (ID 0, budget n/a), 120W (ID 1, default), 90W (ID 2), 70W (ID 3), with the clock and core table. MAXN "is not the maximum performance mode ... experimental ... we don't recommend running heavy workloads for prolonged periods in this mode" |
| RidgeRun wiki, tuning power (JetPack 7.0) | confirmed for 7.0, superseded | 2026-11-27 | the cited URL | Raw page text | "supports two different power modes known as MAXN, and 120W"; "The default mode is 120W (mode ID 1)". True of JetPack 7.0 only |
| NVIDIA developer blog, "Introducing NVIDIA Jetson Thor" | confirmed | 2026-11-27 | the cited URL | Raw page text | Every T5000 and developer-kit figure the twin quotes, the dimensions, $3,499, JetPack 7 (Linux 6.8, Ubuntu 24.04, "Preemptable Realtime Kernel"), MIG, 7.5×, GR00T N1.5 at 2.74, TensorRT and MAXN for the benchmark, and "sensor data streams directly into GPU memory" verbatim |
| NVIDIA newsroom, August 25, 2025 | confirmed | 2026-11-27 | the cited URL | Raw page text | Availability date, "starting at $3,499", 130-watt envelope, adopter list, modules through distribution partners |
| NVIDIA blog, July 15, 2026 | confirmed, one detail tightened | 2026-11-27 | the cited URL | Raw page text | T3000 (865 FP4 teraflops, eight-core CPU, 32 GB), T2000 (400, 16 GB), Q1 2027, IGX T3000 with functional safety. Emulation: T3000 "later this month with JetPack 7.2.1", T2000 "in a future release"; the copy now says that and no longer implies both exist |
| NVIDIA developer blog, Jetson T4000 and JetPack 7.1 | confirmed (was search excerpts) | 2026-11-27 | the cited URL | Raw page text | January 5, 2026; 1,200 sparse FP4 TFLOPS, 1,536-core GPU, 12 cores, 64 GB, 40–70 W; "shares the same form factor and pin compatibility"; "modules are available". Its table prints the T5000 GPU as "2,650-core", against 2,560 in the launch blog and on the product page; the twin keeps 2,560 |
| arXiv 2503.14734, GR00T N1 | confirmed (was search excerpts) | 2026-11-27 | `https://arxiv.org/pdf/2503.14734` (v2) | PDF text | System 2 VLM and System 1 diffusion transformer; "We set H = 16"; "K = 4 inference steps"; "sampling a chunk of 16 actions is 63.9ms on an L40". Copy changed from "a few denoising passes" to four where the level names a number, and from "NVIDIA's GR00T papers" to "the GR00T N1 paper" |
| NVIDIA Jetson Thor product page | confirmed (was not opened) | 2026-11-27 | the cited URL | Raw page text | Specification table agrees with the launch blog; 40–130 W; T3000/T2000 banner |
| NVIDIA JetPack downloads page | new source | 2026-11-27 | `https://developer.nvidia.com/embedded/jetpack/downloads` (and `/embedded/jetpack`) | Raw page text | Current release is JetPack 7.2.2 with Jetson Linux 39.2.2; still Linux 6.8 and Ubuntu 24.04 |
| Jetson T5000 datasheet | still unavailable | 2026-11-27 | guessed download-centre URL returned 404; the download centre needs a sign-in | not read | Nothing rests on it alone: every figure it would carry is confirmed by the launch blog and the product page |

## Shipping status and versions as of November 27, 2026

- Jetson AGX Thor developer kit and T5000 module: shipping since August 25,
  2025. No change.
- Jetson T4000: available since January 5, 2026. No change.
- Jetson T3000 and T2000: still announced for Q1 2027, no price. No change.
- JetPack: 7.2.2 (Jetson Linux 39.2.2) is current. The twin was written
  against 7.0; only the power-mode list depended on the release.
- GR00T: N1.7 is current (N1.6 is the model the 41 ms belongs to).

## Sentences no source supports

Found in the twin as built; all are corrected or relabelled now.

1. README, "Unpublished": "NVIDIA's own control-rate or latency figure for a
   VLA on Thor". NVIDIA publishes them (92 ms for N1.6, 35.6 ms and "~28 Hz"
   for N1.7). False when written; the N1.6 table dates from April 2026.
2. Catalog, `maxn`: "MAXN removes the cap" and "No cap below the module's
   130 W ceiling". NVIDIA's page gives MAXN no power budget, says hardware
   throttling starts when module power exceeds the TDP budget, and does not
   tie MAXN to 130 W. The engine also labelled its 130 W row "MAXN"; the label
   now says the pairing is the twin's.
3. Map, power region, and catalog `mode-120w`: "the stock modes reported for
   the T5000 are MAXN and 120W". True of JetPack 7.0, out of date since
   JetPack 7.1 (January 2026).
4. Catalog `mode-120w`: "so its cap model leaves this mode's ledger
   unchanged", offered without the caveat that NVIDIA's 120W mode lowers the
   GPU clock. The sentence is kept as a statement about the model and the
   contradiction now follows it.
5. Trace, `reason` (standard level): "what NVIDIA's GR00T papers call
   System 2". One paper was read; it is cited by name now.
6. Trace and tour: "the split between the two parts is illustrative" was
   honest, but the split it described (backbone longer than action head) is
   the reverse of both published breakdowns.
7. Catalog, `t3000-t2000`, and the third use case: "NVIDIA says developers
   can emulate them on the Jetson AGX Thor developer kit in the meantime".
   NVIDIA promised T3000 emulation with JetPack 7.2.1 and T2000 emulation
   later; no page read today confirms either has shipped.

No sentence attributed to NVIDIA in quotation was found to be invented. The
one near-quotation, "streaming sensor data directly into GPU memory", is
NVIDIA's "sensor data streams directly into GPU memory".

Not attributed to a source and not checked against one: "the AE suffix is
Arm's automotive-enhanced line"; the description of EtherCAT; the remark that
MIPI CSI-2 is the camera interface found in phones.

## Still unverified

- Nobody but the FlashRT author is known to have reproduced the 41 ms or the
  12.53 to 13.08 ms. It remains one developer's self-reported figure.
- The power mode the 41 ms was measured in is not stated anywhere.
- Whether T3000 emulation actually shipped in JetPack 7.2.1.
- The T5000 datasheet was not read.
- NVIDIA publishes no inference time in the 120W, 90W or 70W modes, so the
  cap table stays the twin's model in every row.

## Checks run

- `cd backend && python -m pytest -q`: 79 passed (77 before; two tests added:
  the published inference split, and the power table naming NVIDIA's modes).
- `cd frontend && npm run build`: built.
- `python3 scripts/gen_sources.py --check`: no line for this twin.
- From the repo root, `python3 -m pytest -q compose Learn scenarios`: 196
  passed, 7 failed. All seven are `PhysicsCDU` tests (compose `test_c2`,
  `test_edges`, `test_seam_integrity`, and Learn's
  `test_scenario_quoted_numbers[PhysicsCDU]`), in a directory another pass is
  editing; none reads this twin. `scenarios` alone: 15 passed.

## Addendum, 4 December 2026: the `loop-overruns` failure scenario

No new source was read. The scenario uses the figures recorded above from NVIDIA's Isaac-GR00T `n1d6` deployment guide (Thor with TensorRT: 5 + 38 + 49 = 92 ms, 10.9 Hz; RTX 5090: 31 ms). The twin's own: the split of the 31 ms, the rule that an overrunning cycle skips the missed tick (10 Hz here, against NVIDIA's 10.9 Hz back to back), and leaving NVIDIA's 5 ms of data processing out because the twin's own sensing stages stand in its place (94 ms of work, against 92 ms end to end). All of this is in the scenario's `basis`, shown in the UI.

## Trace decision, 5 December 2026 (DCI-020)

This twin's row of the NVIDIA trace decisions table
([`../docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md)); the
machine-readable copy is [`trace_decision.json`](trace_decision.json), and
`backend/tests/test_trace_decision.py` asserts the default trace matches it.

| Twin | Verdict | Decided source | Date | Who decided |
|---|---|---|---|---|
| NvidiaJetsonAGXThor | Both | NVIDIA Jetson AI Lab, "GR00T N1.7 on Thor": 13.6 ms backbone, 17.2 ms action head, 39.9 ms end to end, TensorRT optimized + mixed NVFP4, MAXN, JetPack 7.2 | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

### What was read today

All with `curl`, as raw text; no summarising tool.

| Source | URL read | What it settled |
|---|---|---|
| NVIDIA Isaac-GR00T, `main`, `scripts/deployment/README.md` | `raw.githubusercontent.com/NVIDIA/Isaac-GR00T/main/scripts/deployment/README.md` | Re-read. The N1.7 table is as recorded on November 27: AGX Thor (MAXN) 106.8 / 100.5 / 76.8 / 35.6 ms; RTX Pro 6000 Blackwell Server Edition 24.7 ms with TensorRT; H100 22.9 ms. Conditions: `libero_10` checkpoint, 32 DiT blocks, batch 1, action horizon 40, four denoising steps, two 256×256 cameras, "include preprocessing and action decoding, excluding RPC"; Thor in MAXN with `jetson_clocks`. It gives **no stage breakdown** for N1.7 and no mixed NVFP4 figure for any device but Thor. It links the Jetson AI Lab recipe as the Thor quantization recipe |
| NVIDIA Isaac-GR00T, `main`, `README.md` | `raw.githubusercontent.com/NVIDIA/Isaac-GR00T/main/README.md` | Re-read. "GR00T N1.7 runs at ~40 Hz on NVIDIA RTX PRO 6000 Blackwell Server Edition and ~28 Hz on Jetson AGX Thor with TensorRT"; "`action_horizon` expanded from `16` to `40`" |
| NVIDIA Isaac-GR00T, `n1d6`, `scripts/deployment/README.md` | `raw.githubusercontent.com/NVIDIA/Isaac-GR00T/n1d6/scripts/deployment/README.md` | Re-read. Thor TensorRT 5 + 38 + 49 = 92 ms, 10.9 Hz; RTX 5090 TensorRT 31 ms. Unchanged; the `loop-overruns` scenario's figures stand |
| NVIDIA Jetson AI Lab, "GR00T N1.7 on Thor" (new source) | `https://www.jetson-ai-lab.com/tutorials/groot_n17_on_thor/` | The one NVIDIA page with a stage breakdown for N1.7 on Thor. "Benchmarked on Jetson AGX Thor Developer Kit (JetPack 7.2, MAXN power mode), GR00T-N1.7-LIBERO/libero_10, 4 denoising steps, 1 camera, batch size 1." Rows (backbone / action head / end to end / frequency): PyTorch eager 47.7 / 68.2 / ~126 ms / 8.0 Hz; torch.compile 48.6 / 46.8 / ~105 / 9.5; TensorRT bf16 27.0 / 45.0 / ~81 / 12.3; TensorRT optimized + FP8 14.1 / 21.1 / ~44 / 22.6; **TensorRT optimized + mixed NVFP4 13.6 / 17.2 / ~40 / 25.1**. The expected output prints "E2E: median=39.9 ms, mean=41.0 ± 1.8 ms (25.1 Hz)", backbone 13.56 ms, action head 17.18 ms |

### Why 39.9 ms and not 35.6 ms or 92 ms

The brief's rule was to use the figure NVIDIA headlines for the current model
only if a stage split can be built from NVIDIA's own text. The deployment
guide's 35.6 ms has no split. NVIDIA's linked recipe has one, for a separate
measurement of the same build that came out slower (39.9 ms, one camera). The
trace uses the recipe: all three numbers come from one NVIDIA table, and it
is the less favourable of NVIDIA's two mixed NVFP4 figures. The 35.6 ms is
stated beside it wherever the level allows.

The backbone and action head sum to 30.8 ms; the end-to-end figure is 39.9 ms.
The other 9.1 ms (preprocessing, action decoding and glue, which NVIDIA does
not break down) is charged to the `act` stage, so the two inference stages
sum to what NVIDIA measured end to end. Dropping it would have flattered the
loop by 9 ms. The twin's own `sense`, `ingest` and `check` stages (5,500 µs)
are still charged, which counts some preprocessing twice.

### Numbers that moved in the default trace

| Item | Before | After |
|---|---|---|
| Model and source | GR00T N1.6, FlashRT (one developer) | GR00T N1.7, NVIDIA (TensorRT optimized + mixed NVFP4, MAXN) |
| `reason` stage | 15,000 µs | 13,600 µs |
| `act` stage (still the unique longest, `cycleCost` 5) | 26,000 µs | 26,300 µs |
| On-board inference | 41,000 µs | 39,900 µs |
| Running total after `reason` / `act` / `check` / `actuate` | 19,000 / 45,000 / 47,000 / 48,000 µs | 17,600 / 43,900 / 45,900 / 46,900 µs |
| Slack | 2,000 µs (4%) | 3,100 µs (6.2%) |
| Remote inference | 13,000 µs (developer, RTX 5090), split 4,800 + 8,200 | 24,700 µs (NVIDIA, RTX PRO 6000 Blackwell Server Edition, TensorRT), split 8,400 + 16,300 (illustrative split) |
| Offloaded stage `reason` / `act` | 22,800 / 24,200 µs | 26,400 / 32,300 µs |
| Offloaded running total after `reason` / `act` / `check` / `actuate` | 26,800 / 51,000 / 53,000 / 54,000 µs | 30,400 / 62,700 / 64,700 / 65,700 µs |
| Offloaded overrun | 4,000 µs | 15,700 µs |
| Break-even round trip | 26,000 µs | 14,300 µs |
| Energy per cycle, average power | 5,162,500 µJ, 103.25 W | 5,077,100 µJ, 101.54 W |
| Work at a 90 W cap | 59,023 µs, 16.94 Hz | 57,561 µs, 17.37 Hz |
| Work at a 70 W cap | 73,886 µs, 13.53 Hz | 72,006 µs, 13.89 Hz |
| Work at a 40 W cap | 126,963 µs, 7.88 Hz | 123,673 µs, 8.09 Hz |
| Highest rate at 130 and 120 W | 20.83 Hz | 21.32 Hz |
| Actions per chunk | 16 | 40 |
| Remote GPU against module | about 3 to 1 | about 1.6 to 1 |
| Tour beat title | "The longest stage: a chunk of sixteen actions" | "The longest stage: a chunk of forty actions" |
| Tour question, correct choice / offloaded distractor | 48,000 µs / 54,000 µs | 46,900 µs / 65,700 µs |

Unchanged: the 50,000 µs period, phase order, every stage but the two
inference stages, the 30,000 µs round trip, the 4,000 µs codec, every
per-stage wattage, both hero counters (0 and 0; offloaded 1 and 2), the
unique longest stage (`act`), every step label, the signature tour step id
and its trace step, `leveling.py`. The `loop-overruns` scenario's numbers did
not move (94,000 µs of work, 44,000 µs overrun, offloaded 72,000 µs); three
sentences of its prose that named the old default were rewritten, and it now
carries its own chunk length of 16.

### Does the signature claim hold

Yes, with conditions that are now on screen. The loop closes by 3,100 µs on
NVIDIA's 39.9 ms. With the twin's other stages unchanged (7,000 µs) the loop
can spare 43 ms for the model, so of NVIDIA's published Thor figures only the
two mixed NVFP4 measurements fit (39.9 and 35.6 ms). FP8 (about 44 ms) misses
by about a millisecond; unquantized TensorRT (76.8 to 81 ms), N1.6 (92 ms)
and the PyTorch figures miss by a wide margin
(`test_nvidias_slower_published_configurations_would_miss`). The figure was
measured in MAXN with `jetson_clocks`, the mode NVIDIA calls experimental and
advises against for prolonged heavy workloads; NVIDIA publishes nothing for
the default 120W mode, whose GPU clock is about 12 percent lower. The
network-hop half of the claim does not depend on any timing.

No constant was tuned: the period, the sensing, checking and actuation
stages, the round trip, the codec and the watts are as they were.

### The two counterfactual traces

- `developer-engine` (new, `backend/app/developer.py`): the former default,
  stage for stage. `tests/test_developer.py` asserts its served trace has the
  sha256 digests the default was pinned to on 4 December, at levels 1, 3 and
  5. Its scenario note says the figure is one developer's, not NVIDIA's
  software, and that NVIDIA's figure for that model is 92 ms.
- `loop-overruns` (4 December): rechecked against the `n1d6` guide today;
  figures unchanged.

### Still unverified

- NVIDIA's inference time for N1.7 on Thor in the 120W, 90W or 70W modes.
- A stage breakdown for the deployment guide's 35.6 ms, or for any server GPU
  on N1.7; a mixed NVFP4 figure for any server GPU.
- Why the guide's two-camera measurement (35.6 ms) is faster than the
  recipe's one-camera measurement (39.9 ms). Neither page says.
- The on-board and remote figures come from different NVIDIA tables with
  different camera counts. The comparison is labelled so.
- The date of the Jetson AI Lab recipe (the page text carries one date,
  2026-07-08, in a setup step).
- `python3 scripts/gen_sources.py --check` was not run (the DCI rules bar the
  generators); `sources.json` was edited by hand to match the anatomy's
  source list.

### Checks run

- `python3 -m pytest -q -p no:cacheprovider NvidiaJetsonAGXThor`: 116 passed
  (102 before; `test_developer.py` and `test_trace_decision.py` are new).
- `npm run build` in `frontend/`: built.
- `scripts/smoke.sh NvidiaJetsonAGXThor`, then `--dark`, `--mobile`,
  `--keyboard`.
