# DellPowerEdgeXE9680 — 8-GPU HGX server digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge XE9680** — Dell's flagship 8-GPU server, and the class of machine
xAI's Colossus supercluster was first built from (as reported: 8-GPU HGX
servers from Dell and Supermicro, 64 GPUs per liquid-cooled rack, ~1,500
racks, 100,000 GPUs built out in 122 days).

The one idea: **NVLink stops at the chassis wall.** Inside the box, an
NVSwitch complex on the HGX baseboard fuses the eight SXM GPUs into a single
NVLink domain — atomically, and never more than eight. Past the sheet metal,
every GPU gets its own dedicated 400 GbE NIC onto the data-center fabric.
The twin's two hero counters carry the whole architecture: `gpusInDomain`
snaps 0 → 8 at the fuse and never grows again, and `nicsUp` climbs to 8 —
one per GPU — because scale past the wall is the network's job. It is the
deliberate counterpoint to the `DellPowerEdgeXE9712/` twin, whose rack fuses
72 GPUs by moving the wall out to the rack itself.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ChassisView,AnatomyPage,
           CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8028 background, frontend :5201
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8028`. Trace endpoint is
  `GET /api/poweron` returning `PowerOnResponse` (chassis-twin style).

Key invariants (enforced in `backend/tests/`):

- **The fuse is atomic and the domain stops at eight** — `gpusInDomain` is
  0 through the whole bring-up, exactly 8 from the `fuse` phase on, and
  never more: joining the cluster fabric does not grow the NVLink domain.
- **One NIC per GPU** — eight `network` regions pair 1:1 with the eight
  `gpu` regions by id; `nicsUp` is 0 until the `fabric` phase and exactly 8
  after; the fuse precedes the fabric (NVLink inside, Ethernet beyond).
- **The host boots before any GPU** — a GPU server is still a server.
- **GPU init is the longest stage** (unique max `cycleCost`) — HBM training
  on eight modules, the in-box counterpart of the XE9712's cable training.
- **Fans run whenever GPUs draw power** — air is the coolant; cooling is a
  condition of staying up, not a phase of bring-up.
- **Geometry carries the lesson** — the GPU field out-draws every other
  region kind, and the NVSwitch strip sits strictly between the GPUs and
  the NICs.

Referenced by `CustomerSetup/xAI-Colossus/` as the sourced first-build
compute block. Cross-references: `DellPowerEdgeXE9712/` (the rack that moves
the wall), `DellPowerSwitchSN6000/` (the fabric on the far side of the
NICs), `DellIR7000/` (the loop the liquid-cooled XE9680L variant plugs
into), `DellIDRAC/` (the BMC that sequences the trace), and `GPU/` (what
one die does with a matmul).

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `hgx-b200-board`: An NVIDIA HGX B200 eight-GPU baseboard on a display table, outside any server: eight tall GPU heatsinks in two rows of four, with the NVLink switch chips under the low heatsinks in front. This is one of the baseboards the XE9680 is built around, not a photo of the Dell chassis. Credit: Pokiiri · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Nvidia_DGX-B200-HGX.jpg).

## What the wall costs an all-reduce (DCI-230)

`GET /api/allreduce?bytes=&servers=&nicsPerServer=&board=` and the card at the
foot of the Use cases page (linked from the fabric stop of the tour). For 1 GB
on H100 boards: 3.89 ms inside one server, 8.58 ms across 16 servers with one
400 GbE NIC per GPU, 41.39 ms if the eight GPUs shared one NIC. These are
bandwidth-only estimates and lower bounds (no latency, protocol overhead or
congestion), on one textbook schedule that a collective library need not
choose. With fewer NICs than GPUs the extra NVLink hop to the NIC-owning GPUs
is not charged. The arithmetic is in `backend/app/collective.py`; the two
bandwidths are `NVLINK_GBPS_BIDIR` and `NIC_GBITS` in `engine.py`, which the
copy formats, so the sentences and the numbers cannot drift. The power-on
trace is unchanged.

## Supplies against the draw (TI-122)

`backend/app/psu.py` holds `psu_ledger(live, watts_each, load)`, served as
`GET /api/psu` and drawn beside the power-on trace. Six 2,800 W supplies are not
N+N at this load: three give 8,400 W against the trace's 11,000 W.

- **Sourced:** 2,800 W and 3,200 W (US and Canada) Titanium supplies; 5+1 at
  full performance, or 3+3 with reduced performance (Technical Guide Rev. A07,
  read from a third-party mirror); GPU power brake at two or more failures in
  the PSU-redundant policy (service manual).
- **Illustrative:** the 11 kW draw. Dell's integration article says about
  11.5 kW for the H100 build, which four supplies (11,200 W) do not cover.
- **Estimate:** the non-GPU watts (11,000 less 8 x 700) and the 375 W per GPU
  that follows from it. Neither is a Dell setting.

## The chassis wall on the map (DCI-376)

With the trace's two counters passed in (`wall`), `ChassisView` draws four
things over the regions, none of which takes a click:

- a fence around the eight GPUs and the NVSwitch, dashed until
  `gpusInDomain` reaches 8 and solid after, with one pip per GPU on its top
  edge and the label "NVLink domain: N" in the gap between the GPU rows;
- one NVLink spoke from each GPU into the NVSwitch, lit with the fence;
- one rail from each GPU to its own NIC, lit as `nicsUp` counts up, broken
  where it would run through another block's label;
- two bars at the rear wall, and the same two under the map with their
  arithmetic, once a NIC is up.

The geometry is `frontend/src/wallGeometry.ts` (pure; `npm test` runs
`frontend/test/wallGeometry.test.ts` on a fixture saved from the anatomy and
the trace). Nothing new comes from the engine. The two rates are the engine's
`NVLINK_GBPS_BIDIR` (900 GB/s per GPU, both directions, H100 and H200 boards)
and `NIC_GBITS` (400 Gb/s line rate, one direction);
`backend/tests/test_wall_constants.py` fails if the frontend's copies or the
fixture drift.

Arithmetic: 400 Gb/s is 50 GB/s each way, 100 GB/s both ways, so one GPU has
900 / 100 = 9 times inside what it has out. Eight GPUs: 7,200 GB/s inside
against 800 GB/s out. A rail's stroke is a spoke's divided by that ratio. The
out figure is line rate: usable RDMA throughput is lower, and InfiniBand at
400 Gb/s differs again. A B200 board's 1,800 GB/s would make it 18 to 1; the
drawing shows the H100/H200 figure the trace's copy uses and says so.

Without `wall` (the anatomy, components and use-case pages) the map draws as
it did before.
