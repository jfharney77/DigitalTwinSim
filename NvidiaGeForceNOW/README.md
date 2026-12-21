# NvidiaGeForceNOW — a cloud-gaming stream as a round-trip budget

A narrative digital twin of **NVIDIA GeForce NOW**, NVIDIA's cloud gaming
service: the game runs on a rig in an NVIDIA data center and reaches the
player as an encoded video stream, while input travels the other way. Same
architecture as the other twins in this repo: a pure-engine FastAPI backend,
a React/Vite frontend in the house clean-design skin, and a narrated tour.

```
NvidiaGeForceNOW/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaGeForceNOW/frontend/  src/{api,types,level}.ts, App.tsx, components/{LoopView,AnatomyPage,CatalogPage,UseCasePage,StreamControls,StreamCounters,LevelControl}.tsx, smoke.json
NvidiaGeForceNOW/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8108 background, frontend :5281
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8108` (override with `API_TARGET`).
- Trace endpoint: `GET /api/stream` → `StreamResponse` (`trace`, plus an
  `arithmetic` block with the counterfactuals). Pages: `/` (the stream),
  `#anatomy`, `#components`, `#usecases`, `#tour`.

## The one idea

**The round trip is the budget.** A frame rendered in the cloud has a
deadline, and a click has to travel all the way round a loop before the
player sees what it did: sampled and sent, across the uplink, simulated and
rendered, captured and encoded, across the downlink, decoded, displayed.
Those seven stages are a ledger in integer microseconds that sums exactly:
42,500 µs in this twin, of which the two network crossings are 23,500. The
network is the largest entry, the only one set by where the player is, and
the only one the stream has to adapt to.

It is carried three ways:

- **Hero counters.** `roundTripUs` is the exact sum of seven stage fields on
  every step. `framesPastDeadline` is counted by a first-in-first-out queue
  model, not asserted: 0 on a good path, 9 in the 12 frames before the
  stream reacts to a capacity drop, 38 in all once it has stepped down, and
  117 of 120 in the counterfactual where it does not. `gameDataOnDeviceGb`
  and `renderWattsAtDevice` are ledgered and exist to be 0.
- **Geometry.** The map is the loop: controls, uplink and the game's
  processor along the bottom; encoder, downlink, app and display along the
  top; the GPU between. The network is drawn twice, the downlink several
  times taller than the uplink, and the downlink is the largest region.
- **Tour.** The signature step `round-trip-is-the-budget` pins the trace's
  `photon` step, where the loop is closed and every region on it is lit.

Phases: `idle → connect → launch → input → render → encode → downlink →
decode → photon → steady → degrade → adapt → end` (13 steps, one per phase).

## Invariants (`backend/tests/`)

- `roundTripUs == inputUs + uplinkUs + renderUs + encodeUs + downlinkUs +
  decodeUs + displayUs` on every step, integers, no tolerance; `networkUs`
  is the two network stages.
- Following the click, each phase adds its own stage and changes no earlier
  one; the closed round trip is exactly 42,500 µs.
- The network spends more than half the budget and more than render, encode
  and decode together; the downlink is the largest stage and holds the
  unique longest `cycleCost`.
- The downlink is recomputed from its parts: one-way delay + frame bits ÷
  path capacity + queue wait.
- Counterfactuals come from the same function: a local gaming PC (the four
  streaming stages zeroed) is 13,000 µs, so streaming costs 29,500; at
  NVIDIA's 80 ms network limit the total is 102,500, and only the two
  network stages moved.
- Bit ledger: raw bits per second are width × height × fps × 24, recomputed
  per step; the compression ratio is raw ÷ bitrate (568.8 at 4K and
  42 Mbit/s; 331.8 at 1080p and 18).
- `framesPastDeadline` is recomputed by re-running the queue over the raw
  steps; the capacity drop is real (24 < 42 Mbit/s); the nine late frames
  are also derived by hand in the test; the delay is all in the downlink.
