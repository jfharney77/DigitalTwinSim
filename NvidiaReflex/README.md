# NvidiaReflex — click-to-photon digital twin

Same architecture as the other twins in this repo, applied to **NVIDIA
Reflex**: the low-latency technology a game integrates as an SDK, working with
the graphics driver, to shorten system latency (the time from a mouse click to
the pixels changing). The twin covers Reflex Low Latency mode (2020) and
reports Reflex 2 with Frame Warp at its researched status: announced in
January 2025 and not released. A July 2026 report found no release, and
NVIDIA's own Reflex page still read "coming soon" when re-read on November 27,
2026. A source-verification pass on that date is recorded in
`VERIFICATION.md`.

The one idea: **the render queue is deleted.** When the GPU is the bottleneck,
the CPU finishes each frame's work early. Finished frames wait in the render
queue, and the CPU, blocked behind a full queue, has already sampled the input
for the frame after, so every click is old before its frame starts to render.
Reflex has the game sleep before it samples input, sized so the CPU's work
lands just as the GPU comes free. The trace follows one mouse click to photons
as a millisecond ledger that sums exactly to end-to-end latency, beside the
same click with Reflex off. The hero counter is `msWaitingInRenderQueue`,
which exists to be 0; `cfMsWaitingInRenderQueue` is the counterfactual.
"Deleted" is the twin's word. NVIDIA's launch post says "eliminating the GPU
render queue" and is exact about it elsewhere: "The Reflex SDK doesn't disable
it though, it just empties it." The map keeps the queue drawn, dashed and
never lit, for that reason, and the copy says so.

Nothing about the queue is authored. `engine.frame_timing(mode, cpu_ms,
gpu_ms)` runs a frame loop (CPU work, an optional queue, GPU work) until it
settles, in three modes, and the trace is built from two of its ledgers:

| Mode | How it is modelled | Back pressure | Queue | Click to photons |
|---|---|---|---|---|
| `off` | CPU starts as soon as it can; one frame may wait in the queue | 5 ms | 10 ms | 40 ms |
| `driver-ultra` | queue depth 0; the game still samples early | 5 ms | 0 | 30 ms |
| `reflex` | sleep before the sample, sized to finish as the GPU frees | 0 | 0 | 25 ms |
| CPU-bound, `off` or `reflex` | GPU waits for the CPU, nothing queues | 0 | 0 | 21 ms both |

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PipelineView,AnatomyPage,
           CatalogPage,UseCasePage,ClickControls,ClickCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8107 background, frontend :5280
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8107` (override with `API_TARGET`).
  Trace endpoint is `GET /api/click` returning `ClickResponse` (the trace, the
  two end-to-end totals, the saving, and the `modes` contrast table); also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (one click), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N`
  deep links.

Phase order: `idle → peripheral → sample → simulate → submit → driver → queue
→ render → scanout → photons → warp`. One step per phase.

| Step | Phase | What happens | Adds (on / off) | Click age (on / off) |
|---|---|---|---|---|
| 0 | idle | GPU-bound game: CPU 5 ms, GPU 10 ms, 100 fps | — | 0 / 0 |
| 1 | peripheral | switch, mouse MCU, USB poll wait | 1.5 / 1.5 | 1.5 / 1.5 |
| 2 | sample | click waits half a frame to be sampled; Reflex sleeps here | 5 / 5 | 6.5 / 6.5 |
| 3 | simulate | game logic | 2 / 2 | 8.5 / 8.5 |
| 4 | submit | render submission | 2 / 2 | 10.5 / 10.5 |
| 5 | driver | driver builds command buffers | 1 / 1 | 11.5 / 11.5 |
| 6 | queue | hand-off: no wait with Reflex; 5 blocked + 10 queued without | 0 / 15 | 11.5 / 26.5 |
| 7 | render | GPU render (max dwell) | 10 / 10 | 21.5 / 36.5 |
| 8 | scanout | to mid-screen on a 240 Hz variable-refresh monitor | 2 / 2 | 23.5 / 38.5 |
| 9 | photons | display processing and pixel response; ledger closes | 1.5 / 1.5 | 25 / 40 |
| 10 | warp | epilogue: Frame Warp, announced and not released | 0 / 0 | 25 / 40 |

