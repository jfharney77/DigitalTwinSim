# DellPowerScaleF910: a denser node that cannot join the old pool

Same architecture as the other twins in this repo, applied to the **Dell
PowerScale F910**: a 2U all-flash scale-out NAS node built on the PowerEdge
R760 chassis, with 24 NVMe SSD bays, two Intel Xeon 6442Y processors, 512 GB
of DDR5, a 32 GB SDPM journal on dual battery backup units, and OneFS 9.8 or
later. It is the densest of Dell's current all-flash nodes (F210, F710,
F910).

The one idea: **a cluster grows one node pool at a time, and only compatible
nodes join a pool.** The trace adds three F910 nodes to a running cluster of
four F600 nodes. They join the cluster but not the F600 pool, because Dell
names only the F900 as the F910's pool-compatible platform. Three like nodes
are the minimum for a pool, so they form a second one. A SmartPools file pool
policy then names that pool for `/ifs/ai/training`, the SmartPools job moves
the directory's 90 TB with every file open, and the namespace is the same one
file system before and after.

The parent twin, `DellPowerScale`, says growing is adding a node. This twin
adds the qualification it leaves out: a different kind of node arrives as a
pool, three at a minimum, and data reaches it by policy.

```
backend/   app/{models,anatomy,engine,scenarios,catalog,usecases,leveling,tour,viz,heal,
           move_plan,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ClusterView,AnatomyPage,
           CatalogPage,UseCasePage,ExpandControls,PoolCounters,LevelControl,
           HealCard,MovePlanner}.tsx
           src/{stripeGlyphs,healGauge,movePlanStrip}.ts (pure; `npm test` runs test/)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `scripts/dev.sh DellPowerScaleF910` (backend :8116, frontend :5289).
- Backend tests: `python3 -m pytest -q -p no:cacheprovider DellPowerScaleF910`
  from the repo root.
- Frontend: `cd frontend && npm run build`. Browser: `scripts/smoke.sh DellPowerScaleF910`.
- Trace endpoint: `GET /api/expand?scenario=three-nodes|single-node&level=`
  returning `ExpandResponse` (scenario, trace, `viz`). `GET /api/scenarios`
  lists both; an unknown id is a 404. Pages: `/` (trace), `#anatomy`,
  `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>`,
  `#step=N`, `#scenario=<id>` deep links.

Phases, default trace: `running → rack → join → pool → policy → move → tiered`
(seven steps). Counterfactual (`single-node`): `running → rack → join →
stranded` (four steps): one F910 joins, cannot form a pool alone, stays
unprovisioned and not writable, and adds no usable capacity.

State on `ExpandState`: per-pool `nodePools` (model, compatibility class,
node list, provisioned, drives per node, drive size, raw, usable, used,
percent), `placements` (directory, pool, TB), `moves` (policy, source and
target pool, selected and moved TB), node counts (cluster, provisioned,
unprovisioned), `pools`, `namespaces`, `pathsChanged`, the capacity ledger
`usedF600Tb + usedF910Tb = usedTb`, `usableTb` and `usedPercent`.

## The heal line and the move planner

Two questions the trace does not ask are answered on their own routes, so
the trace and its golden are unchanged.

- **Can a pool lose a node and heal?** (`GET /api/heal?scenario=&level=`,
  `app/heal.py`, DCI-319.) At the twin's +2d:1n bound a pool of N nodes with
  raw space R has R(N-2)/N usable after losing a node: the heal line,
  (N-2)/(N-1) of usable space. The F600 pool's line is 122.88 TB, so the
  trace starts 27.12 TB over it and the policy move is what brings the pool
  under (12.88 TB under at 40 TB moved, 62.88 TB settled). The F910 pool's
  line is 368.64 TB, 50%. The map draws each pool's fill under its bar with a
  tick at the line; the telemetry panel and a card under the charts carry
  the figures. The one-node scenario never gets under the line.
- **When can the 90 TB move run?** (`GET /api/move-plan?start=&target=&level=`,
  `app/move_plan.py`, page `#planner`, DCI-243.) A share-and-queue estimate:
  the job takes a share of a 12 GB/s write-bound bottleneck, readers see
  `ln(100) S / (1 - load - share)` at the 99th percentile, and each hour runs
  the highest impact level that keeps a target. From 22:00 at 5 ms that is
  MEDIUM all night, done at 04:56. Derivation, proof and deviations:
  [`spec_move_schedule.md`](spec_move_schedule.md). An independent
  implementation is `tools/f910_move_schedule.py`. The page offers start
  hours 20, 22 and 0 and targets 4, 5 and 8 ms, which are the snapshots
  `frontend/static.json` lists for the hosted build.

