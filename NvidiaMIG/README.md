# NvidiaMIG — NVIDIA Multi-Instance GPU digital twin

A narrative twin of **NVIDIA Multi-Instance GPU (MIG)**, drawn on one H100
80 GB. Same pattern as the Dell twins in this repo: a pure FastAPI engine
that emits the whole trace as data, a React/Vite frontend that plays it on
its own clock, the house clean-design skin, five reading levels and a
narrated tour.

## The one idea

**One GPU cut into separate GPUs in hardware.** MIG partitions a supported
GPU into GPU instances, each with its own SM slices, L2 cache banks, memory
slices and copy/decode/JPEG engines. One tenant's load or fault does not
change what another delivers. Time-slicing, the usual alternative, lets
processes take turns on the whole GPU and isolates nothing.

The trace cuts an H100 into three `2g.20gb` instances and one `1g.20gb`,
starts four tenants, saturates instance 2 and then faults it. Every step
also carries a **time-slicing counterfactual computed from the same
per-process demand**.

It is carried three ways:

- **Hero counter:** `neighboursDisturbed` exists to be 0. It is computed
  from deliveries on every step, and `cfNeighboursDisturbed` (the same
  count under time-slicing) is 2 during the sweep and 3 at the fault.
- **Geometry:** each instance is a lane; the only shapes that cross lanes
  are the host link, the power delivery and the heat sink; block widths are
  the slice counts in NVIDIA's profile table; the memory blocks sum to the
  whole GPU.
- **Signature tour step:** `sliced-in-hardware`, pinned to the fault step.

The honest cost is shown in the same units: `idleCapacityStrandedPercent`
peaks at 30 while instance 2 queues work beside idle neighbours, and during
that step time-slicing delivers 700 units where MIG delivers 490.

## Run

```
NvidiaMIG/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaMIG/frontend/  src/{api,types,level}.ts, App.tsx, components/{GpuView,AnatomyPage,CatalogPage,UseCasePage,SliceControls,SliceCounters,LevelControl}.tsx
NvidiaMIG/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8109 background, frontend :5282
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8109`. Trace endpoint is
  `GET /api/slice` returning `SliceResponse`. Pages: `/`, `#anatomy`,
  `#components`, `#usecases`, `#tour`; deep links `#phase=<name>`,
  `#step=N`, `#tour/<stepId>`.

## The trace

Phase order: `whole → enable → partition → running → saturate → fault →
recover → steady` (nine steps; `partition` is two).

Work is counted in units of one hundredth of an SM slice: 200 per 2g
instance, 100 for the 1g, 700 for the GPU.

| Step | Demand | MIG delivers | Time-slicing delivers | Disturbed (MIG / TS) | Stranded |
|---|---|---|---|---|---|
| running | 122 / 150 / 140 / 28 | all | all | 0 / 0 | 0% |
| saturate | 122 / 500 / 140 / 28 | 122 / 200 / 140 / 28 | 96 / 480 / 96 / 28 | 0 / 2 | 30% |
| fault | 122 / – / 140 / 28 | 122 / 0 / 140 / 28 | 0 / 0 / 0 / 0 | 0 / 3 | 0% |

## Invariants (`backend/tests/`)

Engine (`test_engine.py`), on top of `assert_trace_invariants` with a full
`TraceProfile`, `assert_deterministic` and `assert_engine_is_pure`:

- `neighboursDisturbed == 0` on every step; the counterfactual's count is 2
  at `saturate`, 3 at `fault` and 0 elsewhere.
- Every delivery and both counts are recomputed from the authored process
  demands and compared with the trace; the counting function is fed
  doctored inputs to show it counts.
- An instance's delivery depends only on its own demand and state (swept),
  and under time-slicing it does not.
- From `running` to the end, instances 1, 3 and 4 keep the same demand,
  delivery and lit regions; only instance 2 changes between steps.
- Stranded capacity is `min(idle, unmet) / 700`: 210 units, 30%, at
  `saturate`; 0 on every other step and on every counterfactual step.
- Time-slicing delivers at least as much as MIG on every step but the
  fault (700 vs 490 in the sweep). The counterfactual is not a straw man.
- The saturated sweep is the unique longest stage (`cycleCost`).
- The water-fill is fair, work-conserving and never over-grants;
  time-slicing shares by process, not by tenant.
- **Slice ledger, exact:** allocated + free is 8 memory slices and 7 SM
  slices on every step, summed from the map; it reads (6, 6) then (8, 7)
  in `partition` and never moves again; a fault frees nothing.
- Nothing runs before the partition exists; the configuration block is lit
  in exactly `enable` and `partition`; shared strips are lit whenever MIG
  is on; an instance lights only its own lane; one wattage for the GPU.

Anatomy (`test_anatomy.py`):

- Everything an instance owns sits inside exactly one lane; everything that
  crosses a lane boundary is host, power or cooling, and crosses all four.
- Block widths equal the slice counts; the 1g instance's SM block is half
  the others'.
