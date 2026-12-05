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
