# VxRail Inside

Interactive web app that visualizes **Dell VxRail** — Dell's hyperconverged
infrastructure (HCI) system, jointly engineered with VMware — as a digital
twin. The eighth component in the DigitalTwinSim family, alongside the GPU,
PowerEdge R760, PowerStore, Alienware, iDRAC, PowerMax, and PowerSwitch E3200
twins.

The twist versus every earlier twin: the subject is a **cluster**, not a
single box. VxRail is built from identical PowerEdge-based nodes whose local
NVMe drives are pooled by VMware vSAN into one shared datastore, and managed
for their whole life by VxRail Manager. So the shared "anatomy" is a stack of
identical HCI nodes plus the top-of-rack fabric that joins them, and the
"power-on" trace is the cluster's **first run** — several nodes booting in
lockstep, electing a primary that runs VxRail Manager, then fusing their local
NVMe into one vSAN datastore.

## Architecture

Same as the chassis twins: a Python/FastAPI backend owns the **deterministic
first-run engine** and all content as data; the React frontend fetches the
`FirstRunState[]` trace and animates it on its own clock (the UI owns the
clock — a core project invariant).

```
backend/   FastAPI + pure engine
  app/
    models.py    ClusterAnatomy, ClusterRegion, FirstRunState (pydantic; camelCase JSON)
    anatomy.py   a four-node cluster floorplan (regions in a normalized space)
    engine.py    pure simulate() -> FirstRunState[]  (powered-on nodes → serving VMs)
    catalog.py   node platforms, vSAN architecture, fabric, software, topology (14 categories)
    usecases.py  VDI, edge/ROBO, and VMware Cloud Foundation builds
    main.py      FastAPI: /api/health, /api/anatomy, /api/firstrun, /api/catalog, /api/usecases
  tests/         trace + geometry + catalog invariant tests

frontend/  React + Vite + TypeScript, Dell clean-design skin
  src/
    api.ts, types.ts
    components/  ClusterView (SVG), AnatomyPage, CatalogPage, UseCasePage,
                 FirstRunControls, FirstRunCounters
    App.tsx      composition root; owns the playback clock
    public/vxrail-cluster.svg  self-contained schematic (not a Dell product image)

scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

## Run it

- Everything: `./scripts/start_all.sh` (backend :8006 background, frontend :5179 foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build/typecheck: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8006`. If :8006 is taken, run the backend elsewhere and point Vite at it: `API_TARGET=http://localhost:8016 npm run dev`.

Ports are offset from the other twins (GPU 8000/5173, R760 8001/5174,
PowerStore 8002/5175, Alienware 8003/5176, iDRAC 8004/5177, PowerMax /
PowerSwitch 8005/5178) so this app runs alongside them.

## The four pages

- **First run** (`/`) — play the cluster bring-up: nodes power on in lockstep,
  boot ESXi from BOSS, discover one another on the private VLAN, elect a
  primary that runs VxRail Manager, build the vSphere cluster, and assemble the
  vSAN datastore. Watts and progress % are illustrative.
- **Inside the cluster** (`#anatomy`) — the four-node floorplan; hover/click any
  block (NVMe, CPU, memory, BOSS, NIC, iDRAC, PSU, or the top-of-rack fabric).
- **Components & options** (`#components`) — the build-to-order menu: node
  platform (VE/VP/VS/VD, Intel & AMD), vSAN ESA vs OSA, drives, networking,
  fabric, GPUs, topology, and the VxRail/VMware software stack.
- **Use cases** (`#usecases`) — worked builds for VDI, edge/ROBO, and a VMware
  Cloud Foundation private cloud, each with a build sheet resolved against the
  catalog.

## Key invariants (enforced by `backend/tests/`)

- **The clock lives in the frontend, never in the engine.** `engine.py` is
  pure (AST-checked: no FastAPI/IO/timers); the `setInterval` is in `App.tsx`.
- Phase order `off→power→esxi→discovery→primary→cluster→vsan→online` never
  regresses; `progressPercent` climbs monotonically 0→100.
- **Nodes boot in lockstep**: in the `power`/`esxi`/`discovery` phases, whatever
  region lights on one node lights on all four.
- **Primary election lights exactly one node**: in the `primary` phase only the
  elected node (n1) is active — the defining HCI beat, breaking lockstep.
