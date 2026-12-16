# DellPowerEdgeR9825 — consolidation digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge R9825**: a 3U, two-socket, air-cooled server on AMD's
6th-generation EPYC processors (code name Venice, 9006 series, SP7 socket),
with up to 256 cores per processor and 512 in the box, 32 DDR5 slots (up to
8 TB), up to 32 E3.S Gen6 NVMe drives and up to eight PCIe Gen6 slots. Its
sibling, the **R9815**, is the one-socket 2U version (up to 256 cores).

**Status: announced, not confirmed shipping.** Dell announced both at Dell
Technologies World on May 19, 2026 and said they would be available in 2H
2026. Dell's product pages for both exist and list specifications, but show
no price and offer only a sales contact. The copy says "announced" and
"Dell said 2H 2026" throughout.

The one idea: **consolidation, and the arithmetic is the argument.** Dell's
headline for the 18th generation is 13-to-1 consolidation. The twin takes the
number literally and draws it: thirteen older 2U two-socket servers on the
left, one R9825 on the right, at the same scale. The trace is not a power-on.
It is the project: rack the server, bring it up, check the sum, move a pilot,
move the rest, keep the old row powered as the way back, power it off, pull
it out. A ledger runs under every step.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{NodeView,AnatomyPage,
           CatalogPage,UseCasePage,ConsolidateControls,ConsolidateCounters,
           LevelControl,ScenarioPanel,FaultCounters}.tsx
           public/r9825-consolidation.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8074 background, frontend :5247
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8074`. Trace endpoint is
  `GET /api/consolidate` returning `ConsolidateResponse` (the trace plus an
  `arithmetic` block with the sums it is computed from). Pages: `/` (trace),
  `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus
  `#phase=<name>` / `#step=N` deep links.

Phases: `legacy → rack → power → post → join → pilot → migrate → soak →
retire → reclaim → consolidated` (eleven steps, one per phase).

Counters on `ConsolidateState`, all computed from a per-step plan
(`engine.plans()`: workloads held by each old server, which old servers are
powered, how many are pulled, workloads on the new server, the new server's
state):

- the workload ledger `workloadsOnOld + workloadsOnNew + workloadsStranded =
  workloadsTotal` (104), with the hero counter **`workloadsStranded`**, which
  exists to be 0;
- **`oldServersRetired`** (0 → 13), counting servers both drained and off;
- `plannedRestarts`, `oldServersPowered`, `coresOnlineNew` (0 → 512),
  `coresCommittedNew` (0 → 416);
- the power ledger `oldWatts + newWatts = totalWatts`;
- `rackUnitsOccupied` (26 → 29 → 3).

Key invariants (enforced in `backend/tests/`):

- **No workload is ever stranded.** `workloadsStranded` is 0 on every step.
  It is `stranded(plan)`: workloads on a powered-off old server plus any the
  two sides do not account for. A test shows it returns 8 for a server
  switched off loaded, and 1 for a workload lost or duplicated in transit.
- **The ledger closes** on every step, and workloads only move one way.
- **Retired means drained and off.** `retired(plan)` is 0 for a drained row
  that is still powered and 0 for a dark row that is still loaded. The trace
  reads 0 until the `retire` step and 13 from then on. No server is pulled
  from the rack before it is retired.
- **The row fits by core count alone.** 13 × 32 = 416 ≤ 512, counting a new
  core as exactly one old core. `servers_that_fit(512, 32) == 16`.
- **A dense old row does not.** `servers_that_fit(512, 56) == 9`: against
  two 28-core processors per old server, 13 to 1 needs each new core to do
  about 1.4 times the work of an old one. Pinned, and said in the copy.
- **One planned restart per workload.** `plannedRestarts == workloadsOnNew`
  on every step and ends at 104.
- **Committed cores never exceed cores online**, and nothing lands before
  the `post` step brings 512 cores up.
- **Power and space rise before they fall.** Total watts peak above the
  starting draw during the overlap and drop below half of it only at
  `retire`; rack units go 26 → 29 and return to 3 only at `reclaim`.
- **The bulk move is the longest stage** — unique max `cycleCost`, and the
  longest span in illustrative hours. The honest cost of a consolidation is
  the move, not the sum.