## Invariants (enforced in `backend/tests/`)

- **Used bytes are conserved across the policy move** (both scenarios, every
  step): the two pools sum to the 150 TB in the namespace, placements sum to
  each pool's used TB, and the move moves something (0, 40, then 90 TB).
- **A provisioned pool never has fewer than three nodes.**
- **Nodes of different compatibility classes never share a pool.**
- **The namespace path set is unchanged by expansion**: one namespace, the
  same four paths, `pathsChanged` 0 on every step.
- **Joining the cluster is not joining a pool**: the `join` step has the
  F910s as members with zero provisioned nodes and unchanged usable capacity.
- **Capacity grows only when a pool is provisioned**, and raw capacity is bays
  times drive size; usable is raw times (N-1)/N, checked at its limits.
- **No pool is overfull**; only a provisioned pool named by a policy receives
  data.
- **One node adds nothing**: the counterfactual ends with one unprovisioned
  node, one pool and the starting usable capacity; the default trace never
  strands a node.
- **The move is the longest stage** (unique max `cycleCost`), and the clients
  and namespace are lit while data moves; a node is never lit on the cluster
  map before it joins.
- **Prose quotes the state**: every figure the step text quotes is the one
  the state carries, and every step is authored at levels 1, 3 and 5.
- **The heal line is the survivors' usable space** (`test_heal.py`): rebuilt
  from the engine's own usable fraction, margin = line - data on every step
  of both scenarios, the share rises with the node count, and the trace
  gains no key.
- **The planner never runs a level over the target** (`test_move_plan.py`,
  seeded random profiles), greedy finishes no later than any admissible
  schedule, more client load never shortens a plan, and every figure agrees
  with `tools/f910_move_schedule.py`, including a simulated queue.
- Shared trace invariants, determinism and engine purity (`twinkit.testing`).
- Geometry (`test_anatomy.py`): the namespace bar is the only cluster region
  spanning both pools; each pool bar sits over its own nodes only; the policy
  sits between the pools; the 2U F910 is drawn taller than the F600; the
  opened node has 24 identical bays in one row; the R760 lineage is named and
  linked; every cited source is in `sources.json`.

Tour: eight beats, 246 s, signature step `joins-the-cluster-not-the-pool`,
pinned to the trace step labelled "Three like nodes form a second node pool".
The question sits on the beat before it (`in-the-cluster-in-no-pool`), and its
correct answer is the second pool the trace forms.

## What is sourced, what is illustrative, what is unpublished

Sourced from Dell pages read for this build (quotes in `sources.json`):

- **PowerScale All-Flash F210, F710 & F910** (InfoHub, 20 Oct 2026): 2U,
  based on the PowerEdge R760; 24 NVMe SSDs; two Xeon 6442Y (2.6 GHz, 24
  cores); 512 GB DDR5 (16 x 32 GB); 1 x 32 GB SDPM journal, dual BBUs; front
  end 2 x 100 GbE or 25 GbE, back end 2 x 100 GbE; OneFS 9.8 minimum; "A
  minimum of 3 nodes is required to create a new node pool"; "The F910 is
  node pool compatible with the F900"; F600 clusters are not pool-compatible
  with the F710; density per rack unit F910 360 TB, F710 307 TB, F600 245 TB.
- **PowerScale F910 product page**: drive sizes 3.84 and 7.68 TB (TLC), 15.36
  and 30.72 TB (QLC); raw node capacity 92 TB to 2.9 PB; 3 to 252 nodes; dual
  redundant 1,400 W supplies; maximum 877 W at 25 °C and 913 W at 35 °C per
  node.
- **Storage Tiering with PowerScale SmartPools** (H8321.29): node pools are
  equivalence classes of like nodes; nodes stay unprovisioned and not
  writable until the minimum like-node membership is met; a file sits whole
  within one pool; path-based policies take effect for new writes with no job
  run; the SmartPools job runs daily at 10 p.m. by default, keeps all data
  available, leaves no stubs; default protection +2d:1n.
- **OneFS Operating System** (H04609.29): one file system; 3 to 252 nodes.

Read on 2026-12-19 for the heal line and the planner:

- **Storage Tiering with PowerScale SmartPools**: impact policies Low "10
  percent or less", Medium "30 percent or less", High "maximum amount" of
  Job Engine allocated resources; the SmartPools job defaults to 10 p.m.
  "with a low impact policy"; Virtual Hot Spare defaults to one virtual
  drive, with writes denied into the reserve.
- **PowerScale OneFS Best Practices**: 15 to 20% free space for clusters of
  3 to 7 nodes, because "a full smartfail of a node in smaller clusters may
  require more than one node's worth of space"; FlexProtect alone runs in
  degraded mode and other jobs pause; run SmartPools off-hours.
- **High Availability and Data Protection with PowerScale**: OneFS "will
  attempt to use an equivalent mirrored layout if there is an insufficient
  stripe width"; three nodes per pool for the F910.

Illustrative (labelled so in the UI):

- The F600 nodes' drive count and size (8 x 7.68 TB). No page read states
  the F600's bays.
- The F910 drive size chosen (15.36 TB, one of Dell's four), and so 368.64 TB
  raw per node.
- The directory tree and its sizes (90, 25, 20, 15 TB; 150 TB total), the
  40 TB mid-move figure, and every duration.

The twin's own derivation:

- **Usable fraction (N-1)/N at +2d:1n.** Two parity units per stripe and one
  node's loss tolerated means at most two units per node, so a stripe is at
  most 2N units, two of them parity. It is an upper bound: it ignores
  metadata mirrors, the virtual hot spare, reserve space and the narrower
  stripes small pools really get. 184.32 TB and 737.28 TB usable follow from
  it.
- **The stripe and what one more node buys.** Each pool state carries one
  stripe, 2N-2 data units and 2 parity (F600 pool 6+2, F910 pool 4+2), and
  `nextNodeUsableTb`, the difference of two usable figures: 368.64 TB for the
  F910 pool, a node's whole raw size. The map draws the stripe as two cells
  under each node and, on `pool` and `tiered`, a dashed "+1 node" ghost. The
  first use case tables three to six F910 nodes (1.50, 1.33, 1.25, 1.20 TB raw
  per usable TB). All upper bounds, before metadata and reserve.
- **Assumption: the stripe stops widening at 16+2, nine nodes**
  (`MAX_WIDENING_NODES`). Past it the twin states no stripe and no next-node
  figure. A search summary of the OneFS 7.2.1 administration guide gave 4+2 at
  three nodes, 6+2 at four and a 16+2 ceiling; the guide itself did not load,
  and no current Dell table was read. `usable_fraction` still returns (N-1)/N
  above nine nodes, where it overstates; no pool in the twin has more than
  four.
- **Assumption: these pools run +2d:1n.** It is the default. Dell's
  best-practices article says hybrid schemes suit dense all-flash nodes such
  as the F910; what OneFS suggests for this pool was not found.
- **The F600 and F910 as different compatibility classes.** Dell names the F900
  as the F910's only pool-compatible platform and says F600 clusters need a
  separate pool for the F710; no page read states an F600 and F910 rule
  directly. The twin treats "not named" as "not compatible" and says so.

- **The heal line** R(N-2)/N. A best case: no metadata, no reserve. Dell's
  default one-drive hot spare is not subtracted, because Dell describes it
  as space re-protection uses. A three-node pool is left with two nodes,
  where Dell says OneFS may mirror and gives no capacity, so the F910 pool's
  50% may be too generous. The ten-node row is 88.9% by (N-2)/(N-1) and
  90.0% if the stripe stops at 16+2.
- **Every rate in the move planner**: 4 GB/s read per F600 node, 6 GB/s
  write per F910 node, a 0.5 ms read, client load of 0.10, 0.30 and 0.45 by
  time of day, HIGH as 0.6, a six-hour rebuild. Assumptions, listed on the
  page. With a burstier read (hyperexponential, cv2 = 4) a 5 ms target is
  met at no load, so "MEDIUM by night" holds only for exponential reads.

Not published, or not found on the pages read: power and capacity of the
F600 nodes as drawn; any condition on the F900 pairing; a current
protection-overhead table. The F910 spec sheet PDF (h15963) returned HTTP 403 and was not read.

What the model leaves out: inline data reduction (on by default on all three
platforms), metadata and spare space, the extra space a file takes while it
moves, policy transfer limits, and client writes during the trace (file data
is held at 150 TB so the ledger can be read).