- Adapting changes resolution and bitrate and keeps the frame rate; it
  drains the queue (backlog 0, round trip 43,250 µs) and a further second
  loses nothing. Not adapting never drains: the backlog doubles in the
  second second.
- Lateness only ever rises in `degrade` and `adapt`, and the trace ends
  with it above zero: the cost is shown.
- `gameDataOnDeviceGb == 0` and `renderWattsAtDevice == 0` on every step,
  while the cloud columns demonstrably move (148 GB, 487 W); an unrouted
  placement or a load on a device-side region would move the device
  counters (both tested).
- The dashed GPU outline is never lit, in the trace or the tour.
- `test_anatomy.py`: the network is between the two sides; the round trip
  is drawn as a loop; the downlink is at least three times the uplink's
  height, the same width, and the largest region; the data-center network
  spans the rig's full height; NVIDIA's claims and gaps are labelled.
- The shared trace, determinism, purity, leveling and tour invariants from
  `twinkit.testing`.

## Where research changed the brief

- **"The network mostly spends the budget" is true only for the assumed
  connection.** NVIDIA publishes no stage breakdown. With an assumed 20 ms
  of network latency (inside NVIDIA's "under 30 ms for most players"), the
  network is 55% of this twin's ledger; the twin states the split is
  illustrative and tests the claim against its own numbers.
- **NVIDIA makes two separate 30 ms claims.** Its August 18, 2025 press
  release says the 360 fps mode at 1080p with Reflex has "click-to-pixel
  response times as low as 30 milliseconds", and that "the majority of
  gamers in GeForce NOW-supported regions will see sub-30-millisecond
  network latency". An earlier version of this twin attributed the
  click-to-pixel figure to press coverage only; the November 2026
  verification pass found it in NVIDIA's own release. The trace's 42.5 ms is
  for a different mode (4K at 120 fps) and is not NVIDIA's.
- **The server is "RTX 5080-class", not an RTX 5080.** NVIDIA quotes a
  48 GB frame buffer, three times the retail card's 16 GB. The copy says so.
- **No zero-lateness claim.** The brief suggested `framesPastDeadline`
  computed; the model shows it cannot be 0 through a capacity drop, because
  the sender needs time to react. The counter is allowed to move and the
  adaptation is shown as bounding it, against an unbounded counterfactual.
- **Bitrate is not published.** NVIDIA publishes the connection speed it
  asks for per mode (45 Mbit/s for 4K at 120 fps). The stream's 42 Mbit/s
  is this twin's figure, chosen to sit under it.
- **Session limits moved.** A 100-hour monthly allowance applies to
  Performance and Ultimate (NVIDIA FAQ and November 2024 blog). NVIDIA's
  statement, quoted by 9to5Google, kept existing members unlimited until
  their first billing date on or after January 1, 2026; NVIDIA's FAQ today
  says January 15, 2026 for grandfathered members.
- **DLSS 5.** NVIDIA's membership page and FAQ say DLSS 5 is available to
  Ultimate members streaming from RTX 5080 rigs (wording checked in the raw
  page on 2026-11-27); the August 2025 announcement said DLSS 4. The twin
  mentions it once in the catalog and does not model it.
- **The fallback rig is NVIDIA's "next available rig type".** NVIDIA's
  membership terms say so; they do not name it. Calling it RTX 4080-class
  (the previous Ultimate rig, per Tom's Hardware) is this twin's reading.
  No source read says "RTX 4080 fallback" in those words.

## Sourced, illustrative, unpublished

**Sourced to NVIDIA (pages read as raw text, 2026-11-27; see
`VERIFICATION.md`):** connection speed per mode (15, 25, 35, 45, 55, 65
Mbit/s), less than 80 ms of network latency, Ethernet or 5 GHz Wi-Fi,
per-device modes (system requirements page); Performance, Ultimate and Day
Pass, 5K at 120 fps and 360 fps on 50-series servers, Install-to-Play,
DLSS 5 on RTX 5080 rigs, 90 fps on Steam Deck (premium memberships page);
100 hours a month and 15-hour rollover, 1440p at 60 fps on Performance,
basic rigs on Free, RTX 5080 rigs for most games based on availability,
100 Mbit/s recommended for Cinematic Quality Streaming (FAQ); the next
available rig type when a plan's rig is not available (membership terms);
62 teraflops, 48 GB frame buffer, AMD Zen 5, ConnectX-7, 4:4:4 chroma, AV1
and AI sharpening, 360 fps at 1080p with network latency under 30 ms,
Comcast and Deutsche Telekom, NVMesh storage, 100 GB single-session storage
and the add-on prices, $19.99 and $9.99 a month (NVIDIA blog, August 2025);
click-to-pixel as low as 30 ms, sub-30 ms network latency for the majority
of gamers in supported regions, BT Group's planned L4S trial (NVIDIA press
release, August 18, 2025); $2.99 and $5.99 for 15 extra hours (NVIDIA blog,
November 2024).

**From press, read as raw text and labelled as press where used:** 9to5Google
(the January 1, 2026 date, quoting NVIDIA; one-hour free sessions); PCGamesN
(six-hour and eight-hour sessions); Wccftech hands-on (the Cinematic setting
allows up to 60 fps); Tom's Hardware (the previous rig as RTX 4080-class;
Comcast, Deutsche Telekom and BT Group as L4S partners); Neowin, from the
Internet Archive copy (rollout complete on November 20, 2025, not every
game on the new servers); Beebom (repeats NVIDIA's 30 ms figure).

**Still not read:** NVIDIA's membership plan table (rendered by script; it
would carry the session lengths and today's prices, so the prices here are
those of the August 2025 announcement); NVIDIA's knowledge-base articles
(`nvidia.custhelp.com`, HTTP 403).