- The **VxRail Manager cluster build is the single longest stage** (max
  `cycleCost`; the UI dwells on it, as the R760 twin does on memory training).
- Four-node symmetry: every per-node region has same-kind, same-size twins on
  all four nodes (a cluster is identical building blocks); exactly two fabric
  switches; every `RegionKind` is exercised.

## Scope & sourcing

Timings and wattages are illustrative, not measured; the floorplan is a
stylized mental model, not a rack-accurate drawing (project scope guardrail).
The only shipped visual is a self-contained schematic drawn for this project,
honestly credited as *not* a Dell product image. Copy spells out HCI, Dell,
and VMware vocabulary (vSAN, ESA/OSA, BOSS, RoCE, vMotion, VCF, SmartFabric,
Dynamic Nodes, witness, ROBO) on first use. Grounded in the Dell VxRail
product page, the VxRail spec sheet (H16763), the vSAN ESA Info Hub, and the
VxRail architecture guide (see the anatomy `sources`).

Fact-checked September 2026 against Dell's 2025 spec sheet (H16763) and
support docs. Points worth knowing before editing copy: per-node memory tops
out at 8 TB on the VE-660/VP-760 (3 TB on the AMD nodes); the VS-760 is a
hybrid hard-drive OSA platform; vSAN ESA needs 16 cores, 128 GB and 10 GbE
per node, and RoCE is optional; VxRail 8.0 removed the automated SmartFabric
switch configuration that 4.7/7.0 first runs had; CloudIQ is now Dell AIOps
and can start VxRail updates; the 25–40 minute cluster build is Dell's
planning-guide figure; "first HCI system fully integrated with VCF" is Dell's
own claim and is worded as such.

## Failure scenario: a node add refused on a version mismatch

The repo's first day-2 trace. It starts where the first run ends: four nodes
serving virtual machines. A fifth node is racked and discovered, the Add
VxRail Hosts compatibility check finds its factory image (7.0.370) older than
the cluster (8.0.300) can take, and the add is refused before the node touches
vSAN. The admin re-images the node with RASR (Rapid Appliance Self Recovery),
the retry passes, the host joins, vSAN claims its drives and rebalances.

- Open it at `/#scenario=node-add-mismatch`, or pick it from the Scenario
  control on the First run page. It composes with the trace deep links:
  `/#scenario=node-add-mismatch&phase=refused`. Changing scenario rewinds
  playback.
- Backend: `app/nodeadd.py` is a second pure engine (same AST purity rule,
  same `FirstRunState`, extended only with optional fields). It is served on
  the existing route as `GET /api/firstrun?scenario=node-add-mismatch`;
  `GET /api/scenarios` lists both traces with their sources, and
  `GET /api/anatomy?scenario=node-add-mismatch` returns the five-node map
  (`NODE_ADD_ANATOMY`, the four-node map plus one more `_node`). With no
  `scenario` parameter every route answers exactly as before.
- Phases: `serving → racked → found → check → refused → reimage → recheck →
  join → rebalance → expanded`.
- Invariants (`tests/test_nodeadd.py`): a mismatched node never joins vSAN
  (`mismatchedNodesInVsan` is 0 on every step, and vSAN stays at four hosts
  while the versions differ); the running cluster is untouched (every original
  node's CPU, memory, NVMe, NIC and power supplies and both switches are lit on every step,
  and the VM count never moves); the datastore grows exactly once, by one
  node's worth, after the recheck passes; the re-image is node-local and the
  unique longest stage; the first-run response is byte-identical to the one
  served before scenarios existed (sha256 pinned at three reading levels).
- The other classic way a node add stops is one step earlier. Discovery uses
  the VMware Loudmouth service over IPv6 multicast on the internal management
  VLAN (3939 by default), so a switch port missing that VLAN, or MLD snooping
  with no querier, hides the node completely. That case is covered in the
  `found` step's prose, not as a second trace.
- What follows the sources (listed in `nodeadd.SOURCES` and under the
  diagram): where the check sits, what a refused node has and has not
  touched, RASR as the recovery, and how discovery works. The version pair,
  terabytes, VM count, watts and timings are illustrative. Recent releases
  upgrade a slightly older node automatically when the pair is inside Dell's
  Node Addition Matrix; this trace assumes a pair outside it (a 7.0.x image
  against an 8.0.x cluster). The matrix PDF could not be fetched during
  review, so the prose points at KB 000012298 and does not quote cells from
  it. The Dell community thread in the sources is an admin asking the
  question, unanswered; it shows people meet the case, not how it resolves.
  vSAN's automatic rebalance is off by default, and the `rebalance` step says
  this cluster has it enabled.