- **Lighting follows the plan** — old servers are lit exactly while
  powered, the network exactly while the two sides are joined, the new
  server only once it has power.
- **Geometry carries the lesson** (`test_anatomy.py`): thirteen identical
  old servers in one column at a two-rack-unit pitch; the R9825's footprint
  drawn at the same scale, 3/26 of the column's height, as wide as an old
  server and on the same floor line; the network strictly between the two
  sides; inside the server, drives, fans, processors and memory, then the
  rear, in airflow order; each processor between two memory banks and drawn
  larger than any one old server.

## What the map draws from the trace

With a trace step, `NodeView` also draws (helpers in
`frontend/src/nodeGlyphs.ts`, tested by `npm test`): one pip per workload, in
its old server or in a tray beside the R9825 footprint, with a 450 ms stop on
the network when the trace steps forward; a 16 x 16 core grid on each
processor, filled with the committed cores; the empty, powered old row dashed
with an ember and labelled `WAY BACK` with its watts; retired servers dark,
pulled servers faded; and a rack-unit ruler (26, 29, 3). The per-server
figures are the trace fields `oldPerServer` and `oldPoweredPerServer`. The
anatomy page passes no step and draws the map alone.

## A fault after the consolidation (TI-116)

`backend/app/scenarios.py` (pure) starts where the project ends. The picker on
the trace page, `GET /api/scenarios` and `GET /api/consolidate?scenario=<id>`
(404 for an unknown id), `#scenario=<id>&dimm=128&phase=<name>` in the UI.
Phases `running -> fault -> restart -> degraded -> repaired`.

- `lone-server-fails` (13 to 1): 104 workloads down until the repair, and
  nowhere to start them. It takes 256 GB DIMMs to have held them at all, so
  `dimm` is ignored here.
- `one-of-two-fails` (13 to 2), `dimm=256` (default): 52 down, all restarted on
  the survivor (416 of 512 cores, 4,992 of 8,192 GB).
- The same with `dimm=128`: 33 restart, 19 stay down until the repair, because
  4,096 GB / 48 GB allows 85. 172 cores are free.

The default trace is unchanged. The ledger is the engine's: `workloadsDown`
equals `workloadsStranded`. Assumed, and said on screen: shared storage (with
local disks nothing restarts), 48 GB a workload (384 GB / 8, illustrative), no
memory overcommit or hypervisor reserve, a failed server drawing nothing, and
illustrative hours. Restarts are cold; no live migration is shown. No new
source. The second R9825 is a glyph on the map, not an anatomy region.

## How long to keep the way back

`backend/app/fallback.py` (pure) treats the trace's 168-hour soak as a
decision: `J(T) = c_h T + L p exp(-T/theta)`, lowest at
`T* = theta ln(L p / (theta c_h))`. At the defaults (c_h $0.585 an hour, L
$40,000, p 5 %, theta 72 h) the best hold is 277.9 h and costs $204.7 in
expectation, against $292.2 for 168 h and $2,000 for retiring at once. A
Lomax (shape 1.5) heavy tail with the same median is the dashed alternative
(353 h). A second clock, off but racked (L_cold $10,000, rack space $0.50 an
hour), switches off at 178 h and pulls at 269 h. Every input except the idle
draw and the trace's hold is illustrative, and the idle draw rests on this
twin's illustrative 250 W a server. `GET /api/fallback` answers the defaults;
`POST /api/fallback` takes the reader's figures. The panel is on the trace
page (`#fallback`).

Tour: seven beats, 202 s, signature step `thirteen-off-none-stranded`,
pinned to the trace step labelled "Thirteen old servers powered off, none
holding a workload".

## Where research changed the brief

- **"Workloads interrupted = 0" was dropped as the hero counter.** The
  natural old row for Dell's baseline is Intel, the R9825 is AMD, and
  mainstream hypervisors do not live-migrate a running virtual machine
  across processor vendors. An honest trace therefore has one planned
  restart per workload. The hero became the ledger (`workloadsStranded`,
  computed) and the retired count; the restarts are a counter of their own.