**Illustrative (this twin's stand-ins):** the whole stage split (1, 10, 7,
3, 13.5, 3, 5 ms); the 20 ms of network latency; stream bitrates of 42, 18
and 6 Mbit/s; path capacities of 100 and 24 Mbit/s; the 16 ms of slack and
the 12-frame reaction window; the 148 GB install; every watt (487 W playing,
72 W idle); 24 bits per pixel as the raw baseline.

**Unpublished by NVIDIA, and stated as such:** stage-by-stage latency, the
stream's bitrate, power per session, how many sessions share a server, the
basic rig's hardware, and the adaptation rules.

**The twin's own reading:** the FIFO queue as the model of late frames; the
step down from 4K to 1080p at an unchanged 120 fps; charging the encoder's
power to the GPU; routing saves to the cloud column (they sync through the
game's store); naming the fallback rig RTX 4080-class.

**Could not be opened:** `nvidia.com/en-us/geforce/news/geforce-now-blackwell-rtx-5080-upgrade/`
(HTTP 404 again on 2026-11-27; the blogs.nvidia.com post and the press
release were used instead). `investor.nvidia.com`'s copy of the press
release returns 403; the same release was read at `nvidianews.nvidia.com`.

## When it goes wrong: `path-collapses`

`GET /api/stream?scenario=path-collapses` (listed by `GET /api/scenarios`,
`#scenario=path-collapses` in the UI, 404 for an unknown id) is the trace
beside the happy path. The path falls to 8 Mbit/s, under the stream's lowest
rung of 1280 x 720 at 60 fps and 12 Mbit/s, so adaptation runs out. The
sender then drops every frame that would be late. The first ten steps are
the happy path's; the trace then runs `degrade` (the collapse: 11 of 12
frames late, 425 ms of queue, a 507.75 ms round trip), `adapt` (the floor:
54 produced, 19 sent, 35 dropped), `starve` (one frame in three dropped,
every second) and `end`.

Held by `backend/tests/test_scenarios.py`: the happy path is byte-identical
to a digest taken before the engine was edited; the seven stages sum to the
round trip on every step; frames sent (192) plus frames dropped (55) equal
the 247 produced; no frame sent at the floor is late; both device counters
stay at zero. `framesDropped` is the one added field and is zero on every
step of the happy path.

