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
NvidiaMIG/backend/   app/{models,anatomy,engine,planner,plan_view,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaMIG/frontend/  src/{api,types,level}.ts, App.tsx, components/{GpuView,AnatomyPage,CatalogPage,UseCasePage,SliceControls,SliceCounters,PlanPanel,LevelControl}.tsx
NvidiaMIG/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8109 background, frontend :5282
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8109`. Trace endpoint is
  `GET /api/slice` returning `SliceResponse`. Pages: `/`, `#anatomy`,
  `#components`, `#usecases`, `#tour`; deep links `#phase=<name>`,
  `#step=N`, `#tour/<stepId>`, `#plan`.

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
The `seven-free-and-still-no` beat follows the ledger beat on the same
trace step, lights only memory, and its numbers are checked against
`planner.py`.

## When it goes wrong: `uncontained-memory-error`

`GET /api/slice?scenario=uncontained-memory-error` serves a second trace
(`backend/app/scenarios.py`, pure, derived by the same `engine.run_script`);
`GET /api/scenarios` lists it, an unknown id is a 404, and
`#scenario=uncontained-memory-error` opens it in the UI. The happy path is
pinned byte-identical by digest in `tests/test_scenarios.py`.

Phases: `serving → uncontained → reset → restored`. Instance 2 logs an
uncontained memory error. The three neighbours keep running until they have
drained, then the whole GPU is reset: 0 of 440 units delivered, all four
tenants stopped, `neighboursDisturbed` 3 (time-slicing: 3). The slice ledger
stays at 8 of 8 and 7 of 7 throughout.

- **Documented by NVIDIA:** the Xid 95 guidance, quoted verbatim in the step
  (drain the other GPU instances, wait, reset the GPU; with MIG disabled,
  reboot the node immediately).
- **The twin's reading:** NVIDIA's table labels the entry "A100 only" and the
  map is an H100. Whether GPU instances survive a reset is not stated on the
  pages read, so the trace keeps the layout drawn and makes no claim. The
  clock is illustrative.
- A new instance phase, `reset`, exists only in this scenario; a test holds
  the happy path free of it.

## Try a layout: the placement planner

`backend/app/planner.py` (pure, AST-checked) answers a question the trace
never asks: given a list of GPU-instance requests, do they fit on one H100
80 GB, and where does each go? `POST /api/plan` takes
`{"requests": ["1g.10gb", "4g.40gb"]}` (at most seven names from the profile
table; anything else is a 422) and returns two answers side by side.
`GET /api/plan` serves the profile table, four worked cases already
computed, and the scope notes. The panel is on the first page (`#plan`,
`#plan=<exampleId>`), linked from "Layouts and placement" in the catalog,
and the tour's `seven-free-and-still-no` beat points at it. The trace and
its digest pin are untouched; `engine.py` does not import the planner.

**The rules.** A layout is a list of `(profile, start)` pairs. It `fits`
when:

1. every start is one `anatomy.PLACEMENTS` lists for that profile;
2. the memory spans `[start, start + mem)` are disjoint and inside the
   eight memory slices;
3. the SM slices sum to seven or fewer;
4. the mix is shown as supported by NVIDIA's H100 diagram
   (`anatomy.SUPPORTED`): its SM-slice counts are contained in one of the
   diagram's 19 rows, and it does not hold both `1g.10gb` and `1g.20gb`.

- `first_fit(requests)`: each request, in order, takes the lowest listed
  start that still fits. **This is a naive allocator, an illustration. It is
  not what the NVIDIA driver does.** NVIDIA's guide says "the NVIDIA driver
  chooses the placement" for a mixed request, and its A100 example
  (`-cgi 19,14,5`: a 1g, a 2g, a 4g in that order) lists the 1g at position
  6, the 2g at 4 and the 4g at 0. So the headline refusal below is first-fit's,
  not nvidia-smi's. What NVIDIA does document is that order can matter on a
  real A100 (`-cgi 19,19,14,9` ends in "Insufficient Resources", which it
  calls a known issue) and that creating and destroying instances at
  different locations fragments the GPU.
- `plan(requests)`: an exact depth-first search, largest profile first,
  over every listed start. Profiles of half the GPU or more are tried low,
  smaller ones high; that order only decides which fitting layout is found
  first. It happens to reproduce both of NVIDIA's A100 listings above, and a
  test pins that.
- `stranded(layout)`: free memory and SM slices, the profiles that can
  still be created, and the ones that cannot, each with its reason.

| Requests, in order | First-fit | Planner |
|---|---|---|
| 1g.10gb, 4g.40gb | 1g at 0; 4g refused with 7 of 8 memory slices free | 1g at 6, 4g at 0 |
| 2g.20gb, 4g.40gb | 2g at 0; 4g refused | 2g at 4, 4g at 0 |
| 1g.20gb, 1g.20gb, 3g.40gb | 0, 2, then 3g at 4 | 6, 4, then 3g at 0 |
| 1g.10gb, 3g.40gb, 3g.40gb | 1g at 0, 3g at 4, second 3g refused | no layout: 9 memory slices asked of 8 |

**Where `SUPPORTED` comes from.** NVIDIA's "supported MIG profiles" page
gives the H100's combinations only as a diagram
(https://docs.nvidia.com/datacenter/tesla/mig-user-guide/_images/h100-profiles-v1.png);
there is no list in text. The diagram was downloaded and read on December 5,
2026 and its 19 rows transcribed as SM-slice counts, left to right. That is
all it states. Its columns are the seven compute slices, not the eight
memory slices, and it does not say whether a "1" is `1g.10gb` or `1g.20gb`.

**The twin's reading, on top of that source:**

- A partly built row counts as supported (the diagram draws only complete
  configurations).
- A "1" may be either 1g profile, but not both in one layout. Nothing read
  shows `1g.10gb` beside `1g.20gb`, so `fits` refuses it and the UI labels
  it "not shown as supported by the source the twin read". That is a gap in
  the source, not a claim that a driver refuses the mix.
- Under these tables, rule 4 removes exactly the layouts that hold both 1g
  profiles (a test pins this), and no whole mix fails on position alone:
  position strands only what is asked after something else is in place.
- The diagram and the placement listing disagree in one drawn position.
  Config 18 draws its 2g instance in compute slices 5 and 6; read left to
  right in memory slices that would be a 2g starting at position 5, which
  the A100 listing (0, 2, 4) does not offer. The same mix is placeable
  (configs 15 to 17 are that mix elsewhere), so the planner treats the
  diagram as a list of mixes, not of positions. `PLACEMENTS` is unchanged.

**What it does not capture.** Compute instances inside a GPU instance.
Where SM slices sit (they are counted only). Destroying instances, so
fragmentation over time is not played. The `+me` and `+gfx` profiles. The
driver's own placement choice. Whether the A100 start positions hold on
every H100 (see the caveat below).

Tests: `backend/tests/test_planner.py` (the four worked cases; `fits` on
the drawn layout; `fits` against an independent brute-force check of every
layout of up to four profiles; `plan` against brute force in every order;
the supported list against the diagram; `stranded`; the endpoint's 422s;
the static dispatcher's answer equal to FastAPI's).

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

**Sourced (NVIDIA documentation; re-read as raw page text on November 27,
2026, see `VERIFICATION.md`):**

- 8 memory slices and 7 SM slices; definitions of memory slice, SM slice,
  GPU engine, GPU instance, compute instance (MIG User Guide, concepts).
- H100 80 GB profile table: fractions of memory, SMs and L2, engine
  counts, instances available (supported MIG profiles).
- Separate and isolated paths through the memory system; QoS with fault
  isolation (introduction).
- Supported GPUs and maximum instances, page dated November 4, 2026.
- Enabling MIG, no reset and no persistence of the mode on Hopper and
  newer, instances not persistent across reboot, DCGM for per-instance
  utilization (getting started). The guide's note that nvidia-smi shows N/A
  for per-instance utilization is scoped to Ampere GPUs (A100 or A30); it
  recommends DCGM v3 or later for MIG devices generally.
- No graphics except `+gfx`, P2P and CUDA IPC limits, MPS on top of MIG
  (deployment considerations).
- Time-slicing: equal share of time to all GPU processes, no proportional
  guarantee for more replicas, no memory or fault isolation (GPU Operator,
  time-slicing page; the page's Helm example names v26.7.3 on November 27,
  2026, and named v26.7.2 when the twin was built).
- MIG Manager, single and mixed strategies, workloads stopped to
  reconfigure (GPU Operator, MIG page).
- Xid 94 / Xid 95 handling with and without MIG (GPU debug guidelines; the
  page labels these entries "A100 only", and the catalog and the fault step
  now say that carrying them to an H100 is the twin's reading).
- SM counts per H100 80 GB profile: the GPU Operator MIG page prints node
  labels with 16 SMs for `1g.10gb`, 32 for `2g.20gb` and 60 for `3g.40gb`,
  and memory of 9,984, 20,096 and 40,320 MiB; the MIG guide's own H100
  example shows 60 SMs and 40,448 MiB for `3g.40gb`. The 2g instance has
  exactly twice the 1g's SMs, which is what the trace's 200 and 100 units
  assume.

**Sourced with a caveat:** the placement positions (`2g` at {0,2,4},
`1g.20gb` at {0,2,4,6}, `1g.10gb` at {0..6}) are the guide's
`nvidia-smi mig -lgipp` listing for an **A100-40GB**. NVIDIA prints no such
listing for an H100. Two things support the drawn cut on an H100:

- NVIDIA's H100 profile diagram
  (https://docs.nvidia.com/datacenter/tesla/mig-user-guide/_images/h100-profiles-v1.png,
  downloaded and read as an image) lists 19 supported configurations by SM
  slice. Config 12 is 2 + 2 + 2 + 1. The diagram does not say whether a
  "1" is `1g.10gb` or `1g.20gb`.
- Scaleway's documentation
  (https://www.scaleway.com/en/docs/gpu/how-to/use-nvidia-mig-technology/,
  read from an Internet Archive copy; the live page returned 403) shows
  `nvidia-smi mig -lgipp` output from an H100 PCIe that is identical to the
  A100 listing, with `1g.20gb` (profile ID 15) at `{0,2,4,6}:2`. This is a
  third party, not NVIDIA. Its `-lgip` output for that H100 PCIe gives 14,
  30, 46, 62 and 114 SMs for the 1g, 2g, 3g, 4g and 7g profiles, which
  differs from NVIDIA's H100 80GB HBM3 figures above.

No NVIDIA page shows the exact command or output for three `2g.20gb` plus
one `1g.20gb` on an H100.

**Illustrative:** every demand figure, the unit of work (1/100 of an SM
slice), the 30% stranded figure (it follows from the demand chosen), all
watts (90 W idle to 700 W), all timings and `cycleCost` values, and the
three use cases, which are representative and not named customers.

**Unpublished or not found, and stated as such:** the SM count of
`1g.20gb` and of the whole H100 in MIG mode, and the usable memory of
`1g.20gb`, in NVIDIA's own pages (the other profiles are in the list
above); any per-instance power, thermal or PCIe share; where on the die a
slice sits (the map is logical).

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
  and is not attributed; the MIG guide's `nvidia-smi` example for an H100
  80GB HBM3 does show a 700 W power cap).
- The Blackwell placement diagrams in the profiles page (images). The H100
  diagram was opened on November 27, 2026.
- NVIDIA's Xid catalog and A100 memory-error-management pages, for whether
  Xid 94 and 95 handling is documented for Hopper. Only their index pages
  were fetched.
- Anything on NVIDIA Run:ai. The sibling `NvidiaRunAI/` twin is named in
  the copy and nothing about its behaviour is claimed.
- MPS documentation. MPS appears as a catalog option with the one sourced
  fact from the MIG guide (supported on top of MIG, 48 clients scaled).

When the twin was built, all listed anatomy sources were opened through a
fetch tool that returns a summarised reading of the page. On November 27,
2026 all nine were downloaded and read as raw page text; `VERIFICATION.md`
records the outcome per source and `sources.json` the claims each carries.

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
| `h100-card` | `what-stays-shared` | `heatsink` | An NVIDIA H100 PCIe card, the GPU this twin slices. MIG divides what is on the die under the shroud. The heatsink that fills the card and the PCIe edge connector at the bottom are one each, and every instance shares them. (Commons file "NVIDIA H100 (极客湾Geekerwan) 018.png") | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia H100", "Nvidia A100 GPU" and the categories "NVIDIA HGX H100" and "Nvidia". The H100 is the part this twin slices.

Looked at and declined (also under `declined` in `images.json`):

- "Nvidia Tesla A100.png": Commons tags it CC BY-SA 4.0, but the stated author is Nvidia, the stated source is an nvidia.com marketing page, and the permission field is empty. Nothing shows NVIDIA released it under that licence (GPU/images.json declines it for the same reason).