- **13 to 1 is Dell's number, not a derived one.** The brief suggested a row
  of old servers; Dell's release gives the ratio as 13-to-1 for the 18th
  generation as a whole, not for the R9825 specifically, and trade coverage
  attributes the baseline to Dell's 14th generation. The twin adopts 13 and
  shows for which old builds a plain core count supports it.
- **"Up to 256 cores per socket" is confirmed** by Dell's R9825 product
  page (up to 256 per processor, 512 total). Dell's press release words it
  as "up to 256 cores per system" for the pair of models; the twin follows
  the product page and notes the difference in the catalog.
- **The failure domain is part of the answer.** One server carrying a row
  is one point of failure, so the copy and all three use cases end at 13 to
  2, not 13 to 1.

## What is sourced and what is not

Sourced (URLs in the anatomy `sources`):

- Dell's R9825 product page: two 6th Gen AMD EPYC 9006 (SP7) processors, up
  to 256 cores each; 32 DDR5 slots, 8 TB RDIMM at up to 8,000 MT/s or 4 TB
  MRDIMM at up to 12,800 MT/s; up to 16 or 32 E3.S Gen6 NVMe (983.04 TB
  listed for 16); PERC H975i/H965i; BOSS-N1/N2; up to eight PCIe Gen6 x16
  slots; OCP 3.0; up to two 675 W double-wide accelerators in a
  single-processor configuration; Titanium supplies from 1,500 W to
  3,200 W and a 1,400 W -48 V DC unit; up to five hot-swap fans, optional
  direct liquid cooling; iDRAC with Redfish and RACADM; 3U, 131.3 mm,
  about 875 mm deep, 42.64 kg.
- Dell's R9815 product page: one processor, up to 256 cores, 16 DDR5 slots
  (4 TB RDIMM), up to 24 E3.S drives, up to four fans, 2U, 86.8 mm.
- Dell's May 2026 press release, read in Al Bawaba's reprint: "up to 70%
  better performance" and "13-to-1 consolidation" for the 18th generation;
  the R9825/R9815 paragraph, including "without requiring liquid cooling or
  data center retrofits".
- ServeTheHome: 2U and 3U, 512 cores in 3U, second half of 2026.

Vendor claims, labelled as Dell's: 13-to-1 consolidation and 70% better
performance. The footnotes that define them were not in any source read.

The twin's own, labelled illustrative in the copy:

- The whole old row: 32 cores per server (two 16-core processors), eight
  four-core workloads each, 400 W loaded and 250 W idle.
- Every R9825 wattage (15 W standby, 600 W idle, 3 W per committed core,
  about 1,850 W loaded). Dell lists no processor model numbers or power
  ratings.
- Every duration, and the order of the project (pilot, waves, a week's
  soak).
- The 384 GB per old server used in the memory discussion.
- The counting rule that one new core equals one old core. It is
  deliberately conservative and is not a performance claim.

Not published in the sources read, and said so in the copy:

- The server build and workload behind Dell's 13-to-1 figure.
- Processor model numbers, core-count options below 256, and TDP.
- The iDRAC version on the R9825, and whether it sits on a DC-SCM card as
  in the R770.
- Which slots and risers remain in the single-processor configuration.
- Price and order status. Shipping is not confirmed.
- The capacity Dell's page prints for the 32-drive bay ("1.96 TB") looks
  like an error and is not quoted.

Sources not opened:

- Dell's own newsroom copy of the May 19, 2026 press release (read as a
  reprint instead).
- SiliconANGLE's coverage attributing the 13-to-1 baseline to the 14th
  generation: read only as a search-result summary. It is listed in the
  anatomy sources with that caveat.

Cross-references: `DellPowerEdgeR770/` (what one server does between AC and
an operating system, which this trace compresses into two steps),
`DellPowerEdgeR7725/` (the previous AMD generation, and CXL as another way
to add memory), `DellPowerEdgeM9825/` (the same Venice generation at rack
scale, in liquid, for halls that can take it), `DellPowerEdgeR760/` (the
kind of server a row like this is made of), `DellIDRAC/`, `DellPERC13/`,
`DellPowerStore/` (where the virtual machines' disks live), `DellIR7000/`
and `PhysicsCDU/` (the loop behind the liquid option).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