Documented: NVIDIA's system requirements ask for at least 15 Mbit/s for 720p
at 60 fps, the lowest mode listed. This twin's reading: the 12 Mbit/s rung,
the 8 Mbit/s path, the 12-frame reaction window, and the rule that a frame
which would be late is dropped at the sender. NVIDIA does not publish its
adaptation rules or what the service does below its minimum, and the UI copy
says so on the scenario's own steps.

## Side by side: a local gaming PC

`#compare` draws the stream's map beside the machine it replaces
(`backend/app/counterfactual.py`, `GET /api/counterfactual`): the dashed GPU
outline on the device becomes a real GPU, and the network and the rented rig
become dashed. Both panes follow the one cursor. The local PC's round trip
(13 ms) is `engine.local_ledger`, the same stage times with the four
streaming stages removed. The "game data on the device" hero counter carries
the local PC's figure beside its own zero, read from `gameDataInCloudGb`.

## The click's lap: the ledger drawn round the map

`LoopView` draws the millisecond ledger as a ring round the map (DCI-136).
One lap is the closed round trip at the `photon` step (42,500 µs,
`ringScale(trace)`), fixed for the whole trace. Each stage is an arc whose
length in laps is its microseconds over that scale, on the side of the map
where the stage happens, so the ring fills as the click travels and closes at
`photon`. A longer round trip runs on to an outer lap: `degrade` (128,583 µs)
is 3.03 laps and `adapt` (43,250 µs) overruns the first lap by 750 µs. Past
four laps the rest is printed as a number (the `path-collapses` scenario's
507,751 µs).

- The wait in the queue (`queueDelayUs`) is hatched at the end of the
  downlink's arc. A tick marks `arithmetic.slackUs` (16 ms) from the start of
  the wait; the part of the wait past the tick is drawn in the warning colour.
- The dot is where the click is. It is the only part that moves between
  steps, and it does not under `prefers-reduced-motion`.
- The late frames are counted inside the display: one bar per frame in
  `framesPastDeadline` up to 40, and "9 late of 133 sent".
- In `#compare` the local PC's ring is drawn on the stream's scale from
  `arithmetic.localLedgerUs` (the engine's `local_ledger()`, an additive
  field): 13,000 / 42,500 = 31% of a lap.

The ring adds no number. Every length is a trace field over a trace field, and
the caption keeps the "stage split illustrative" wording, because NVIDIA
publishes no stage breakdown. The arithmetic and geometry are in
`frontend/src/ringArcs.ts` (pure), tested by `npm test`
(`frontend/test/ringArcs.test.ts`, `node --test`) on
`frontend/test/fixtures/trace.json`, which
`backend/tests/test_frontend_fixture.py` keeps equal to the engine's output.
The trace is unchanged; the `/api/stream` golden digests moved only in their
`arithmetic` key.

## The jitter buffer sized from the path (DCI-140)

`backend/app/jitter.py` (pure) adds arrival jitter, which the trace leaves at
zero. A frame with queue wait q is late when q plus an exponential jitter of
mean m passes the slack s: P = exp(−(s − q)/m). The slack for one late frame
in a thousand is m · ln 1000, rounded up to whole frames.

| Mean jitter | Late at today's 16 ms | Slack for 1 in 1,000 | 120 fps | 360 fps |
|---|---|---|---|---|
| 1 ms | one every 20.6 h | 6.9 ms | 1 (8.3 ms) | 3 (8.3 ms) |
| 2 ms | one every 24.8 s | 13.8 ms | 2 (16.7 ms) | 5 (13.9 ms) |
| 4 ms | 2.2 a second | 27.6 ms | 4 (33.3 ms) | 10 (27.8 ms) |
| 6 ms | 8.3 a second | 41.4 ms | 5 (41.7 ms) | 15 (41.7 ms) |

- `GET /api/jitter?path=none|wired|wifi-busy` serves the table, each path's
  buffer, the degrade window's jitter terms, the adaptive estimator on a
  seeded series, and the happy path run with that path's buffer
  (`#path=wifi-busy` in the UI, a picker under Playback). `/api/stream` is
  unchanged, and `path=none` is the same trace with three zero fields added
  (`jitterMeanUs`, `jitterBufferUs`, `expectedLateFrames`).
