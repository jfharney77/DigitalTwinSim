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
- **NVIDIA's "under 30 ms" is network latency, not click-to-pixel.** The
  NVIDIA blog and press release say network latency. The "about 30 ms
  click-to-pixel" figure comes from press coverage of the 360 fps mode and
  is labelled as reported. The trace's 42.5 ms is for a different mode (4K
  at 120 fps) and is not NVIDIA's.
- **The server is "RTX 5080-class", not an RTX 5080.** NVIDIA quotes a
  48 GB frame buffer, three times the retail card's 16 GB. The copy says so.
- **No zero-lateness claim.** The brief suggested `framesPastDeadline`
  computed; the model shows it cannot be 0 through a capacity drop, because
  the sender needs time to react. The counter is allowed to move and the
  adaptation is shown as bounding it, against an unbounded counterfactual.
- **Bitrate is not published.** NVIDIA publishes the connection speed it
  asks for per mode (45 Mbit/s for 4K at 120 fps). The stream's 42 Mbit/s
  is this twin's figure, chosen to sit under it.
- **Session limits moved.** A 100-hour monthly allowance now applies to
  Performance and Ultimate (NVIDIA FAQ); press reports it took effect for
  most members on January 1, 2026.
- **DLSS 5.** NVIDIA's membership page now mentions DLSS 5 streaming on RTX
  5080 rigs; the August 2025 announcement said DLSS 4. The twin mentions it
  once in the catalog and does not model it.

## Sourced, illustrative, unpublished

**Sourced to NVIDIA (pages opened):** connection speed per mode (15, 25,
35, 45, 55, 65 Mbit/s), less than 80 ms of network latency, Ethernet or
5 GHz Wi-Fi, per-device modes (system requirements page); Performance,
Ultimate and Day Pass, 5K at 120 fps and 360 fps on 50-series servers,
Install-to-Play, DLSS 5 on RTX 5080 rigs (memberships page); 100 hours a
month and 15-hour rollover, 1440p at 60 fps on Performance, basic rigs on
Free, 100 Mbit/s recommended for Cinematic Quality Streaming (FAQ); 62
teraflops, 48 GB frame buffer, AMD Zen 5, ConnectX-7, 4:4:4 chroma, AV1 and
AI sharpening, 360 fps at 1080p with network latency under 30 ms, Comcast
and Deutsche Telekom, NVMesh storage, 100 GB single-session storage and the
add-on prices, $19.99 and $9.99 a month (NVIDIA blog, August 2025).

**Read second-hand (search excerpts, not opened):** NVIDIA's investor press
release (sub-30 ms network latency for most players, L4S); press coverage
returned by search, Tom's Hardware and Beebom among it (about 30 ms
click-to-pixel in the 360 Hz mode, L4S by name); 9to5Google (the January 1, 2026 date); Neowin and
others (rollout complete, RTX 4080-class fallback); session lengths of one,
six and eight hours; Cinematic Quality Streaming's reported 60 fps limit.
Each is labelled "as reported" or "press coverage reports" where used.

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
game's store).

**Could not be opened:** `nvidia.com/en-us/geforce/news/geforce-now-blackwell-rtx-5080-upgrade/`
(HTTP 404; the blogs.nvidia.com post was used instead).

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
seconds. No product photos or logos ship, and there is no `public/`
directory (the template has none).