Key invariants (enforced in `backend/tests/`):

- **The click never waits in the render queue**: `msWaitingInRenderQueue` and
  `msBlockedByBackPressure` are 0 on every step.
- **The other half is tested too**: the same frame loop with Reflex off holds
  the frame for 10 ms in the queue after 5 ms of back pressure, and the
  counterfactual counters in the trace come from that model.
- **The render-queue region is never lit** by the trace; at the hand-off the
  driver and the GPU are.
- **The ledger sums exactly**: click age is the running sum of the stage lines
  with no tolerance (every figure is a multiple of 0.5 ms), closing at 25.0 ms
  and 40.0 ms.
- **The two ledgers agree until the hand-off and differ only there**, by
  15 ms from then on.
- **The frame rate does not rise**: 100 fps in both runs and in all three
  GPU-bound mode rows.
- **GPU render is the unique longest stage** (`cycleCost` max) and Reflex
  leaves it alone: the honest cost is that the largest line in the ledger is
  untouched.
- **The idle time is moved, not destroyed**: Reflex's sleep equals the
  counterfactual's back pressure (`g - c`), and sits before the input sample.
- **The wait to be sampled is half a frame in both runs.**
- **Reflex saves nothing when CPU-bound**: the two CPU-bound ledgers are
  identical.
- **The driver's setting removes the queue but not the back pressure**
  (40 → 30 → 25 ms), which is NVIDIA's own account of Ultra Low Latency Mode.
- **The model holds for other machines**: parametrized over six CPU/GPU pairs.
- **Frame Warp is outside the ledger and never claimed to ship**:
  `frameWarpShipping` is false on every step, the epilogue adds 0 ms, and its
  6 ms "aim age" is the model's arithmetic, served only on that step.
- **Claims are labelled**: any trace step or tour beat that quotes a
  percentage names NVIDIA; every level of the Frame Warp step states its
  status and the date of the reporting.
- **Geometry** (`tests/test_anatomy.py`): the click's path is one row, left to
  right, in ledger order; the render queue is the only region between the
  driver and the GPU and the thinnest on the row; the Reflex pacer is off the
  row, over the input buffer and wholly upstream of simulation; the GPU is the
  widest stage; the latency markers span simulation to GPU and stop short of
  the mouse and the display; Frame Warp hangs below the GPU, before scanout.

## Where research changed the brief

- **Reflex 2 / Frame Warp is not available.** NVIDIA announced it on January
  6, 2025 for THE FINALS and VALORANT, on GeForce RTX 50 Series first. A
  Hardware Busters report dated July 28, 2026 found no public release, no
  driver toggle and no shipping game, and NVIDIA's Reflex page still read
  "coming soon" when fetched for this twin. The twin therefore keeps Frame
  Warp out of the ledger, as an epilogue step, a dashed region and a catalog
  entry, each stating the status. Re-checked on November 27, 2026: NVIDIA's
  Reflex page still says "Frame Warp (coming soon!)", NVIDIA's developer page
  still says "Sign up to be notified when Frame Warp is available for general
  integration", the Streamline SDK (2.14.16, October 2026) documents no Frame
  Warp plugin in its Reflex guide, and searches found no report of a release
  newer than July 2026. Driver release notes were not read.
- **Back pressure is a separate line from the queue.** NVIDIA's 2020 post
  distinguishes the render queue from "CPU back pressure" and says the
  driver's Ultra Low Latency Mode can reduce the first but not the second. The
  twin keeps both counters and adds the driver-only mode row, which the brief
  did not ask for.
- **"Input sampled as late as possible" does not shorten the wait to be
  sampled.** The game samples once per frame in every mode and the frame
  period is unchanged, so an average click waits half a frame either way. What
  moves is the CPU's idle time: before the sample with Reflex, after it
  without. The trace and a test say so.
- **Frame Warp would not help the click in this trace.** A warp moves the
  camera; a shot being fired is game state. That is the twin's reading of
  NVIDIA's description, labelled as such. NVIDIA's announcement is consistent
  with it without stating it: Frame Warp reduces "latency for any actions that
  shift the in-game camera".

## What the verification pass changed (November 27, 2026)

