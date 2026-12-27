# DellPowerEdgeR570: one Xeon 6 socket, and the binding constraint moves

A sizing twin of the **Dell PowerEdge R570**, a 2U rack server with one
Intel Xeon 6 socket, sixteen DDR5 slots, up to two power supplies and up to
three double-wide accelerators. It is a 17th-generation PowerEdge built from
the same DC-MHS modules as the two-socket R770; the R770 twin tells that
power-on story, so this one does not repeat it.

The one idea: **on one socket, the core type decides which resource runs out
first.** Dell's manual lists modules up to 64 GB for an E-core processor
(1 TB in sixteen slots) and up to 256 GB for a P-core processor (4 TB). The
twin packs a fleet of workloads onto as many R570s as it needs, one workload
per step, and records on every new server which resource refused the
workload. The memory-heavy fleet opens servers by memory on the 144-core
E-core part and by cores on the 86-core P-core part. The trace ends with
feed A lost: Dell's US default build has one 800 W supply, so the fleet goes
dark; the 1+1 build stays up.

It also asks what happens when one server dies. First fit fills servers to
their limits, so the four that hold the memory-heavy fleet cannot take over for
any one of them: surviving a single loss takes five (E-core) or four (86-core
P-core). The `--spare` scenarios keep that extra server, and on the packed step
you can click a server to fail it. This is a check of capacity, not of
downtime: a dead server's workloads restart elsewhere, they do not migrate.

The packing is **illustrative first-fit decreasing**, not a buyer's sizing
tool, and proved optimal for these fleets by a lower bound. The server's limits are Dell's; the workloads, their wattages and the
empty-server draw are invented and labelled so on every page.

```
backend/   app/{models,presets,engine,anatomy,catalog,usecases,tour,viz,leveling,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{RackView,NodeView,PackControls,
           PackCounters,PackInputs,ComparisonTable,AnatomyPage,CatalogPage,UseCasePage,
           LevelControl}.tsx
           src/volumeBound.ts + test/ (npm test)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `scripts/dev.sh DellPowerEdgeR570` (backend :8119, frontend :5292).
- Tests: `python3 -m pytest -q -p no:cacheprovider DellPowerEdgeR570` from the repo root.
- Build: `cd frontend && npm run build`. Browser: `scripts/smoke.sh DellPowerEdgeR570`.
- Endpoints: `GET /api/pack?scenario=<id>` (trace, viz, the scenario, its
  outcome with its volume bound, the same fleet on every processor and each
  server's loss),
  `/api/scenarios` (72: three fleets x four processors x three power builds,
  each with and without an N+1 spare; unknown id is a 404),
  `/api/bounds` (every scenario's lower bound and the gap to it, one answer
  for all 72 ids), `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`. Every content
  endpoint takes `?level=1..5`.
- Pages: `/` (sizing trace), `#anatomy`, `#components`, `#usecases`,
  `#tour`, `#tour/<stepId>`, and `#scenario=<id>`, `#step=N`, `#phase=<name>`
  deep links, alone or joined with `&`.

Phases: `fleet → pack (one step per workload) → packed → fault → outcome`.
The default trace (memory-heavy fleet, 6780E, one 800 W supply) has 26 steps
and ends with 4 servers, all opened after the first by memory, 336 cores and
256 GB stranded, and 22 workloads offline.

## Invariants (enforced in `backend/tests/`)

- **No server exceeds a limit** in cores, memory, accelerator positions or
  watts on any step of any scenario. A hero counter, `serversOverLimit`, is
  computed from the placement and is 0 throughout; a test over-fills a
  server by hand to show the counter would catch it.
- **Placed equals held**: the resources of the placed workloads sum to what
  the servers hold, on every step.
- **Server count never falls, and every server names what opened it**
  (`first`, `cores`, `memory`, `accelerators`, `power`). The named resource
  really refused the workload on the most recently opened server; when more
  than one did, it is the largest shortfall as a fraction of the limit.
- **Both ledgers close**: cores bought = used + stranded + open, and the
  same for memory, on every step. Stranded means no workload still waiting
  could fit in what is free.
- **The memory ceiling follows the core type** and equals Table 24 of Dell's
  manual (1 TB E-core, 4 TB P-core); `test_sources.py` pins each limit to a
  line in `sources.json`.
- **The lesson**: the memory-heavy fleet binds on memory with E-cores
  (4 servers) and on cores with P-cores (3 servers). The core-heavy fleet
  binds on cores on both, and there the E-core part needs fewer servers
  (2 against 4). The spec asked for the binding constraint to flip the other
  way on the core-heavy fleet; that cannot happen, because a fleet that
  fills 4 TB before 86 cores fills 1 TB before 144 cores. What flips is which
  processor wins, and the test says so.
- **More E-cores buy nothing when memory binds**: the 96-core and 144-core
  E-core parts need the same servers for the memory-heavy fleet.
- **Power**: the watt budget is one supply's rating, so 1+0 and 1+1 builds of
  the same rating pack identically and differ only in the fault. The default
  800 W supply cannot feed three 350 W cards; with 1500 W supplies the three
  positions bind instead.