- `mismatchedNodesInVsan` is computed from each step's vSAN host count and
  versions, not typed in, so an engine edit that lets the node in early moves
  the counter and fails `test_a_mismatched_node_never_joins_vsan`.
- An unknown `#scenario=` falls back to the first run.
- The guided tour stays on the first run and the four-node map. Opening it
  from the scenario switches back to the first run.

## The drain line: how full the datastore may be before a host can leave (DCI-129)

`backend/app/maintenance.py` is pure, like the engine. It holds a helper and
three day-2 traces, served on the same route as `?scenario=maintenance`,
`too-full` and `maintenance-six-hosts`, and the table at `GET /api/drainline`.

Evacuating one of N hosts must fit the data on N − 1 hosts in the RAID layout
those hosts imply. With fill f (raw used over raw total, every host in):

```
f_line = ((N − 1) / N) · (o_before / o_after)
```

| Hosts | RAID-5 layout | Host away under 24 h | Host away 24 h or more |
|---|---|---|---|
| 3 | 2+1 | cannot leave | cannot leave |
| 4 (the twin) | 2+1 | 75.0% | 75.0% |
| 5 | 2+1 | 80.0% | 80.0% |
| 6 | 4+1 | 83.3% | 69.4% (re-laid as 2+1) |
| 7 | 4+1 | 85.7% | 85.7% |
| 8 | 4+1 | 87.5% | 87.5% |

The 75% for the twin's four nodes does not depend on which one-failure policy
is in use: RAID-5 2+1 and a RAID-1 mirror both keep their layout on three
hosts, so both give 3/4. RAID-6 needs six hosts and cannot be this cluster's
policy. `tests/test_maintenance.py` pins the table, the one place the line
falls as hosts are added (five to six on a long absence), and that the formula
agrees with counting the bytes.

- **`maintenance`**: four hosts at 60%. Host 4 enters maintenance mode with
  Full data migration, 18 TB moves to the other three (80% full each), the
  host is serviced, returns empty, and the data spreads back. Fill above the
  drain line is 0 on every step.
- **`too-full`**: the same request at 80%. 96 TB does not fit in 90 TB, the
  pre-check fails, and no data moves. Fill above the line is 5 points.
- **`maintenance-six-hosts`**: six hosts at 60%, host 6 away 30 hours. The
  line is 83.3% until the away clock passes 24 hours; then vSAN re-lays 4+1
  as 2+1, raw use grows from 108 to 129.6 TB, and the line that applied all
  along for an absence that long is 69.4%. The second line appears on the
  datastore bar at that step.

**Sourced** (all opened 2026-12-10; URLs in `sources.json`): the layout by
host count and the minimum hosts per layout (Duncan Epping, Yellow Bricks,
2022 and 2024); the 1.25× and 1.5× overheads and the 24-hour re-layout (Pete
Koehler, VMware, 2022; Epping 2022); that Full data migration moves every
component and a three-host cluster cannot use it (Broadcom TechDocs, vSAN
8.0); that the host rebuild reserve is one host's capacity, 25% on four nodes,
and that reserves are off by default (Broadcom TechDocs; Koehler 2022); that
VxRail's upgrades use Ensure Accessibility (Dell KB 000204535).

**Derived, not printed by any source:** the drain-line formula and every
percentage in the table.

**Illustrative:** the 60% and 80% fills, terabytes, VM count, watts and all
timings.

**Not read, and said so:** Broadcom KB 463825 on the same transition (the
page did not render for an automated fetch). What vSAN prints when the data
does not fit, and whether it lets the admin proceed; the `too-full` trace
stops at the pre-check. What vSAN does when the 2+1 re-layout would not fit;
the six-host trace runs at a fill where it fits. The operations reserve has
no single published percentage, so `can_leave(..., slack=0.0)` leaves it to
the caller and the line is a ceiling, not a recommendation.

