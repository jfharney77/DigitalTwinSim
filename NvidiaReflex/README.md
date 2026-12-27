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

**The default trace was rebuilt on December 5, 2026 (DCI-020).** Until then
the trace added its stage times and called the sum the click's latency:
25 ms. NVIDIA says its pipeline stages overlap, so that "simply adding them
together won't produce a correct latency sum". Every stage now has a start
and an end on one clock, three neighbouring pairs overlap, and click to
photons is the interval from the first start to the last end: **23.5 ms**
with Reflex on, 40 ms with it off. The sum of the stage times (25 ms) is
still shown, as the wrong answer beside the right one. The decision, its
source and the numbers that moved are in `trace_decision.json` and the last
section of `VERIFICATION.md`.

The one idea: **the render queue is deleted.** When the GPU is the bottleneck,
the CPU finishes each frame's work early. Finished frames wait in the render
queue, and the CPU, blocked behind a full queue, has already sampled the input
for the frame after, so every click is old before its frame starts to render.
Reflex has the game sleep before it samples input, sized so the CPU's work
lands just as the GPU comes free. The trace follows one mouse click to photons
on one clock, each stage with a start and an end, beside the same click with
Reflex off. The hero counter is `msWaitingInRenderQueue`,
which exists to be 0; `cfMsWaitingInRenderQueue` is the counterfactual.
"Deleted" is the twin's word. NVIDIA's launch post says "eliminating the GPU
render queue" and is exact about it elsewhere: "The Reflex SDK doesn't disable
it though, it just empties it." The map keeps the queue drawn, dashed and
never lit, for that reason, and the copy says so.

Nothing about the queue is authored. `engine.frame_timing(mode, cpu_ms,
gpu_ms, lead_ms)` runs a frame loop (CPU work, an optional queue, GPU work)
until it settles, in three modes, and the trace is built from two of its
timelines. `cpu_ms` is the clock time the CPU side spans (`cpu_span`), which
is less than the sum of its three stage times because they overlap.

| Mode | How it is modelled | Back pressure | Queue | Click to photons | Stage times added |
|---|---|---|---|---|---|
| `off` | CPU starts as soon as it can; one frame may wait in the queue | 6 ms | 10 ms | 40 ms | 41 ms |
| `driver-ultra` | queue depth 0; the game still samples early | 6 ms | 0 | 30 ms | 31 ms |
| `reflex` | sleep before the sample, sized so the frame arrives as the GPU frees | 0 | 0 | 23.5 ms | 25 ms |
| CPU-bound, `off` or `reflex` | GPU waits for the CPU, nothing queues | 0 | 0 | 19 ms both | 20.5 ms |

A third scenario, `#scenario=jitter`, lets the frame times wobble and shows
what a safety margin on the sleep costs in latency and in idle GPU
(`backend/app/jitter.py`; every input is an estimate). Under the map, a clock
strip draws the chosen setting and Reflex off as two lanes on one axis; pick
the setting in the "Same click, other settings" table.

## The display ceiling (`#scenario=refresh-ceiling`, TI-030)

A GPU fast enough to fill a 240 Hz G-SYNC display with V-SYNC on: CPU span
3 ms, GPU 3 ms. The frame loop is run with `max(gpu, period)` as the time
between frames being taken (`backend/app/ceiling.py`).

| Lane | Frames a second | Back pressure + queue | Click to photons |
|---|---|---|---|
| V-SYNC on, Reflex off | 240 | 1.17 + 4.17 ms | 18.42 ms |
| V-SYNC on, Reflex with its cap | 224 | 0 | 12.73 ms |
| V-SYNC off, Reflex on (tears) | 333.3 | 0 | 12.0 ms |

Unlike the default trace, Reflex lowers the frame rate here. The page also
carries a table for 144, 165, 240 and 360 Hz and links the G-SYNC twin's cap
lab. At 360 Hz this machine never fills the display, so the cap costs frames
and saves nothing.