- Memory blocks sum to 8 slices and 80 GB, SM blocks to 7; the L2 blocks
  sum to 7 eighths (NVIDIA's table gives `1g.20gb` one eighth).
- Every instance sits at a valid placement and the four spans tile
  positions 0–7; seven `1g.10gb` would leave one memory slice unused.

Tour (`test_tour.py`): `assert_tour_invariants`; the signature step's
cursor is the fault step (compared by label), lights exactly the three
surviving lanes and is the longest beat; the long stage has its own beat.

## Where research changed the brief

- **"Up to seven instances" does not close the ledger.** Seven `1g.10gb`
  use seven of eight memory slices (the profile cannot start at position
  7). The brief asked for memory slices that sum exactly to the GPU's, so
  the twin draws `3 × 2g.20gb + 1 × 1g.20gb`, which uses 8/8 memory and 7/7
  SM slices. The seven-way cut is a catalog option and a use case, with the
  unused slice stated.
- **The cache does not close.** NVIDIA's table gives `1g.20gb` 1/8 of the
  L2 with 2/8 of the memory, so this layout assigns 7/8 of the cache. The
  map draws it and a test pins it.
- **Fair time-slicing does not hurt small tenants by throughput alone.**
  With ideal equal shares and yielded slack, a tenant below its fair share
  is never cut. The disturbance in the counterfactual comes from NVIDIA's
  own sentence that the share is per *process*: instance 2's tenant starts
  five processes and takes five shares.
- **Fault isolation has an edge.** NVIDIA's triage guidance for an
  uncontained memory error (Xid 95) with MIG enabled is to drain the other
  GPU instances and reset the GPU. The fault step and the catalog say so.
- **Power and thermals:** the brief suggested naming them as shared. They
  are drawn as shared, but NVIDIA's MIG guide says nothing about them, so
  the copy states that no per-instance share is documented and the twin
  models no coupling.
- Signature step id kept: `sliced-in-hardware`.

## Sourced / illustrative / the twin's reading

**Sourced (NVIDIA documentation, opened November 16, 2026):**

- 8 memory slices and 7 SM slices; definitions of memory slice, SM slice,
  GPU engine, GPU instance, compute instance (MIG User Guide, concepts).
- H100 80 GB profile table: fractions of memory, SMs and L2, engine
  counts, instances available (supported MIG profiles).
- Separate and isolated paths through the memory system; QoS with fault
  isolation (introduction).
- Supported GPUs and maximum instances, page dated November 4, 2026.
- Enabling MIG, no reset and no persistence of the mode on Hopper and
  newer, instances not persistent across reboot, DCGM for per-instance
  utilization (getting started).
- No graphics except `+gfx`, P2P and CUDA IPC limits, MPS on top of MIG
  (deployment considerations).
- Time-slicing: equal share of time to all GPU processes, no proportional
  guarantee for more replicas, no memory or fault isolation (GPU Operator,
  time-slicing page; the page's Helm example names v26.7.2).
- MIG Manager, single and mixed strategies, workloads stopped to
  reconfigure (GPU Operator, MIG page).
- Xid 94 / Xid 95 handling with and without MIG (GPU debug guidelines; the
  page labels these entries "A100 only").

**Sourced with a caveat:** the placement positions (`2g` at {0,2,4},
`1g.20gb` at {0,2,4,6}, `1g.10gb` at {0..6}) are the guide's
`nvidia-smi mig -lgipp` listing for an **A100-40GB**. The guide shows H100
placements only as a diagram, which could not be read as text. The H100
table's "instances available" column (3, 4 and 7) is consistent with them.

**Illustrative:** every demand figure, the unit of work (1/100 of an SM
slice), the 30% stranded figure (it follows from the demand chosen), all
watts (90 W idle to 700 W), all timings and `cycleCost` values, and the
three use cases, which are representative and not named customers.

**Unpublished or not found, and stated as such:** the H100's SM count in
MIG mode; usable GiB per H100 instance (profile names are nominal); any
per-instance power, thermal or PCIe share; where on the die a slice sits
(the map is logical).

**The twin's own reading:**

- That a fault under time-slicing stops every process on the GPU. NVIDIA
  says only "no memory or fault isolation between replicas"; the
  counterfactual models a fault that needs a GPU reset. Many application
  crashes stay in one process, and the copy says so.
- The time-slicing model itself: equal time per process, a process may use
  the whole GPU while it runs, unused share yielded, no context-switch
  cost. Each choice favours time-slicing.
- "Disturbed" as: delivers less than it asked for and less than its own
  instance's size.
- That the trace's fault is application-level and leaves the GPU instance
  in place.
- Memory contention under time-slicing is described in prose and not
  modelled; the disturbance count is compute only.

## Sources not opened

- NVIDIA's H100 datasheet (the 700 W figure in the trace is illustrative
  and is not attributed).
- The H100 and Blackwell placement diagrams in the profiles page (images).
- Anything on NVIDIA Run:ai. The sibling `NvidiaRunAI/` twin is named in
  the copy and nothing about its behaviour is claimed.
- MPS documentation. MPS appears as a catalog option with the one sourced
  fact from the MIG guide (supported on top of MIG, 48 clients scaled).

All listed anatomy sources were opened through a fetch tool that returns a
summarised reading of the page, with short quotations, not the raw text.

## Cross-references

- `GPU/` — what a kernel does inside one instance, and why memory
  bandwidth is worth isolating.
- `DellPowerEdgeC6600/` — the same argument with four servers in one
  enclosure: a shared plant, isolated tenants.
- `PhysicsMX7000/` — the opposite design, where a noisy neighbour is felt
  by everyone through the shared fans.
- `DellPowerEdgeXE9680/` — the server that holds eight of these GPUs.
- `NvidiaRunAI/` — the sibling twin on fractional scheduling, the software
  answer to stranded capacity.