No trace number, phase, cycle cost or tour step id changed. Every source was
re-read as raw page text or PDF text; details are in `VERIFICATION.md`.

- **The SDK documentation was read for the first time** (NVIDIA's Reflex SDK
  Integration Guide, document v1.6, and the Streamline Reflex guide, version
  2.14.16). It documents three things the twin had as its own model, and the
  copy now cites it: the sleep goes "at the start of the main / simulation
  thread's per-frame loop... before any mouse or keyboard input is gathered";
  the delay is moved, not removed ("you should never hit a stall in Present,
  since you are effectively moving that delay to this NvAPI_D3D_Sleep call");
  and the driver's Ultra mode is "Present-block based", "still works to
  minimize the OS command buffer queueing, but also still exerts backpressure
  on the application threads".
- **The frame-rate-cap entry is no longer only the twin's reasoning.** The
  unread "Expert Mode" section of the 2020 post makes the comparison itself:
  "this is like using a good in-game framerate limiter", and Reflex is "a
  'dynamic' framerate limiter".
- **A documented caution against the twin's own ledger, now in the copy.**
  NVIDIA says twice that real stages overlap: "simply adding them together
  won't produce a correct latency sum" (2020 post) and "it is not safe to
  assume that the sum of all regions' latency marker timings will provide an
  accurate Game->Render latency measurement" (SDK guide). The twin's ledger
  adds non-overlapping stages exactly; the overview, the markers region, the
  catalog and the closing trace step now say this is a simplification.
- **The frame rate is "not raised", and NVIDIA allows a small cost.** The
  SDK's QA checklist asks that Reflex "does not significantly impact FPS (more
  than 4%)". The model holds the rate exactly equal; the GPU region and the
  catalog say so.
- **Scanout belongs to display latency in NVIDIA's accounting** ("we include
  it in 'Display Latency'"), though the GPU does it. The map still draws it
  inside the PC box, and the region now states NVIDIA's grouping. NVIDIA's
  pipeline also has a composition stage the trace omits.
- **NVIDIA's own example queue is two frames deep** ("the CPU is allowed to
  run two frames ahead"); the twin's one-frame queue stays, labelled.
- **Latency markers**: the game marks simulation, render submission and
  Present; the driver supplies driver, OS render queue and GPU render times;
  the input-sample marker is deprecated. PC Latency Stats work on any vendor's
  GPU.
- **Frame generation** was researched as far as NVIDIA's SDK documents go:
  the Streamline DLSS Frame Generation guide says "It is required for
  sl.reflex to be integrated in the host application", and the Reflex guide's
  supported-configurations table lists a latency reduction when GPU-bound with
  frame generation on or off and none when CPU-bound.
- **GPU support** gains the documented minimum driver, 456.38.
- The signature tour step id is unchanged: `queue-deleted`.

## What is sourced, and what is not

- **NVIDIA's statements** (opened): the latency vocabulary (peripheral, game,
  render, PC, display and system latency); the render queue and CPU back
  pressure; "paces the CPU ... just in time ... effectively eliminating the
  render queue"; most effective when GPU bottlenecked; Low Latency Boost; the
  driver's Ultra Low Latency Mode and Reflex taking priority over it; support
  back to the GeForce GTX 900 Series; the latency markers' stage list; "up to
  33%" (2020) and "average 50%" (2025) reductions; over 100 games (January
  2025); Frame Warp's mechanism, "up to 75%", THE FINALS at 56 / 27 / 14 ms on
  an RTX 5070 at 4K, VALORANT under 3 ms on an RTX 5090, RTX 50 first; Reflex
  Analyzer.
- **Illustrative, all of it the twin's**: every stage time (mouse 1 ms, poll
  wait 0.5 ms, simulation 2, submission 2, driver 1, GPU 10, scanout 2,
  display 1.5), the CPU-bound machine (8 ms / 4 ms), the 240 Hz monitor, and
  therefore the 25 / 30 / 40 ms totals. They were not fitted to NVIDIA's
  figures.
- **The twin's own model and reading**: a render queue one frame deep with
  Reflex off (real depths vary by game and driver; NVIDIA's illustration uses
  two); the driver setting as exactly depth 0 (NVIDIA documents "minimize",
  not zero); Reflex's sleep landing exactly on the GPU's free time (NVIDIA
  documents a dynamically adapted sleep, which will not be exact); stages that
  never overlap (NVIDIA says they do); a frame rate exactly unchanged (NVIDIA
  allows up to 4%); and that Frame Warp does not help a click.
