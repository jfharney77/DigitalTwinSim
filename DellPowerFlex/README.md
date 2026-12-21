# DellPowerFlex — software-defined storage digital twin (sixteenth component)

A digital twin of **Dell PowerFlex**: shared block storage assembled out of
ordinary servers' local NVMe, running over ordinary IP. Dell has quoted the
mesh-mirrored generations (through 4.x, the scheme this trace models) from
three nodes to more than two thousand and up to 240 million IOPS. PowerFlex
5.0 (the "Ultra" release, announced May 2025, available October 2025)
replaces mirroring with dual-parity erasure coding (2+2 or 8+2, the Scalable
Availability Engine); it is greenfield only, and its spec sheet lists a
five- or eleven-node minimum and 128 storage nodes per system.

The third storage twin in this repo, and the one that argues with the other
two. PowerStore and PowerMax are controller architectures; this is what
happens when you delete the controller.

## The one idea

**There is no controller.**

PowerStore has two active-active controller nodes. PowerMax has directors in
node pairs. In both, every byte a host writes crosses a controller, so the
controller is simultaneously the performance ceiling and the failure domain
— and most of the engineering in those designs goes into making that
centrality survivable: mirrored cache, vault-on-power-loss, active-active
failover.

PowerFlex removes the centre instead. Servers contribute local NVMe; volumes
are chopped into chunks scattered redundantly across every node; clients
hold the map and address nodes directly. The metadata manager referees and
carries nothing.

The payoff arrives when a node dies. In a controller array the surviving
controller performs the rebuild — one device reading, one device writing,
hours at reduced protection. Here the lost node's data lives in fragments on
every other node, so **every survivor rebuilds a sliver simultaneously**,
reading from every other survivor. In a hundred-node pool, a hundred nodes
each rebuild a hundredth. Rebuild time *falls* as the cluster grows, which
is the reverse of how storage systems normally age.

`rebuildParticipants == nodesOnline` during a rebuild, and
`test_engine.py` asserts it.

## What it shows

- **Pool in motion** (`/`) — a pool assembled, loaded, wounded, and healed:
  nodes joining, chunks scattered, volumes presented, steady I/O, a node
  dying, the many-to-many rebuild, and full protection restored on a smaller
  cluster.
- **Inside the pool** (`/#anatomy`) — clients above, IP fabric, then a band
  of six identical servers, with the metadata manager drawn deliberately
  small in a corner. The lesson is an absence: there is no controller row.
- **Components & options** (`/#components`) — storage nodes, deployment
  topology (two-layer / hyperconverged / mixed in one pool), protection
  (mesh mirroring, erasure coding, fault sets), fabric, client access,
  metadata management, data services, lifecycle, platform integration.
- **Use cases** (`/#usecases`) — consolidating a database estate that cannot
  pause, a container platform that grows a node at a time, and replacing
  every server in the pool without a migration project.

## Run

```
./DellPowerFlex/scripts/start_all.sh   # backend :8016, frontend :5189
./DellPowerFlex/scripts/stop_all.sh
```

`start_all.sh` creates the backend venv, installs dependencies, starts
uvicorn in the background (logs to `logs/backend.log`), and runs Vite in the
foreground — Ctrl-C stops both. Then open <http://localhost:5189>.

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

Vite proxies `/api` → `http://localhost:8016`. If that port is taken,
run the backend elsewhere and point Vite at it:
`API_TARGET=http://localhost:8116 npm run dev`.

Trace endpoint is `GET /api/cluster`, returning `ClusterResponse`;
`/api/anatomy`, `/api/catalog`, and `/api/usecases` follow the same shape as
the other twins.

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order
  `off→cluster→pool→volumes→io→failure→rebuild→rebalanced→steady` never
  regresses.
- **Every surviving node rebuilds** — `rebuildParticipants == nodesOnline`
  during the rebuild, never a subset. The defining property.
- **No node is privileged** — in every step the lit node set is empty, all
  six, or all five survivors. Never an arbitrary subset, never one node
  working for the others.
- **The failed node never comes back** — recovery is redistribution onto
  survivors, not waiting for a replacement.
- **Service survives the failure** — I/O never stops and never falls below
  70% of steady. A controller array's failover would show a gap here.
- **Protection dips and fully returns** — it may fall when hardware is lost,
  and may not settle anywhere but 100.
- **The coordinator is absent from the steady data path** — the metadata
  manager is dark during ordinary I/O; it hands out the map and steps aside.
- **Building the pool is the longest stage, not repairing it** — this twin
  deliberately inverts the repo's usual pattern (R760 memory training,
  SN6000 link training, Pro Max Plus model load). The scatter is slow so the
  repair can be fast, and `cycleCost` is pinned to say so.
- Geometry carries the lesson: nodes are drawn identically, the coordinator
  must be smaller than any node, and nothing may sit between the client band
  and the node band except the fabric
  (`test_anatomy.py::test_there_is_no_tier_between_clients_and_nodes`).

