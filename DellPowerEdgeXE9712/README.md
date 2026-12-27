# DellPowerEdgeXE9712 — rack-scale AI digital twin (tenth component)

A digital twin of the **Dell PowerEdge XE9712**, Dell's rack-scale AI system
built around **NVIDIA GB200 NVL72**: one integrated, liquid-cooled rack of
18 compute trays (36 Grace CPUs + 72 Blackwell GPUs) and 9 NVLink switch
trays that fuse every GPU into a single NVLink domain — software sees
something close to one giant GPU.

Same architecture as the repo's other twins: a pure-engine FastAPI
`backend/`, a React/Vite `frontend/` in the Dell clean-design skin, and
`scripts/` to run both.

## What it shows

- **Power-on** (`/`) — the rack's bring-up from dark to accepting jobs,
  with two beats no earlier twin has: **liquid before silicon** (the
  coolant loop must prime before any GPU may power on) and the **fuse**
  (the GPUs-in-domain counter sits at 0 through the whole bring-up, then
  snaps to 72 when the NVLink fabric fuses).
- **Inside the rack** (`/#anatomy`) — annotated front-of-rack elevation:
  power shelves and busbar, GB200 compute trays, mid-rack NVLink switch
  trays, the CDU and coolant manifolds.
- **Components & options** (`/#components`) — rack platform (GB200/GB300),
  trays, GPUs, Grace, the NVLink fabric, scale-out networking, PowerCool
  liquid cooling, power, management, external storage, software, delivery.
- **Use cases** (`/#usecases`) — foundation-model training (8 racks),
  real-time trillion-parameter inference (1 GB300 rack), and a sovereign
  AI factory.

## Failure scenario: coolant fault

`GET /api/poweron?scenario=coolant-fault` serves a second pure trace (15 steps)
beside the nominal one; `GET /api/scenarios` lists both with their sources.
On the power-on page it is the Scenario picker, and it deep-links as
`#scenario=coolant-fault`, composing with `&phase=<name>` or `&step=N`
(for example `#scenario=coolant-fault&phase=leak`). The guided tour always
plays the nominal trace.

Liquid before silicon, tested twice:

- **Before any GPU has power** (`flowfault → isolate → repair → reverify`):
  one tray branch reads low flow and its leak sensor is wet. That tray's
  GPUs get no power without verified flow. The modelled site runs the rack as
  one 72-GPU machine, so it holds every GPU off and does not bring up 68. That
  hold is a site policy and the prose says so: real hardware can boot 17 trays
  into a smaller partition. The tray is held off the busbar automatically; its
  branch seals when a technician unseats it: its quick disconnects close as
  they part, and this twin models no automatic per-tray liquid shut-off (the
  automatic one NVIDIA documents is rack-level, through the building
  management system). The technician reseats it,
  all 18 branches re-verify, and the nominal bring-up then replays unchanged,
  about ninety minutes late.
- **Under full load** (`leak → traydown → held`): a cold-plate leak sensor
  trips and the tray's BMC cuts its power on a timer rather than on a
  temperature reading, so rack power falls on that step and the hottest GPU
  never gets hotter. NVIDIA's fault table gives the BMC a shutdown timer and
  no duration; the one published figure nearby is a ten-minute going-down
  timeout for a large leak, so compressing the response into a single step is
  this twin's simplification, and the step's prose says so. The 72-GPU domain
  ends (72 → 0 with 68 GPUs still powered) and the rack waits for service.
  Re-forming a smaller partition from the survivors is a real fabric-manager
  capability and is not modelled.

**What the hold costs (DCI-374).** `backend/app/hold.py` (pure) and
`GET /api/hold` (`restart_min=`, `job_gpus=`, `whole_domain=`, `wait_min=`)
price the first fault's policy; the panel under the map in this scenario
draws it. With *G* = 72 GPUs, *T* the repair wait, *g* the GPUs the
survivors' job uses and *R* the time to move the job back to 72:

- hold loses *G · T*;
- running the survivors loses *(G − g) · T + G · R*;
- running wins when *R < (g / G) · T*.

