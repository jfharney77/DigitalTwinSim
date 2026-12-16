# DellPowerEdgeXE8812 — fanless Vera Rubin NVL4 rack digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge XE8812**: a fanless, 100% direct liquid-cooled HPC and AI platform
built on **NVIDIA Vera Rubin NVL4** (four Rubin GPUs and two Vera CPUs per
board), up to 144 GPUs per rack in Dell's PowerRack 9100, with more than
300 kW of rack power supported. Dell announced it on June 22, 2026 and says
it will be globally available in early 2027, so **it is announced, not
shipping**, and this twin models the design. NERSC's Doudna supercomputer
at Lawrence Berkeley National Laboratory is being built on it, with NVIDIA
Quantum-X800 InfiniBand.

The one idea: **no fans at all.** Every watt the electronics dissipate
leaves in liquid, so `airWatts` exists to be 0 on every step and the heat
identity `liquidWatts == itWatts` holds exactly, with no tolerance: the
`DellIR7000/` twin's heat balance with the air term deleted. The secondary
lesson is the deliberately small NVLink domain: each board fuses four GPUs
(NVL4) and stops, and the 36 domains in a rack join over the scale-out
fabric by design, the opposite bet from `DellPowerEdgeXE9712/`'s NVL72.

```
backend/   app/{models,anatomy,engine,scenarios,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{RackView,AnatomyPage,
           CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8051 background, frontend :5224
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8051` (override with
  `API_TARGET=...`). Trace endpoint is `GET /api/poweron` returning
  `PowerOnResponse`. Pages: `/` (bring-up), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` and
  `#step=N` deep links.

Phases: `off → fill → verify → power → boot → gpuinit → fuse → fabric →
load → steady`. Hero counters on every `PowerOnState`: `itWatts`,
`liquidWatts`, `airWatts` (0), `fansInstalled` (0), `flowLpm`,
`coolantRiseC`, `gpusInDomain` (0 or 4), `domainsFused` (0 or 36),
`fabricUp`.

Key invariants (enforced in `backend/tests/`):

- **No watt ever leaves in air** — `airWatts == 0` and `fansInstalled == 0`
  on every step.
- **Liquid heat equals IT load exactly** — `liquidWatts == itWatts` on every
  step, no tolerance. The engine routes each component's heat by where it
  sits (`heat_ledger`), and a component with no branch under it would land
  in air; the test checks both halves.
- **Flow comes strictly before the first watt** — coolant flows on a step
  where the load is still zero, every loaded step has flow, and flow never
  falls; the plant and every branch are lit whenever anything draws power.
- **Every branch is verified before any board draws power**, and that
  per-branch leak and flow check is the unique longest stage (max
  `cycleCost`): the honest cost of having no fallback cooling path.
- **The domain is atomic and stops at four** — `gpusInDomain` is 0 before
  the `fuse` phase and exactly 4 after; `domainsFused` goes 0 → 36; the
  fabric follows the fuse and does not grow a domain.
- **The coolant rise carries the heat** — `coolantRiseC` is Q = ṁ·cp·ΔT at
  fixed design flow, ~10 °C at ~300 kW (PG25-class coolant; properties from
  the shared table, see Coolant properties).
- **Geometry carries the lesson** — no region of any fan or air kind exists
  (the model cannot express one); every GPU, CPU and NIC sits directly on
  exactly one cold-plate branch; every branch runs manifold to manifold;
  each board's NVLink strip spans exactly its own four GPUs and stops short
  of the CPUs and SuperNICs.
- **The tour's signature step `every-watt-in-liquid`** pins the trace step
  labelled "Full load — every watt leaves in liquid".

What is sourced and what is not:

- Sourced (Dell): up to 144 GPUs per rack; PowerRack 9100, ORv3-style;
  more than 300 kW per rack; fanless, 100% direct liquid-cooled CPUs and
  GPUs; CPU cores 144 → 176; 50% more memory per socket and GPU memory;
  availability early 2027; Doudna with Quantum-X800 InfiniBand.
- Sourced (NVIDIA): Vera 88 cores; Rubin up to 288 GB HBM4; NVLink-C2C
  1.8 TB/s; ConnectX-9 and 1.6 Tb/s per Rubin GPU (platform figure).
- Inferred: four Rubin + two Vera per NVL4 board (Supermicro's NVL4
  scalable unit: 288 nodes, 1,152 GPUs, 576 CPUs; consistent with Dell's
  176 cores = 2 × 88); 36 boards per rack (144 ÷ 4).
- Not published, so not invented: boards per tray, NICs per board, NVL4
  board link topology, in-rack vs in-row CDU, sensor layout, power-shelf
  cooling. The heat ledger counts the load delivered to the trays.
- Illustrative: every wattage, flow, temperature and timing in the trace.

Sources:

- Dell press release, June 22, 2026 — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~06~the-dell-ai-factory-with-nvidia-advances-supercomputing-class-infrastructure-powering-the-next-generation-of-hpc-and-ai.htm
- StorageReview — https://www.storagereview.com/news/dell-poweredge-xe8812-brings-nvidia-vera-rubin-nvl4-to-hpc-up-to-144-gpus-per-rack
- Network World — https://www.networkworld.com/article/4188045
- NVIDIA newsroom, June 22, 2026 — https://nvidianews.nvidia.com/news/nvidia-vera-rubin-delivers-world-class-supercomputers-for-science
- NVIDIA technical blog, Vera Rubin platform — https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/
- Supermicro Vera Rubin NVL4 scalable unit — https://ir.supermicro.com/news/news-details/2026/Supermicro-Delivers-NVIDIA-Vera-Rubin-NVL4-End-to-End-DCBBS-Blueprint-with-Native-FP64-Performance-for-Converged-HPC-and-AI-Infrastructure/default.aspx

Cross-references: `DellIR7000/` (the heat balance this twin inherits, air
term deleted), `PhysicsCDU/` (the coolant plant), `DellPowerEdgeXE9712/`
(NVL72: the big-domain bet), `DellPowerEdgeXE9680/` (the air-cooled 8-GPU
box whose fans light the moment its GPUs wake), `DellQuantumX800/` (the
fabric at Doudna), `DellIDRAC/` (the controller that gates power on flow),
and `DellExascale/` (where the data lives).

## Failure scenario: one board leaks (TI-079)

`#scenario=board-leak` (`GET /api/poweron?scenario=board-leak`,
`backend/app/scenarios.py`) plays the bring-up to steady, then `leak`,
`boardoff`, `service`, `reverify`, `rejoin`. While the board is out: 140 GPUs,
35 domains of four, 291,550 W (35 x 8,330), all of it into liquid. A job
written for all 144 GPUs restarts from its checkpoint on 140 or waits. The
price of the small domain is stated on the last step: jobs needing more than
four GPUs' memory in one domain are what an NVL72 rack is for.

- Sourced: Dell's rack-level leak detection ([DataCentreNews](https://datacentrenews.uk/story/dell-unveils-poweredge-xe8812-for-ai-hpc-workloads));
  powering off a leaking tray as the default in NVIDIA's Infrastructure
  Controller ([leak handling](https://docs.nvidia.com/infra-controller/documentation/operations-day-2/leak-detection-handling)),
  which is about NVIDIA's rack-scale systems, not this one.
- **The twin's reading:** that one tray can come out with the other boards
  running. Dell has published no service procedure, and NVIDIA's manual for its
  own DGX Vera Rubin NVL72 [powers off all compute trays](https://docs.nvidia.com/dgx/dgxvr-service-manual/compute-battery-replacement.html)
  before removing one.
- Assumed: one board per tray, rack flow held at design with one branch closed,
  all timings. No per-tray coolant shut-off and no scheduler behaviour is claimed.
- `gpusAvailable` and `failedRegions` are left off the wire when unset, so the
  default trace serialises as before.

## Coolant properties

The coolant's density and specific heat are not typed in this twin. They are
read from the shared table in `twinkit/fluids.py` (`DOWFROST_30V`): Dow's
typical properties for DOWFROST heat transfer fluid at 30 % propylene glycol
by volume (Technical Data Sheet, Form No. 180-01314-1019, page 3, five rows
from 10 to 120 °C; [a distributor's copy of the sheet](https://cdn.shopify.com/s/files/1/0299/3356/8138/files/DOWFROST_Inhibited_Food_Grade_Propylene_Glycol_Heat_Transfer_Fluid_Technical_Data_Sheet.pdf),
opened 2026-12-10). The table is not extrapolated outside 10 to 120 °C.

- Read at 40 °C, a printed row: 1,019.56 kg/m³ and 3.903 kJ/(kg·K), which is
  3.979 kJ per litre per kelvin, or about 66 W per L/min per kelvin. The
  40 °C is illustrative, a mid-loop temperature.
- The coolant is of the PG25 class and this is Dow's 30 % table, the nearest
  one that was opened. No 25 % table was read, so the figures are Dow's
  typical PG30 values standing in for PG25, not a measurement of it.
- Until December 2026 the engine typed 1.02 kg/L and 3,800 J/(kg·K), 2.6 % less
  heat per litre. With the table the full-load rise reads 10.0 °C where it read
  10.3.
- `python3 tools/fluid_audit.py --check` fails if a density or specific heat
  is typed into a backend again.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## Where the heat goes, on the rack (DCI-221)

The rack map carries an overlay: each drawn board's cold-plate branch is
tinted by the coolant rise (0.1 °C with the boards just powered, 10.0 °C at
full load) and drawn as thick as the board's watts (80 to 8,330 W, on a
square-root scale); from the fuse each board's four GPUs sit in their own ring
(4 drawn boards stand for 36 NVL4 domains); SuperNIC ticks appear with the
scale-out fabric; and an air chute reads 0 W on every step. The tint is the
same on every branch because the design flow splits evenly. The helpers are
`frontend/src/heatGlyphs.ts` (`npm test`).