## PowerFlex 5.0's erasure coding against mirroring (DCI-114)

`backend/app/protection.py` (pure) and `GET /api/protection?nodes=N` (3 to
128; the static build snapshots 6, 11 and 24). The trace's failure, rebuild
and rebalanced steps show a compare strip: the same node failure under mesh
mirroring, 2+2 and 8+2, at 6, 11 or 24 nodes.

| at 11 nodes | usable | rebuild | read | data lost on | odds of loss during it |
|---|---|---|---|---|---|
| Mirroring | 50 % | 20 min | 30 TB | 1 more failure | 1 in 130,000 |
| 2+2 | 50 % | 40 min | 60 TB | 2 more failures | 1 in 4.7 billion |
| 8+2 | 80 % | 160 min | 240 TB | 2 more failures | 1 in 290 million |

- **The law.** Rebuilding a lost strip of an N+2 stripe reads N strips, so
  one failed node's `C` bytes cost `N·C` reads, and every survivor serves
  and rebuilds at the per-node budget `b`: `T = N·C / ((n − 1)·b)`. At the
  same node count 8+2 reads and takes eight times what mirroring does, and
  rebuild time still falls as `1/(n − 1)`.
- **Still the safer rebuild.** The odds come from DCI-008's Markov chain
  (`twinkit.durability.absorb`): nodes fail independently at a 2 % annual
  rate, one rebuild runs at a time, and loss is one failure past what the
  scheme tolerates before the pool is back to full protection. 8+2's
  rebuild is 8 times longer and about 2,300 times less likely to lose data.
  Mirroring's odds do not depend on the node count (the window shrinks as
  `1/(n − 1)` while the nodes that can fail grow as `n − 1`); 8+2's barely
  move from 11 to 24 nodes.
- **Refusals.** Below its minimum a scheme's row is refused with Dell's own
  sentence: 8+2 "requires a minimum of 11 nodes", 2+2 "a minimum of five
  nodes". The spare reserve (one node's worth, Dell's default) is drawn as
  its own part of the usable bar.
- **Dell's figures:** the minimums, 50 and 80 percent usable, two disk or
  node failures tolerated, 64 KiB strips, spare capacity to rebuild a full
  node (optionally two), and that a stripe with two failed strips is
  rebuilt first. **Illustrative:** 30 TB per node, 2.5 GB/s rebuild budget
  per node, 2 % node AFR, and that every strip held data. Dell's rebuild
  page does not say how much a rebuild reads, where reconstruction runs or
  how fast it is.
- **Where it departs from the spec.** No 11-node erasure-coded trace was
  added: the anatomy draws six nodes, and a second nine-step trace needs
  prose for eleven. The comparison lives in the strip and the endpoint, and
  the six-node mirrored trace is byte-identical. The loss odds use `n − 1`
  survivors (any survivor shares chunks with the failed node), where the
  spec's table used `n − 2`, and DCI-008's chain, whose exponential rebuild
  time doubles the dual-parity figure against a fixed window. So the
  8+2-against-mirroring ratio at 11 nodes is about 2,300, not 5,000. The
  trace's own illustrative rebuild (about three minutes from failure to
  rebalanced) predates this model and was left alone.
- Tests: `tests/test_protection.py` (the fractions, minimums and refusals,
  `N·C` and `N/(n − 1)` for every scheme and node count, the spec's
  rebuild-time table, the chain against the first-order window, purity).

## A second node, a week later (TI-132)

`GET /api/cluster?scenario=second-node&fill=70|90` (`#scenario=second-node&fill=…`
in the UI; `GET /api/scenarios` lists it; `node-loss` is the default and
answers byte for byte what it did before). The mirrored pool's first loss
rebuilds in full and spends the spare. A second node dies a week later, after
that rebuild finished, so no data is lost at either fill:

| fill, of usable | after the second rebuild |
|---|---|
| 70 % | 100 % protected on four nodes |
| 90 % | 78 %: 4.5 nodes' worth of copies, 4 exist |

The line on `n` nodes is `(n - 2) / (n - 1)` of usable: 80 % at 6, 90 % at 11,
99 % at 100. `backend/app/capacity.py` (pure, exact fractions) holds the
arithmetic, `secondnode.py` the trace; a capacity bar under the map shows
data, second copies, spare, free and lost space.

- **Read from sources:** spare of one node's worth (1 / number of SDSs, Dell KB
  000219120); a 90 % default critical capacity threshold (Dell KB 000025301);
  alert thresholds are a share of non-spare capacity (Dell's Ansible module).
- **Assumed:** equal nodes; every free raw unit can take a rebuilt copy, up to
  completely full nodes. Borrowing unallocated space is reported in Dell
  Community replies only, not in a Dell document read here.
- **Illustrative:** the two fill levels, 300k IOPS per node, the second
  rebuild's I/O (scaled from the first), and the clock.
- This is the mirrored scheme (through 4.x), not 5.0's erasure coding. The 90 %
  run assumes thin volumes grew or capacity alerts were ignored.
- **Where it departs from the spec.** The step 7 sentence of the default trace
  was not reworded, because the default trace had to stay byte-identical; the
  UI puts a link to the scenario under that step instead. "I/O above zero on
  every step" holds from the first I/O step on (the pool serves nothing while
  it is being built).