*T* is read from the traces: the faulted bring-up is ready 5,530 s (92.2 min)
after the nominal one. *g* = 64 (a power of two that fits in the 68 survivors)
and *R* = 15 min are assumptions, shown as such and adjustable.

| Move back *R* | Hold | Survivors | Saving |
|---|---|---|---|
| 5 min | 110.6 GPU-h | 18.3 GPU-h | 92.3 GPU-h |
| 15 min | 110.6 GPU-h | 30.3 GPU-h | 80.3 GPU-h |
| 45 min | 110.6 GPU-h | 66.3 GPU-h | 44.3 GPU-h |
| 81.9 min | 110.6 GPU-h | 110.6 GPU-h | 0 (break-even, 64/72 of the wait) |

A job that needs the whole 72-GPU domain cannot run on 68, so for it the
survivors' option does not exist and the hold is forced; the panel has a
switch for that. A 15-minute move back pays only for waits over 16.9 minutes.
The same sum applies to the leak under load with the service wait in place of
*T*; the twin states no service wait, so it gives no figure. Everything here
is an estimate in idle GPU-hours: a second fault during the move, and what a
job loses by running smaller, are not counted. That a partition of chosen GPUs
can be formed is from NVIDIA's NMX-Controller gRPC API (CreatePartition takes
GPU UIDs or locations); it gives no time for it, and the twin does not
simulate it. No trace changed.

Invariants (`backend/tests/test_scenarios.py`): no GPU draws power without
verified flow on its branch (`gpusPowered <= 4 × branchesVerified`, both
scenarios); `gpusInDomain` is only ever 0 or 72; power drops before temperature
rises; faulted regions are never lit; the recovered bring-up equals the nominal
one except for the clock; and the nominal trace's numbers are pinned by a
SHA-256 over step, phase, label, regions, watts, domain count, clock and dwell,
so the happy path cannot drift unnoticed. The hash deliberately excludes the
leveled prose, which the reading-level tests own. `PowerOnState` grew four defaulted fields for this
(`failedRegions`, `branchesVerified`, `gpusPowered`, `gpuTempC`).

The behaviour follows NVIDIA's Mission Control leak-detection and
building-management-integration guides for GB200 NVL72 (tray BMC detects over
Redfish and runs a shutdown timer; rack-level leaks escalate to breakers and
valves), Dell's iDRAC default-action power-off leak events (whose recommended
action is to remove power and disconnect the hoses from the manifold), and
NVIDIA's IMEX guide for what a lost node does to a running job. The links ride in the scenario data. Timings, watts and
temperatures are illustrative. Read it with `DellIR7000/` (the same loop from
the plumbing side, whose verify phase is the check that fails here) and
`PhysicsCDU/` (what the CDU does when a branch closes or load falls away).

## Power shelves and feeds (TI-080)

`GET /api/feeds` (`backend/app/feeds.py`, pure) and a panel on the power-on page
work out what a lost supply, shelf or feed leaves of the shelves' output against
the trace's 120 kW. At 33 kW a shelf: 4 shelves carry the load, 4 survive a lost
supply (5,500 W), 5 a lost shelf, and 8 (four a feed) a lost feed; six split
three and three keep 99 kW, 82.5 % of the load. Query parameters: `shelves`,
`split_a`, `failure` (`none`, `supply`, `shelf`, `feed`), `load_watts`,
`shelf_watts`, `supplies_per_shelf`. `feed` loses the feed with more shelves.

- Sourced: 33 kW and six 5,500 W supplies a shelf (Dell spec sheet); eight
  shelves, N+N (NVIDIA DGX GB200 user guide); the supplies are N redundant
  inside a shelf, so 33 kW holds no spare (NVIDIA DGX SuperPOD reference
  architecture).
- Assumed: a shelf takes one feed; surviving shelves add ideally on one busbar.
  Dell's shelf count for the IR9048 build was not found, so eight is NVIDIA's.
- Illustrative: the 120 kW load. Not modelled: how the rack sheds load. The
  power-on trace is unchanged.

## The gate, drawn on the rack map (DCI-146)