- With a path, the buffer replaces the 16 ms slack in the queue model, and its
  excess over 16 ms is added to the display stage, because the buffer sits
  before the display. Busy Wi-Fi closes the round trip at 42,500 + 25,667 =
  68,167 µs; wired at 43,167 µs.
- In the degrade window at today's 16 ms, jitter adds 0.182 expected late
  frames at 2 ms and 0.824 at 6 ms to the queue's 9. In the path trace the
  bigger buffer also absorbs queueing: busy Wi-Fi has 5 queue-late frames in
  `degrade` (not 9) and 21 in all (not 38), plus 4.36 expected from jitter.
- The adaptive buffer is an exponentially weighted mean of the arrival excess
  (gain 1/64) that grows the buffer at once and shrinks it one frame at a time
  after a one-second hold. On the seeded series (2 ms, then 6 ms) it reaches
  five frames about half a second after the step, peaks at seven, and comes
  back to six. A larger gain overshoots further (1/16 reaches nine).
- **Estimates, all of them:** the mean jitter per path (2 ms wired, 6 ms busy
  Wi-Fi), the late-frame target, the exponential tail, the lognormal σ = 1
  comparison (which needs about twice the exponential's slack: the
  exponential is the optimistic case), the estimator's gain and hold. NVIDIA
  publishes no jitter figure and no buffer size; no source was read for this
  section.
- The tour gained a beat at the `steady` step, `ping-is-the-mean`: "Ping is
  the mean, the buffer pays for the tail".

## Rate control on a path that changes (DCI-308)

`backend/app/ratecontrol.py` (pure) is the controller the trace implies. The
trace reacts to its capacity drop by a script (twelve frames at 42 Mbit/s,
then 18, and it never comes back); the controller detects the drop from the
reported queue wait, backs off to a share of the measured delivery rate, and
climbs back in steps bounded so that a step that turns out too large is
caught before any frame is late. Derivations, the proof of the step bound and
the table of differences from the catalog spec are in
[`spec_ratecontrol.md`](spec_ratecontrol.md).

| On the trace's drop, 42 onto 24 Mbit/s | Late frames |
|---|---|
| Trace today: react after 12 frames | 38 |
| Detect over 8 ms, 20 ms lag, back off to 75% | 10 |
| Back off to 90% / 60% | 21 / 7 |
| Detect over 16 ms | 14 |

- `GET /api/ratecontrol` serves the tables, the frontier and the ladder for
  the default settings. `/api/stream`, the trace and its 9 and 38 are
  unchanged. The panel under the map draws the ladder (bitrate against what
  the path carries, late frames marked) and reruns it for the reader's
  settings in `frontend/src/ratecontrol.ts`; `#rate=<policy>,<threshold
  ms>,<back-off %>,<lag ms>` links a setting (`#rate=jump-250ms,8,75,20`).
- The step bound is (slack − threshold) / ((lag + 2) frames): 24% at an 8 ms
  threshold and a 20 ms lag. The catalog spec's bound, (slack − threshold) /
  lag, is 40% and makes 773 late frames over the 1,752-run sweep where the
  bound here makes none. The climb takes 0.7 of the bound; at an 8 ms threshold
  the proved margin is 0.725 at the worst lag. At a 12 ms threshold and a lag
  of 30 or 40 ms the proved margin is under 0.7, the climb does make late
  frames, and the panel says so.
- On a path that stays at 24 Mbit/s the bounded climb averages 22.0 Mbit/s
  with no late frame (holding gives 18.0); a plain 1.4 ladder makes 168 to 384
  in ten seconds and jumping straight back to 42 Mbit/s makes 340 to 748.
- Three implementations agree: the backend's, `tools/geforce_now_rate_tables.py`
  (shares no code; `python3 tools/geforce_now_rate_tables.py` prints every
  table) and the page's. `tests/test_ratecontrol_tool.py` compares the first
  two rate for rate with jitter on; `frontend/test/ratecontrol.test.ts` holds
  the third to 216 saved runs.