- **Sourced** (NVIDIA's system latency guide, 2020): with G-SYNC, V-SYNC plus
  Reflex caps the frame rate below the refresh rate and prevents V-SYNC back
  pressure; running uncapped with Reflex is slightly lower in latency.
- **Estimate**: the cap itself, `r - r*r/3600` rounded (138, 157, 224, 324).
  It is a community formula; NVIDIA publishes none.
- **Illustrative and the twin's model**: every stage time, and one frame
  waiting for the display, placed ahead of the GPU. A deeper swap chain would
  make the saving larger.

## The monitor and the mouse (`GET /api/ledger`, DCI-339 and DCI-347)

The trace's scanout is a constant, `SCANOUT_MS = 2.0`, and its mouse reports
1,000 times a second. `GET /api/ledger?monitor=<id>&mouseRateHz=<n>` runs the
same `engine.ledger` with those two stages replaced and sets the result beside
the trace's 23.5 ms and 40 ms. The trace at `/api/click` is not changed: both
arguments are optional on `ledger()` and default to the constants, and with
no parameter `/api/ledger` reproduces the trace's figures exactly (tested).

**Scanout from the monitor's timing.** On a variable-refresh display the
panel waits for the frame, then draws it top to bottom at its top line rate,
whatever the frame rate. So:

```
scanout to mid-screen = (v_active / 2) x line time
line time             = 1 / (v_total x max refresh)
```

from `twinkit/displaytiming.py`, shared with `DellAlienware25`. All of these
are estimates from standard video timing (1920 x 1080, VESA reduced blanking
version 2; the HDMI row is the tightest fit under TMDS's 600 MHz):

| Monitor (`monitor=`) | V total | Line time | To mid-screen | Click to photons, Reflex on | Against the trace |
|---|---|---|---|---|---|
| the trace's constant (`constant`) | — | — | 2.000 ms | 23.5 ms | — |
| 144 Hz (`144`) | 1,157 | 6.00 µs | 3.241 ms | 24.74 ms | 1.24 ms later |
| 240 Hz (`240`) | 1,215 | 3.43 µs | 1.852 ms | 23.35 ms | 0.15 ms sooner |
| AW2525HM over HDMI, 255 Hz (`aw2525hm-hdmi`) | 1,176 | 3.33 µs | 1.801 ms | 23.30 ms | 0.20 ms sooner |
| AW2525HM over DisplayPort, 320 Hz (`aw2525hm-dp`) | 1,267 | 2.47 µs | 1.332 ms | 22.83 ms | 0.67 ms sooner |

The two savings side by side, both estimates: **going from a 144 Hz monitor
to a 320 Hz one takes 1.9 ms off this click; turning Reflex on takes 16.5 ms
off it.** Reflex saves the same 16.5 ms on every monitor, because the monitor
comes after the queue. The twin's 100 fps game never reaches any of these
refresh rates, and a test checks that scanout does not move with the frame
rate while the frame rate is under the monitor's ceiling.

The derived figure is the timing's floor. A monitor may scan below its top
line rate in variable-refresh mode or add processing delay; neither is
modelled, and none of this is a measurement. 255 Hz and 320 Hz are the rates
Dell lists for the AW2525HM by port (page read 2026-12-19); the 144 Hz and
240 Hz rows are no particular monitor.

**The mouse's report rate.** `mouseRateHz` (125 to 8,000, default 1,000)
replaces the 0.5 ms report wait with `twinkit.reportrate.avg_wait_ms(rate)`.
At 4,000 Hz the click is 0.375 ms sooner, the figure `DellAlienwareProMouse`
teaches. The mouse's own 1 ms stays illustrative.

In the UI the Monitor and Mouse report rate selects sit in Playback, the
panel under the map shows the recomputed ledger and the table above, and the
scanout box carries the chosen monitor's milliseconds. `#monitor=<id>` opens
the page with a monitor chosen. The hosted build has snapshots for the four
monitors and for 4,000 and 8,000 Hz (`frontend/static.json`).

Not done here: the default trace still uses 2 ms (the spec's option 1). The
honest default would be the derived 1.852 ms, which moves every figure after
the GPU by 0.148 ms and needs the trace's prose and goldens rewritten. Panel
response (`DISPLAY_MS`) is untouched; DCI-313 owns it.

## The model: intervals, not a sum

- Each stage has a duration and a span `(start, end)` in milliseconds since
  the click (`engine.ledger(...)["_spans"]`).
- Peripheral, the wait to be sampled, and simulation run one after another.
- Render submission starts `SIM_SUBMIT_OVERLAP_MS` (0.5) before simulation
  ends. The driver starts `SUBMIT_DRIVER_OVERLAP_MS` (0.5) before submission
  ends. So the CPU side spans `sim + submit + driver - 1.0` ms: 4 ms on the
  default machine, 7 ms on the CPU-bound one.
- The frame's first packets exist `DRIVER_GPU_LEAD_MS` (0.5) before the
  driver finishes, and a GPU that is free then starts on them. With Reflex on
  (and when CPU-bound) it is free; with Reflex off the frame is blocked and
  queued, and the GPU starts only when the wait is over.
- Scanout and the display follow the GPU with no overlap.
- `end_to_end(row)` is the last end less the first start. `stage_sum(row)` is
  the naive sum. `overlap_total(row)` is the difference: 1.5 ms with Reflex
  on, 1.0 ms with it off.

Sourced: that the stages overlap, where ("the majority of the overlap happens
in the core of PC Latency between simulation and the GPU render being
complete"), why (a frame is sent on in packets, which "allows each of the
stages to start working before the prior stage has finished"), that
simulation's end "may overlap in time with the render submission region", and
that the stages "do need to start and finish in left-to-right order". Not
sourced, and the twin's: every overlap amount. NVIDIA publishes none. Not
modelled: the overlap NVIDIA mentions between the CPU section and the render
queue when a queue exists, simulation of the next frame running alongside
rendering of this one, and composition.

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
  `/api/ledger` (the monitor and mouse what-if, above), `/api/anatomy`,
  `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (one click), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N`
  deep links.

Phase order: `idle → peripheral → sample → simulate → submit → driver → queue
→ render → scanout → photons → warp`. One step per phase.

| Step | Phase | What happens | Lasts (on / off) | Span with Reflex on | Span with Reflex off | Click age (on / off) |
|---|---|---|---|---|---|---|
| 0 | idle | GPU-bound game: CPU span 4 ms, GPU 10 ms, 100 fps, sleep 6 ms | — | — | — | 0 / 0 |
| 1 | peripheral | switch, mouse MCU, USB poll wait | 1.5 / 1.5 | 0 to 1.5 | 0 to 1.5 | 1.5 / 1.5 |
| 2 | sample | click waits half a frame to be sampled; Reflex sleeps here | 5 / 5 | 1.5 to 6.5 | 1.5 to 6.5 | 6.5 / 6.5 |
| 3 | simulate | game logic | 2 / 2 | 6.5 to 8.5 | 6.5 to 8.5 | 8.5 / 8.5 |
| 4 | submit | render submission, 0.5 ms alongside simulation | 2 / 2 | 8.0 to 10.0 | 8.0 to 10.0 | 10 / 10 |
| 5 | driver | driver builds command buffers, 0.5 ms alongside submission | 1 / 1 | 9.5 to 10.5 | 9.5 to 10.5 | 10.5 / 10.5 |
| 6 | queue | hand-off: no wait with Reflex; 6 blocked + 10 queued without | 0 / 16 | at 10.0 | 10.5 to 26.5 | 10.5 / 26.5 |
| 7 | render | GPU render (max dwell); 0.5 ms alongside the driver with Reflex | 10 / 10 | 10.0 to 20.0 | 26.5 to 36.5 | 20 / 36.5 |
| 8 | scanout | to mid-screen on a 240 Hz variable-refresh monitor; the trace keeps a rounded 2 ms, and `GET /api/ledger?monitor=` derives it from a monitor's timing (below) | 2 / 2 | 20.0 to 22.0 | 36.5 to 38.5 | 22 / 38.5 |
| 9 | photons | display processing and pixel response | 1.5 / 1.5 | 22.0 to 23.5 | 38.5 to 40.0 | 23.5 / 40 |
| 10 | warp | epilogue: Frame Warp, announced and not released | 0 / 0 | — | — | 23.5 / 40 |

The "Lasts" column adds to 25 ms (on) and 41 ms (off). Those are not the
latencies.

Key invariants (enforced in `backend/tests/`):

- **The click never waits in the render queue**: `msWaitingInRenderQueue` and
  `msBlockedByBackPressure` are 0 on every step.
- **The other half is tested too**: the same frame loop with Reflex off holds
  the frame for 10 ms in the queue after 5 ms of back pressure, and the
  counterfactual counters in the trace come from that model.
- **The render-queue region is never lit** by the trace; at the hand-off the
  driver and the GPU are.
- **Latency is an interval on one clock, not a sum of stage times**
  (`test_latency_is_an_interval_on_one_clock_not_a_sum_of_stage_times`):
  end to end is the last stage's end less the first stage's start, 23.5 ms
  and 40.0 ms; it equals the union of the stage intervals (no gap, nothing
  counted twice); and the naive sum (25.0 and 41.0 ms) overshoots it by
  exactly the overlap. No tolerance: every figure is a multiple of 0.5 ms.
- **The overlaps are the ones NVIDIA names and nowhere else**: submission
  with simulation, the driver with submission, GPU render with the driver
  when the GPU is free. Nothing overlaps at the mouse, the sample wait or the
  display.
- **Stages start and finish in left-to-right order**, NVIDIA's own
  constraint, in every mode on both machines.
- **The trace carries the naive sum beside the clock** (`stageSumMs`), and
  the click's age never exceeds it.
- **The two runs agree until the hand-off and differ only there**: by 16 ms
  at the hand-off (6 blocked, 10 queued) and by 16.5 ms from GPU render on,
  the extra half millisecond being the head start a free GPU takes.
- **The headline figures are the decided ones**
  (`tests/test_trace_decision.py` reads `trace_decision.json`).
- **The frame rate does not rise**: 100 fps in both runs and in all three
  GPU-bound mode rows.
- **GPU render is the unique longest stage** (`cycleCost` max) and Reflex
  leaves it alone: the honest cost is that the longest stage on the timeline is
  untouched.
- **The idle time is moved, not destroyed**: Reflex's sleep equals the
  counterfactual's back pressure (`g - c`, with `c` the CPU's 4 ms span:
  6 ms), and sits before the input sample.
- **The wait to be sampled is half a frame in both runs.**
- **Reflex saves nothing when CPU-bound**: the two CPU-bound timelines are
  identical.
- **The driver's setting removes the queue but not the back pressure**
  (40 → 30 → 23.5 ms), which is NVIDIA's own account of Ultra Low Latency Mode.
- **The model holds for other machines**: parametrized over six CPU/GPU pairs.
- **Frame Warp is outside the timeline and never claimed to ship**:
  `frameWarpShipping` is false on every step, the epilogue adds 0 ms, and its
  6 ms "aim age" is the model's arithmetic, served only on that step.
- **Claims are labelled**: any trace step or tour beat that quotes a
  percentage names NVIDIA; every level of the Frame Warp step states its
  status and the date of the reporting.
- **Geometry** (`tests/test_anatomy.py`): the click's path is one row, left to
  right, in stage order; the render queue is the only region between the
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
  Warp out of the timeline, as an epilogue step, a dashed region and a catalog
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
- **A documented caution against the twin's own ledger.**
  NVIDIA says twice that real stages overlap: "simply adding them together
  won't produce a correct latency sum" (2020 post) and "it is not safe to
  assume that the sum of all regions' latency marker timings will provide an
  accurate Game->Render latency measurement" (SDK guide). In November the
  copy was changed to call the twin's exact sum a simplification. On
  December 5, 2026 the trace itself was rebuilt to follow NVIDIA (see the
  top of this file).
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
  display 1.5), the three overlap amounts (0.5 ms each), the CPU-bound
  machine (stages of 4, 3 and 1 ms spanning 7 ms, against a 4 ms GPU), the
  240 Hz monitor, and therefore the 23.5 / 30 / 40 ms latencies. They were not
  fitted to NVIDIA's figures.
- **The twin's own model and reading**: a render queue one frame deep with
  Reflex off (real depths vary by game and driver; NVIDIA's illustration uses
  two); the driver setting as exactly depth 0 (NVIDIA documents "minimize",
  not zero); Reflex's sleep landing exactly on the GPU's free time (NVIDIA
  documents a dynamically adapted sleep, which will not be exact); how much
  the stages overlap (NVIDIA says they do and gives no amount); a frame rate
  exactly unchanged (NVIDIA allows up to 4%); and that Frame Warp does not
  help a click.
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
engine's own CPU-bound machine (CPU stages of 4, 3 and 1 ms that overlap and
span 7 ms; GPU 4 ms; about 143 fps). Nothing breaks; the precondition is
missing. No frame queues with Reflex on or off, the sleep is 0 ms, both
timelines end at 19 ms (the stage times add to 20.5) and the saving is 0 ms,
all from `engine.ledger(**CPU_BOUND)`. Before the December 5, 2026 rebuild
this scenario read 21 ms and 125 fps. The trace lives in `backend/app/scenarios.py`
(pure) and is tested in `backend/tests/test_scenarios.py`, which also pins the
GPU-bound trace to a digest at every reading level (re-pinned at the rebuild).

Documented: NVIDIA's Streamline Reflex guide lists no latency reduction when
CPU bound, and the Reflex 2 post says Reflex is most effective when GPU
bottlenecked. The twin's reading: the saving is exactly zero. NVIDIA's Low
Latency Boost (a slight CPU-bound gain) is not modelled.
