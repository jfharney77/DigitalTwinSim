# NvidiaReflex — click-to-photon digital twin

Same architecture as the other twins in this repo, applied to **NVIDIA
Reflex**: the low-latency technology a game integrates as an SDK, working with
the graphics driver, to shorten system latency (the time from a mouse click to
the pixels changing). The twin covers Reflex Low Latency mode (2020) and
reports Reflex 2 with Frame Warp at its researched status: announced in
January 2025 and not released in the latest reporting found (July 2026).

The one idea: **the render queue is deleted.** When the GPU is the bottleneck,
the CPU finishes each frame's work early. Finished frames wait in the render
queue, and the CPU, blocked behind a full queue, has already sampled the input
for the frame after, so every click is old before its frame starts to render.
Reflex has the game sleep before it samples input, sized so the CPU's work
lands just as the GPU comes free. The trace follows one mouse click to photons
as a millisecond ledger that sums exactly to end-to-end latency, beside the
same click with Reflex off. The hero counter is `msWaitingInRenderQueue`,
which exists to be 0; `cfMsWaitingInRenderQueue` is the counterfactual.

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
  entry, each stating the status. A search for anything newer (to November
  2026) found nothing; a release after July 2026 is not ruled out.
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
  NVIDIA's description, labelled as such.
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
  Reflex off (real depths vary by game and driver); the driver setting as
  depth 0; Reflex's sleep landing exactly on the GPU's free time (a real
  implementation predicts, and will not be exact); the frame-rate-cap entry's
  reasoning; and that Frame Warp does not help a click.
- **Unpublished, stood in for and labelled**: the cost of a Frame Warp pass
  (1 ms stand-in), from which the 6 ms modelled aim age follows. NVIDIA has
  published no such figure.
- **Not researched for this twin**: how Reflex interacts with frame
  generation (left to `NvidiaDLSS/`), and V-Sync / G-SYNC behaviour at scanout
  (left to `NvidiaGSync/`). The catalog says so.

Sources opened: NVIDIA's "Introducing NVIDIA Reflex" (September 2020; the
last quarter of the page, the "Expert Mode" section, was not read), the NVIDIA
Developer blog post on the Reflex SDK, NVIDIA's Reflex 2 / Frame Warp
announcement, NVIDIA's Reflex technology page, and Hardware Busters (July 28,
2026). Read second-hand, through search summaries only: PC Games Hardware,
PurePC, ITC.ua, Overclock3D, gaming-st.com and WCCFTech / DSOGaming on the
Frame Warp delay and the October 2025 unofficial demo. No source failed to
open. Not opened: the Reflex SDK documentation itself, and any driver release
notes after July 2026.

Reading levels: the anatomy overview, the intro and all 11 trace steps are
authored at all five levels; the tour intro and its 8 scripts at 1 / 3 / 5.
Tour signature step: `queue-deleted`, pinned to the `queue` trace step.

No product photos, no logos, and (like the `DellThunderboltDock` template) no
schematic file in `frontend/public/`.

Cross-references: `DellAlienwareOLED39/` (a panel that shortens the display
line), `DellAlienwareArea51/` and `DellAlienware/` (gaming PCs that are
GPU-bound whenever the settings ask it), and the sibling twins `NvidiaGSync/`
(the wait at scanout this trace assumes away) and `NvidiaDLSS/` (shortening
the GPU line Reflex cannot); the siblings are named, not depended on.
