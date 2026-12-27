# Dell PowerMax — inside the box

A digital-twin web app for the Dell PowerMax 2500/8500 mission-critical NVMe
storage array, following the same pattern as `GPU/`, `DellPowerEdgeR760/`, and
`DellPowerStore/`: a pure FastAPI engine that emits the bring-up sequence as
data, and a React/Vite frontend (Dell clean-design skin) that plays it back.

Written for a technically skilled reader who is new to the product: what's
inside a PowerMax **node pair** (two compute directors, cache, vault-to-flash,
and connectivity joined by a 100 Gb/s InfiniBand Dynamic Fabric) and its
**Dynamic Media Enclosure** (the NVMe drive shelf on the fabric), what happens
between connecting AC and serving I/O — there is no power button — what can be
configured into it, and what real deployments look like.

## Run

```bash
./DellPowerMax/scripts/start_all.sh    # backend :8005 (background) + frontend :5178 (foreground)
./DellPowerMax/scripts/stop_all.sh     # stop both
```

Backend tests: `cd DellPowerMax/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd DellPowerMax/frontend && npm run build`

Vite proxies `/api` → `http://localhost:8005`, so open http://localhost:5178.
Ports are offset from the GPU app (8000/5173), the R760 (8001/5174),
PowerStore (8002/5175), Alienware (8003/5176), and iDRAC (8004/5177) so all
apps can run at once. If :8005 is taken, run the backend elsewhere and point
Vite at it: `API_TARGET=http://localhost:8015 npm run dev`.

## Pages

- **Power-on** — play the AC-to-serving-I/O trace; engine regions light up per
  step (PSUs → SPS self-test → vault validate → both directors boot PowerMaxOS
  10 → InfiniBand fabric forms → DME NVMe discovery → Flexible RAID pool →
  data services → online). The **fabric** phase comes before drive discovery
  because the drives hang off the fabric, not off a director's bus.
- **Inside the engine** (`#anatomy`) — annotated top-down floorplan of one
  node pair plus its DME; hover/click for what each block does (drive
  enclosure, vault-to-flash, cache, the mirror-image Node A / Node B
  directors, the Dynamic Fabric).
- **Components & options** (`#components`) — the configuration menu: array
  family (2500/8500), node pairs, director CPUs (memory config), cache,
  drives, DME, Flexible RAID, Dynamic Fabric, front-end I/O modules, vault &
  standby power, PowerMaxOS 10 software, management, power & PDUs, cabinet &
  dispersion.
- **Use cases** (`#usecases`) — mainframe + open-systems consolidation,
  mission-critical database with zero-RPO SRDF/Metro, and a cyber-resiliency
  capacity tier with an isolated vault — each with a resolvable build sheet.

See `initial_spec.md` for architecture, data models, and invariants.

## The pair, drawn on the map

The power-on page's floorplan carries four layers over the regions (DCI-384),
all computed in `frontend/src/pairMarks.ts` from the anatomy and the trace the
page already has. There is no backend change.

- **The seam** between Node A and Node B, with a tick on each side for every lit
  part whose id ends `-a` or `-b`. A part lit without its partner gets a hollow
  orange tick. The legend's count is computed: the default trace lights both
  nodes alike on 13 of 13 powered steps. Node A is drawn above Node B, so the
  seam is horizontal and the shared fabric bus lies along it.
- **The vault path**, on `vault` steps only: a dashed arrow from each cache to
  its own node's vault flash. Dashed means a clean return. No scenario models a
  dirty return yet; `vaultArrows(..., dirty)` draws it solid when one does.
- **The mirror link**, from the first `services` step on: cache A, InfiniBand
  adapter A, the fabric bus, adapter B, cache B.
- **The drives**: as many pips as the enclosure's label states (48), lit from
  the first `drives` step on, and one line from the enclosure to the fabric bus.
  48 is this drawing's configuration, not an enclosure's capacity.

`ChassisView` takes the layers through an optional `overlay` prop and their
accessible name through `overlayDescription`; without them it draws as it
did. The tour and the anatomy page do not pass them. Tests: `npm test` in
`frontend/` (13 cases on `test/fixtures/pair.json`), and
`backend/tests/test_frontend_fixture.py` keeps that fixture equal to the engine.

## The vault battery

`#scenario=battery-aging` asks how much write cache the standby power supply
can still save as it ages and warms, with a replace-by table and the mirrored
pair's correlated failure chance. Every battery and flush constant is an
illustrative estimate; the derivation and what one Dell white paper (previous
generation, mirror copy) does state are in [`spec_sps.md`](spec_sps.md).

## SRDF/Metro failures

`#usecases/mission-critical-metro[/<failure>/<arbiter>]` shows which of two
arrays keeps serving after one failure (`link`, `preferred-site`,
`other-site`), decided by `bias` or `witness`. The state machine is
`backend/app/metro.py`, served by `GET /api/metro`. Only a preferred-site loss
under bias leaves both sides stopped.

- **Sourced** (H14556.7, a mirror copy): the bias side serves on link loss and
  its loss takes both sides down; with a witness the first lock request wins and
  the preferred side asks first; no available witness means bias.
- **Illustrative:** the write counts.
- **Not modelled:** two failures at once, the PowerMaxOS winner-selection
  criteria, timings, host multipathing and clustering, recovery.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