- **Losing one server** (`survive_one`): each server's workloads are first-fit
  onto the others. In every `--spare` scenario all of them find room, and one
  server fewer leaves some homeless. `serversForNPlusOne` is the packed count
  or one more. First fit is not optimal: a brute-force test on small fleets
  shows its "placed" answers are sound and its server count is never below the
  true minimum. Both new inputs (`spare_policy`, `host_reserve_gb`) default to
  changing nothing; no host reserve value is assumed anywhere, and no page
  or endpoint sets one.
- **First fit is checked optimal on every shipped scenario**
  (`test_packing_optimal.py`): an exact pattern search in
  `tests/exact_packing.py`, which shares no code with the engine, finds the
  fewest servers for each of the 36 packings (the `--spare` ids pack the same
  and add at most one), and first-fit decreasing matches it on all 36. A
  test-only fleet (6, 6, 5, 4, 3, 2, 2 and 2 vCPUs on a 10-vCPU server) shows
  the oracle catching first fit at 4 servers where 3 do. The outcome also
  carries the **volume bound**, the largest over the four resources of the
  fleet's total divided by one server's limit, rounded up, and the table
  shows it beside the count. It equals the count everywhere except the
  inference fleet on an 800 W supply: 6 servers against 4, because each
  server has 650 W for workloads, one service asks for 380 W, and two do not
  fit. That gap is indivisibility, not first fit. None of this makes the
  count Dell sizing guidance; the workloads are still invented.
- **The count is proved the fewest by a lower bound the app serves**
  (`app/bounds.py`, `GET /api/bounds`, `test_bounds.py`; DCI-274). The floor
  is the larger of two bounds: the volume bound above, and the big-item
  bound, the number of workloads that each ask for more than half of what
  one server offers in one resource, since no two of them can share a
  server. `serversAboveBound` is first fit's count minus the floor and is 0
  on all 36 packings: the volume bound is tight on 28, and the eight
  inference packings on an 800 W supply are settled by the big-item bound on
  watts (six 380 W services, 650 W a server, so 6; the totals say 4). A spare
  is in neither count. The test-only 10-vCPU fleet gives a gap of 1 (first
  fit 4, floor 3), so the counter is computed, not typed; a positive gap is
  reported as "not proved", never as an optimum. The two bounds are not the
  true minimum in general; the exact search in the tests is.
- **The fault**: losing feed A takes every 1+0 server dark and every placed
  workload offline, and changes nothing on a 1+1 build.
- Determinism, engine purity (AST-checked; `presets.py` too), trace
  invariants from `twinkit.testing`, and 200 random fleets in
  `test_properties.py` (Hypothesis) that keep every invariant above.

## Tour

Eight beats, 236 s. Signature step **`memory-runs-out-first`**, pinned to
step 5 of the default trace (`db-05 opens server 2: memory ran out first`).
The beat before it (`first-server-fills`) asks where the fifth database
goes; the answer is a second server, because server 1's memory is at the
E-core ceiling with 80 cores free. `four-is-the-fewest` (DCI-274, added
2026-12-26) follows the packed comparison on the same trace step: the default
fleet's 4 servers equal the volume bound on memory (3,840 GB over 1,024 GB a
server), the bound equals the count on all 72 scenario rows, and inference on
800 W is the big-item case (totals 4, watts 6). Every number the narration
quotes is read from the engine and `app/bounds.py` at import.

## Sourced, illustrative, unpublished

Sources are listed with how each was read in `sources.json`. The Installation
and Service Manual (Rev. A02) was opened and its text searched for each fact; the store and
overview pages were read through a summariser.

| Sourced (Dell) | Illustrative (this twin) | Not published on the pages read |
|---|---|---|
| One socket; E-core up to 144 cores, P-core up to 86 | Every workload's vCPUs, memory and watts | What the "R1S option" attached to the P-core line is |
| 16 DDR5 slots; 6400 MT/s 1DPC, 5200 MT/s 2DPC | The 150 W draw of an empty server | Why the E-core module list stops at 64 GB |
| Memory ceilings 1 TB (E-core, 16 x 64 GB) and 4 TB (P-core, 16 x 256 GB) | The 30 W host overhead per inference service | The full E-core SKU list beyond the four the configurator showed |
| SKUs 6780E, 6740E, 6787P, 6761P with their core counts (US configurator) | One vCPU per core (overcommit 1.0) | |
| Up to two PSUs, one required; 800 to 1800 W ratings; 1500 W AC gives 1050 W at low line | First-fit decreasing as the packing method | |
| US default: one 800 W supply, 1+0 | The floor positions of the three accelerator cards on the map | |
| Up to three 350 W L40S or 400 W H100 NVL double-width, or four 72 W L4 | The fleets themselves | |
| Up to six fans; 86.8 mm high; 31 kg heaviest build; 10 to 35 °C at ASHRAE A2 | | |

The anatomy map is a stylized mental model drawn from the manual's "Inside
the system" figures, not a photograph. No photographs are shipped.