The power-on map draws three layers from numbers every trace step already
carries (`branchesVerified`, `gpusPowered`, `gpusInDomain`, `failedRegions`).
No engine or wire change; `RackView` draws them only when it is handed a
trace step (`state`), so the anatomy, catalog and use-case maps are unchanged.

- **Branch ladder.** 18 rungs on the manifold, one per tray coolant branch.
  The four beside the drawn trays are full-size; the other 14 are a compact
  ladder at the foot of the manifold, labelled "14 trays not drawn" with the
  count verified. Hollow is not yet verified, filled is verified, red with a
  cross is faulted. Below 420 px wide the 14 collapse to one bar. The branch
  order (drawn trays first) is this drawing's, not Dell's or NVIDIA's numbering.
- **GPU pips.** Four per drawn tray, lit only when the tray is powered, with
  a stub from the tray to its rung.
- **Domain seal.** One bracket over both NVLink switch blocks: closed and
  reading "72 GPUs, one domain" at 72, open and reading "0 in the domain"
  otherwise. On the leak steps 12 of the 16 drawn pips stay lit under an
  open seal, which is "68 powered, 0 in the domain" drawn as space.

Layout is the pure helper `frontend/src/rackGlyphs.ts` (`branchRungs`,
`gpuPips`, `domainSeal`). It throws on a domain count other than 0 or 72 and
on a lit pip with no verified rung, so a future partial-domain trace fails
loudly instead of drawing half a seal. Tests: `cd frontend && npm test`
(`node --test`, `frontend/test/rackGlyphs.test.ts`), against
`frontend/test/fixtures/gate.json`, which
`backend/tests/test_frontend_fixture.py` keeps equal to the engine's output.

Coolant-fault scenario, steps 3, 6 and 12:

![Step 3: tray 3's branch fails verification, 17 rungs filled, no GPU lit](docs/gate-coolant-fault-step3.png)
![Step 6: all 18 branches verified, no GPU lit yet](docs/gate-coolant-fault-step6.png)
![Step 12: leak under load, 12 drawn GPUs lit, tray 3 dark, seal open at 0](docs/gate-coolant-fault-step12.png)

## Run

```
./DellPowerEdgeXE9712/scripts/start_all.sh   # backend :8008, frontend :5181
./DellPowerEdgeXE9712/scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

## Key invariants (backend/tests/)

- Engine purity (AST-checked): no FastAPI/IO/timers in `engine.py`; the
  playback clock lives in `App.tsx`.
- Phase order `off→power→coolant→trayboot→gpuinit→fabric→fused→ready`
  never regresses; the first `coolant` step precedes the first `trayboot`
  step (liquid before silicon).
- Power draw is monotonic to ~120 kW and its single biggest jump is GPU
  init; NVLink fabric training is the single longest stage (max
  `cycleCost`).
- `gpusInDomain` is 0 until the `fused` step and exactly 72 from then on —
  there is no partial domain; the fuse step lights every GPU region.
- Trays boot in lockstep (`-t1..-t4` suffix twins); four-tray symmetry in
  the anatomy; catalog/use-case ids resolve.

Counts, watts, and timings are illustrative, anchored to Dell's XE9712 and
NVIDIA's GB200 NVL72 product pages (see anatomy `sources`). The floorplan
draws 4 of 18 compute trays and 2 blocks for 9 switch trays — a stylized
mental model, not a rack-accurate drawing.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `gb200-board`: A bare NVIDIA GB200 board shown at COMPUTEX 2024, with the cold plates off: two Blackwell GPU packages beside one Grace CPU (labels added by the video's makers). Each XE9712 compute tray carries two of these; this is NVIDIA's board, not a photo of the Dell rack. Credit: 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:AI%E5%8A%A9%E6%89%8B%E8%83%BD%E5%B8%AE%E6%88%91%E8%B6%85%E9%A2%91%EF%BC%9FCOMPUTEX_NV%E5%B1%95%E5%8C%BA%E4%BD%93%E9%AA%8C_%28%E6%9E%81%E5%AE%A2%E6%B9%BEGeekerwan%29_07.png).