**Where this differs from the spec.** The spec's `upgrade` step is `service`:
Dell documents that an upgrade uses Ensure Accessibility, which does not
drain a host, so the host here leaves for a hardware service and the admin
chooses Full data migration. The spec's `resync` step is `rebalance`: a host
that was fully evacuated holds nothing stale, so there is nothing to resync.
The six-host preset is its own scenario on a six-node map.

## Failure scenario: two nodes and a witness

`backend/app/twonode.py` is pure, like the engine. It plays the same two
faults in the two orders, on a map of two nodes, the switch pair, the link to
the witness and the witness host. Each object has a copy on node A, a copy on
node B and a witness component: three votes, usable while more than half can
be reached and one full copy is among them. `available(node_a, node_b,
witness)` is that rule; `GET /api/twonode` serves the eight up/down states.

- `/#scenario=two-node`: the witness link fails (nothing changes), then node A
  fails and all 24 VMs stop although node B holds a complete copy (1 vote of
  3). The link returns and HA restarts the VMs on B; node A returns and
  resynchronizes. No data is lost.
- `/#scenario=two-node-node-first` (the control): node A fails first, vSAN
  recounts the votes (Adaptive Quorum Control), and the later loss of the
  witness link stops nothing. The two faults are not symmetric.
- An embedded witness (the VD-4000's witness sled) removes the WAN link from
  the sum and shares the chassis with the nodes.

**Sourced** (opened 2026-12-12; URLs in `sources.json`): the vote rule and
that no recount follows a witness loss (Epping 2025); both orders tested on
vSAN 8 (vxworld, one lab); the recount, its delay, that it does not cover a
simultaneous double failure, 50% admission control, and that HA cannot restart
VMs until quorum returns (VMware's 2-Node and Stretched Cluster guides); that
the VD-4000 chassis takes one optional witness sled (Dell's VD-4000z manual).

**Assumed or illustrative:** the recounted weights (3, 1, 1 are stand-ins);
that the VMs return when the link does with node A still down (the vote rule
applied; no page walks through it); VM count, watts and timings. Disk faults
and protection inside a node are not modelled.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## Where a rolling upgrade's hours go (DCI-285)

`/#upgrade` works out how long a rolling upgrade takes and which stage sets
it. Each host takes a turn of five stages: evacuate by vMotion, update and
reboot, rejoin, vSAN resync, checks.

- **Model** (`app/upgrade.py`, pure): the evacuation sends `R / (1 - rho)` of
  memory, where `R` is the memory in use and `rho` is the guests' dirty rate
  over the link's rate; at `rho >= 1` it never converges. Resync copies what
  was written while the host was away.
- **Read from VMware on 2026-12-19:** how pre-copy resends dirtied pages, with
  a worked example (a 24 GB VM sends 24, 8, 3 and 1 GB, which is the formula
  at `rho = 1/3`); that a dirty rate above the transmit rate cannot converge
  and vSphere slows the guest; and vSAN's default 60-minute wait before it
  rebuilds absent components.
- **Estimates, all listed on the page as inputs:** 70% of memory in use, 80%
  of line rate usable, 0.5 GB/s dirtied, 15 minutes to update and reboot, 60 s
  to rejoin, 50 MB/s of missed writes, 1 GB/s resync, 2 minutes of checks.
- **Results with the defaults (four hosts, 512 GB, 25 GbE):** 3.0 minutes to
  evacuate, 21.8 minutes a host, 87.1 minutes in all, the reboot 69% of it. On
  100 GbE the window is 77.7 minutes: 9.4 minutes or 10.8% shorter.
- **Different from the spec:** its totals (20.8 and 83.1 minutes, 72%) leave
  out the 60 s rejoin although its resync counts it. `tests/test_upgrade.py`
  pins both sets.
- **A floor:** the VxRail Manager update, cluster pre-checks and firmware that
  reboots twice are not counted, and the page says so.
- The spec's lab is a predict-then-reveal question on the page, not a graded
  lab: VxRail is not a scenario app and has no `/api/labs`.
- API: `GET /api/upgrade?hosts=&ram=&link=&dirty=&reboot=&level=`. The page
  fetches the defaults once and works the sliders with `src/upgrade.ts`, which
  `test/upgrade.test.ts` runs against a fixture that `tests/test_upgrade.py`
  keeps equal to the backend. The first-run trace is unchanged.