## Chunk shelves on the pool map (DCI-326)

The pool page draws a small chunk layout inside the six node blocks, from the
default trace alone. It is a frontend layer (`frontend/src/chunkShelf.ts`,
pure, tested in `frontend/test/chunkShelf.test.ts`); no backend file or served
answer changed.

- **30 chunks, 60 copies.** Two chunks for each of the 15 pairs of nodes, so
  every node holds 10 copies. Each node's shelf has 12 slots, 10 filled.
- **Failure (68%).** Node 6's ten copies are hatched and their ten partners,
  two on each survivor, carry an amber ring: the only copy. The ring count is
  `round(30 x (100 - protectedPercent) / 100)`, read from the trace.
- **Rebuild (89%).** The rebuild mesh becomes ten directed arcs: survivor
  `i` sends its two single-copy chunks to survivors `i + 1` and `i + 2`. Each
  pair of survivors is used once and every survivor sends two and receives
  two. Seven arcs are solid (landed) and three dashed (in flight), and every
  survivor has finished at least one.
- **Healed (100%).** Every survivor shows 12 of 12 slots. The bar under each
  node keeps the state before the failure: 2 of 12 slots free, the 1/6 the
  pool needed so five nodes could absorb the sixth's copies.

This is a teaching layout, not PowerFlex's placement algorithm; a real pool
spreads far more chunks with a balanced, randomised placement, and the page
says so. The layout's own share after one loss is 66.7% protected against the
engine's 68%; both give 10 of 30, and a test pins that. The shelves are drawn
for the one-node trace only, not for "A second node, a week later", and not in
the guided tour.

## Honesty notes

- Six nodes are drawn; a real pool runs from three to past two thousand,
  which is the scale at which many-to-many rebuild stops being a nicety.
  Layout is a stylized mental model.
- IOPS, protection percentages, and timings are illustrative but plausible;
  favor a correct mental model over measured numbers (project scope
  guardrail).
- The only shipped visual is `frontend/public/powerflex-pool.svg`, a
  self-contained schematic drawn for this project with an honest credit line
  — not a Dell product image.

## Sources

- [Dell KB 000219120: PowerFlex, how to calculate spare capacity](https://www.dell.com/support/kbdoc/en-us/000219120/powerflex-how-to-calculate-spare-capacity)
- [Dell KB 000025301: exceeding the critical capacity threshold](https://www.dell.com/support/kbdoc/en-us/000025301/exceeded-critical-capacity-threshold-impact)
- [dell/ansible-powerflex: storage pool module (alert thresholds exclude spare)](https://github.com/dell/ansible-powerflex/blob/main/docs/modules/storagepool.rst)
- [Dell Community: PowerFlex spare and RAID1 (community replies, not documentation)](https://www.dell.com/community/VxFlex-OS-ScaleIO/Question-on-PowerFlex-Spare-and-Raid1/td-p/7814475)
- [Dell PowerFlex — software-defined infrastructure](https://www.dell.com/en-us/shop/powerflex/sf/powerflex)
- [Dell PowerFlex 4.5.x technical overview — rebuild](https://www.dell.com/support/manuals/en-us/scaleio/flex-software-to-45x/rebuild)
- [Introducing Dell PowerFlex 5.0 Ultra (WWT)](https://www.wwt.com/blog/introducing-dell-powerflex-5-dot-0-ultra-a-new-era-in-software-defined-storage)
- [Dell PowerFlex 5.0 specification sheet](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/powerflex-5-0-specification-sheet.pdf)
- [Dell PowerFlex 5.0.x technical overview — rebuild](https://www.dell.com/support/manuals/en-us/scaleio/flex-software-to-5x/rebuild?guid=guid-8b5446ad-cb83-454a-b6db-d385e707fe2d&lang=en-us)
- [Dell PowerFlex 5.0.x technical overview — erasure coding](https://www.dell.com/support/manuals/en-us/scaleio/flex-software-to-5x/powerflex-erasure-coding?guid=guid-ef733bab-fe61-4c70-a063-41886438868a&lang=en-us)
- [End storage tradeoffs at scale with PowerFlex (Dell blog, September 2025)](https://www.dell.com/en-us/blog/end-storage-tradeoffs-at-scale-with-powerflex/)
- [Dell refreshes storage lines (Blocks & Files, September 2025)](https://blocksandfiles.com/2025/09/24/dell-refreshes-power-storage/)
- [Dell Technologies PowerFlex (Wikipedia — the 3 to 2,000+ node, 240 million IOPS figures)](https://en.wikipedia.org/wiki/Dell_Technologies_PowerFlex)

The May 2026 Dell data-center press release previously cited here does not
mention PowerFlex and was removed.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