- **Estimates and choices, all of them:** the 20 ms feedback lag, the 2 ms
  jitter (a Gaussian σ here; `jitter.py` reads the same 2 ms as an
  exponential mean, and on that reading one report over 8 ms fires twice a
  second, which the panel shows beside the Gaussian figure), the threshold,
  the back-off, the dwell, the quiet level, the margin, the two-state path
  and the weight in the probing comparison. The capacities, bitrates and
  slack are the trace's illustrative figures. NVIDIA does not describe
  GeForce NOW's rate control and nothing here is attributed to it. The one
  source read is the IETF draft of Google Congestion Control, for scale only.
- Not built: a filter that needs several reports in a row, memory of the last
  measured capacity (the climb saws between 18 and 28.6 Mbit/s on a steady 24
  Mbit/s path), resolution and frame-rate changes, and a tour beat.

## The month's data against a cap (TI-073)

`backend/app/datacap.py` (pure) turns each stream rung into gigabytes:
`bitrate * 3600 / 8 / 1e9` an hour, times the hours played.

| Rung | Bitrate (illustrative) | GB an hour | 100 hours |
|---|---|---|---|
| 4K at 120 fps | 42 Mbit/s | 18.9 | 1,890 GB |
| 1080p at 120 fps | 18 Mbit/s | 8.1 | 810 GB |
| 720p at 60 fps | 12 Mbit/s | 5.4 | 540 GB |

- `GET /api/datacap?hours=100&capGb=1200&otherGb=0&level=` serves the rows,
  the best rung that fits the cap (`binding`, null if none does) and the
  hour each rung reaches it. 4K on a 1,200 GB cap runs out after 63.49 hours.
- The panel under the telemetry on the stream page has hours and cap sliders
  and an other-household-use input. It fetches the default answer and
  recomputes in the browser (`frontend/src/datacap.ts`), so the sliders also
  work on the hosted site. `GET /api/stream` is unchanged.
- **NVIDIA's:** the 45 Mbit/s connection for 4K at 120 fps (20.25 GB an hour
  if the stream used all of it) and 15 Mbit/s for 720p at 60 fps; 100 hours a
  month with up to 15 rolled over (FAQ; both pages re-read with a fetch tool
  on 2026-12-12. The memberships page's readable text did not mention the
  allowance).
- **Estimates:** the three bitrates. A real encoder's rate varies with the
  game. The 1,200 GB cap is only a default input and names no provider.

## Cross-references

- `DellProPrecision7R1/` and `DellThinClient/` — the same bargain (only
  pixels and input cross the link) with a looser deadline. This twin takes
  their two zero ledgers and adds the millisecond budget they leave out.
- `DellXPS14/` — the kind of device that decodes the stream: media work on
  low-power cores, no gaming GPU.
- `NvidiaReflex/` — the render stage of this ledger on its own.
- `NvidiaGeForceRTX5090/` — the opposite choice: the GPU in the room.

The last two are parallel siblings, named in the copy and not depended on.

## Reading levels and tour

The anatomy overview, the stream intro and all 13 trace steps are authored
at all five levels; the tour intro and the nine tour scripts at 1, 3 and 5.
`leveling.py` is byte-identical to the shared mechanism. The tour runs 266
seconds. No NVIDIA product image or logo ships; the one photograph in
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
| `shield-tv-2017` | `the-click-leaves` | `app` | An NVIDIA SHIELD TV (2017) and its remote: one of the devices the GeForce NOW app runs on. A box this size decodes video and sends input; the graphics card is in a data centre. (Commons file "NVIDIA SHIELD TV 2017 with controller.jpg") | Premeditated · CC BY-SA 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "GeForce Now", "Nvidia Shield", "Nvidia RTX Blade", "Nvidia server rack" and the categories "Shield TV" and "Nvidia GRID". No photograph of a GeForce NOW server was found; the photograph is of a client device and is captioned as that.