- **Unpublished, stood in for and labelled**: the cost of a Frame Warp pass
  (1 ms stand-in), from which the 6 ms modelled aim age follows. NVIDIA has
  published no such figure.
- **Not researched for this twin**: how much latency frame generation adds
  (left to `NvidiaDLSS/`; only the SDK's requirement and its configurations
  table were read), and V-Sync / G-SYNC behaviour at scanout (left to
  `NvidiaGSync/`). The catalog says so.

Sources, all read as raw text on November 27, 2026 (see `VERIFICATION.md` and
`sources.json`): NVIDIA's "Introducing NVIDIA Reflex" (September 1, 2020),
whole page including the "Expert Mode" section; the NVIDIA Developer blog post
on the Reflex SDK (September 1, 2020; the page now carries an "AI-Generated
Summary" block, which was not used); NVIDIA's Reflex 2 / Frame Warp
announcement (January 6, 2025); NVIDIA's Reflex technology page; NVIDIA's
developer Reflex page; NVIDIA's Reflex SDK Integration Guide (PDF, document
v1.6, file updated September 2026, text extracted with `mutool`); the
Streamline Reflex and DLSS Frame Generation programming guides (version
2.14.16); and Hardware Busters (July 28, 2026). Tom's Hardware (October 24,
2025) was opened only for its date and headline on the unofficial Frame Warp
demo. Still second-hand, through search results only: PC Games Hardware,
PurePC, ITC.ua, 3DNews and VideoCardz on the Frame Warp delay. Not opened:
GeForce driver release notes, and VALORANT / THE FINALS patch notes.

Reading levels: the anatomy overview, the intro and all 11 trace steps are
authored at all five levels; the tour intro and its 8 scripts at 1 / 3 / 5.
Tour signature step: `queue-deleted`, pinned to the `queue` trace step.

No NVIDIA product image, no logos, and (like the `DellThunderboltDock` template) no
schematic file in `frontend/public/`; the one photograph there is listed under
Photos.

Cross-references: `DellAlienwareOLED39/` (a panel that shortens the display
line), `DellAlienwareArea51/` and `DellAlienware/` (gaming PCs that are
GPU-bound whenever the settings ask it), and the sibling twins `NvidiaGSync/`
(the wait at scanout this trace assumes away) and `NvidiaDLSS/` (shortening
the GPU line Reflex cannot); the siblings are named, not depended on.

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
| `rtx5090-palit-card` | `ten-milliseconds-remain` | `gpu` | A GeForce RTX 5090 (a Palit GameRock card). Reflex is software in the game and the driver; this is an example of the graphics card the GPU stage of the pipeline is. (Commons file "Palit GeForce RTX 5090 Gamerock 20250530 HOF4166 RAW-Export.png") | PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia Reflex", "Nvidia Reflex Analyzer", "Nvidia LDAT" and "RTX 5090". Nothing shows Reflex or a latency analyzer; the photograph is of a graphics card, the GPU stage, and is captioned as that.

## Failure scenario: `cpu-bound`

`GET /api/click?scenario=cpu-bound` (listed by `GET /api/scenarios`, 404 for an
unknown id, `#scenario=cpu-bound` in the UI) plays the same click on the
engine's own CPU-bound machine (CPU 8 ms, GPU 4 ms). Nothing breaks; the
precondition is missing. No frame queues with Reflex on or off, the sleep is
0 ms, both ledgers sum to 21 ms and the saving is 0 ms, all from
`engine.ledger(**CPU_BOUND)`. The trace lives in `backend/app/scenarios.py`
(pure) and is tested in `backend/tests/test_scenarios.py`, which also pins the
GPU-bound trace to a digest at every reading level.

Documented: NVIDIA's Streamline Reflex guide lists no latency reduction when
CPU bound, and the Reflex 2 post says Reflex is most effective when GPU
bottlenecked. The twin's reading: the saving is exactly zero. NVIDIA's Low
Latency Boost (a slight CPU-bound gain) is not modelled.
