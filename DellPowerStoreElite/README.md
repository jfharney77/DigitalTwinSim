# DellPowerStoreElite — mixed-generation modernization digital twin

The twenty-sixth component: **Dell PowerStore Elite**, announced at Dell
Technologies World 2026 (May 19) with global availability announced for
July 2026 — a 3U appliance in three models (PowerStore 1500, 5500, 9500) on
Intel Xeon Scalable (up to 50% more cores, Dell's comparison of the new
5500 with the 3200T), DDR5, a PCIe Gen 5 fabric, 40 low-profile E3 NVMe slots
(QLC/TLC), up to 5.8 PB effective behind a 6:1 data reduction guarantee,
up to 40 front-end ports (64 Gb FC / 100 GbE), and a 200 Gb RDMA node
interconnect between the two controllers *inside* the chassis.

**The one idea: modernization without migration.** Every prior storage twin
here boots a box; this one refuses to. The trace is a *cluster join* — an
existing prior-generation PowerStore serving the estate, the Elite waking
beside it, mixed-generation clustering fusing them into one system, volumes
moving live over the cluster network one at a time (each switching its own
host paths as it arrives), the trace's workload limit lifted once everything
is across, and the old array repurposed rather than retired. The hero counter
is **`downtimeSeconds`, which exists to be 0** on every step; its companions
are `generationsInCluster` (1 → 2, exactly once, at the join) and
`iopsThousands`, which triples only *after* everything has moved — the 3x
claim is earned by the sequence, not asserted at the unboxing.

## How a volume moves (TI-140)

A volume is served by the appliance that holds it. Migration is per volume or
volume group: copy, final sync, ownership transfer, host path switch, next.
Hosts are mapped to both appliances before the first move, both front ends
serve while the volumes are split, and the network between the appliances
carries the copies, not host reads and writes. `servedByElitePct` equals
`dataOnElitePct` on every step.

The finding, from Dell white paper H18157: "After the data transfer is
complete, the host will switch paths automatically to the destination
appliance and the migration job is complete." And: volumes "are only placed on
a single appliance and do not span multiple appliances in the cluster." Dell's
URL returned HTTP 403, so the text was read from a third-party copy of the
revision dated 9/21/2020 (see `sources.json`). That one appliance does not
forward I/O for another's volume is inferred from those sentences; the paper
does not say it in those words. Nothing read says whether Elite's announced
"rebalance" differs from this migration.

Served IOPS during the move rises from 250K to 300K in proportion to the
volumes moved (every volume taken to be equally busy), and is held to 1.2x
baseline until the `cutover` phase lifts the limit. The limit is this trace's
own rule, not a PowerStore feature, and both figures are illustrative. A real
migration's copy load on the appliances is not modelled.

## Layout & commands

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ChassisView,AnatomyPage,
           CatalogPage,UseCasePage,JoinControls,JoinCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8047 background, frontend :5220
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8047`. The trace endpoint is
  `GET /api/join` returning `JoinResponse` (not `/api/poweron`).

## Signature invariants (backend/tests/test_engine.py)

- **Downtime is identically zero** on every step — the twin's reason for
  existing.
- **Service never pauses**: IOPS > 0 always and ≥85% of the starting
  baseline even at the rebalance peak.
- **The join happens exactly once**: `generations_in_cluster` is monotone
  1 → 2 with its single increment in the `join` phase; mixed-generation
  membership is the *end state*, not a transition, and the final step still
  lights prior-generation hardware (`test_the_prior_generation_is_never_evicted`).
- **The live rebalance is the unique longest stage** — the honest location
  of the cost of "no migration project" is duration, never availability.
- **3x only after the move**: steps before the `cutover` phase are pinned
  ≤1.2x baseline, from it on ≥3x with every volume on the Elite.
- **Host paths move with the volumes**: `served_by_elite_pct ==
  data_on_elite_pct` on every step, and no prose says migrated data is read
  through the prior array.
- **The mesh carries the migration**: `cluster-mesh` never lights before
  the `mesh` phase and is active on every `rebalance` step.
- **Effective capacity jumps exactly once, at the join** (the Elite pool:
  5.8 PB effective at 6:1), and is otherwise monotone.
- Elite nodes wake in `-a`/`-b` lockstep (inherited from the PowerStore
  twin); phase order `steady→power→join→mesh→rebalance→cutover→repurpose→elite`
  never regresses; the engine is pure (AST-checked).

## Geometry carries the lesson (backend/tests/test_anatomy.py)

The map is deliberately **two appliances, not one**: the prior-generation
2U array as the top band, the Elite 3U as the bottom band, and the cluster
network (Ethernet through the top-of-rack switches) drawn strictly between
them.
`test_the_generations_are_drawn_as_peers` pins both bands to the same width
(neither is a satellite of the other) with the Elite's 40-slot E3 bay drawn
larger than the prior 25-slot bay;
`test_the_mesh_sits_between_the_generations` pins the interconnect's
placement and span. No product photos ship (Elite imagery is too new for
clean licensing) — the `photo` fields are `None`, and tests require credit
only when a photo exists.

## Sources

Facts and figures follow Dell's DTW 2026 launch materials and press
coverage, carried in the anatomy's `sources`: Dell's May 19, 2026 press
release, TechTarget's in-place-upgrades analysis, StorageNewsletter's
launch summary, and DCD's announcement coverage. IOPS, capacities and
timings in the trace are illustrative, shaped by the vendor's claims (3x
performance on a 70/30 mix, 6:1 guaranteed reduction, 5.8 PB effective per
3U, reads up to 70% faster via Metadata Acceleration, up to 95% less
manual effort) and labeled as the vendor's own where it matters.

**2026-09 fact-check corrections.** (1) The 200 Gb RDMA "node interconnect"
is intra-appliance — cable-free, midplane-routed, between an Elite's two
controllers (100 Gb on the 1500; 2× 10 GbE in the prior generation) — per
StorageReview's Gen 3 review. It is not the link between appliances, so the
`cluster-mesh` region and `mesh` phase now model PowerStore's intra-cluster
Ethernet network (Dell white paper H18157), with an illustrative speed; ids
are unchanged. (2) Elite has no NVRAM drives: its write cache is
software-defined persistent memory (battery-backed DDR5 vaulted to M.2); the
`elite-nvram` region keeps its id and is relabeled. (3) The prior
generation's fabric was PCIe Gen 3, not Gen 4. (4) Dell names the models
PowerStore 1500/5500/9500; "+50% cores" is 5500 vs 3200T, 3x IOPS is 1500 vs
1200T, 3x throughput and density are 9500 vs 9200T, and the 70% read figure
was measured on a 500T running PowerStoreOS 5.0, which ships Metadata
Acceleration to every PowerStore. (5) The 1500 opens 24 of 40 bays at launch.

## Relations to other twins

- `DellPowerStore/` — the prior generation this twin joins to; its power-on
  trace is the uncompressed version of this trace's two `power` steps.
- `DellPowerScale/` / `DellPowerFlex/` — the other "growth without
  migration" arguments (no volumes / no controller); Elite is the midrange
  array's version: no forklift.
- `DellCyberDetect/` — Cyber Detect reaches PowerStore in Q3 2026; the
  catalog's resilience category points there.
- `DellCloudIQ/` — the AIOps pipeline behind the autonomous-operations
  category.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## Where the data lives and which door the hosts use (DCI-160)

On the Cluster join page the map draws three more things from each trace step:
a gauge in each drive bay for the share of the estate's volumes held there,
lines from a hosts tab to the front-end ports that serve those volumes (two
while the volumes are split; a dashed standby line to the Elite on the step
that maps the hosts), and a bar under the cluster network for served IOPS
against the starting baseline, with a tick at the 85 % floor and the downtime
figure. The Inside the cluster page and the guided tour draw the map as before.

Two trace fields carry it. Both are illustrative, like every timing in the
trace:

- `dataOnElitePct` (0 to 100) assumes the copy runs at a constant rate from the
  mesh step's clock (720 s) to the last rebalance step's (21,600 s), so the
  step between them reads (14,400 − 720) / (21,600 − 720) = 65.5 %, shown as
  66 %. It is the trace's clock, not a measured migration.
- `servedByElitePct` is the share served through the Elite's ports. It equals
  the share resident there. The repurpose step lights the prior array's ports
  again for its second job with nothing moved back.

`SERVICE_FLOOR_PCT = 85` in `engine.py` is the trace's own design rule, not a
Dell figure. The layout is `frontend/src/chassisGlyphs.ts`, tested with
`npm test` against `frontend/test/fixtures/join.json`, which
`backend/tests/test_frontend_fixture.py` keeps equal to the engine.

## How fast the copy may run (DCI-314, estimate)

`GET /api/pace` (`backend/app/pace.py`, pure) connects three things the trace
sets by hand: the 85 % service floor, the copy's speed and the copy's
duration. The panel under the trace draws it with a copy-priority slider.
`/api/join` does not read it, and the trace is byte-identical.

The model treats the prior array as one shared server of capacity μ. Hosts
keep Q I/Os outstanding and the copy runs at c MB/s, each MB/s costing k
IOPS-equivalents. Then served IOPS is `X = Q(μ − kc)/(1 + Q)`, so
`X/X0 = 1 − u` with `u = kc/μ`: the queue depth cancels. A floor on service is
therefore a cap on the copy's share of the array (85 % → 15 %), the share
sets the rate (`c = uμ/k`) and the rate sets the hours.

| Copy share | Hosts on the prior array | Copy rate | 240 TB (reduced 5:1) | 1,200 TB (unreduced) |
|---|---|---|---|---|
| 2 % | 245K IOPS | 250 MB/s | 266.7 h | 1,333.3 h |
| 8 % | 230K IOPS | 1,000 MB/s | 66.7 h | 333.3 h |
| 15 % (cap) | 212.5K IOPS | 1,875 MB/s | 35.6 h | 177.8 h |

**What this means for the trace's "hours".** The trace's clock gives the copy
20,880 s (5.8 hours). Moving 240 TB in that window needs 11,494 MB/s, which is
92 % of the array under these estimates, against a cap of 15 %. So the window
and the floor cannot both hold: at the cap the copy takes about 35.6 hours
(about a day and a half), six times the trace's window, and a week if the data
crosses unreduced. The trace's clock was always labelled illustrative and is
unchanged; read its "hours" as "the longest stage", not as a duration to plan
on. The trace also charges the copy nothing (its served IOPS never fall below
250K and rise to 300K as volumes land on the Elite); the pace model is the
prior array alone at the start of the copy.

Sourced, read 2026-12-19:

- Dell's Elite launch blog: the data reduction guarantee rises "from 5:1 to
  6:1". The 5:1 is used for the moved data. The catalog item assumed 4:1
  (300 TB, 44 h at the cap, 115 % for the window); `tests/test_pace.py` pins
  that table beside the 5:1 one.
- Dell's clustering and high availability paper (H18157.12, PowerStoreOS 5.0,
  on the Info Hub): a migration uses asynchronous replication technology, and
  sessions can be paused, resumed or deleted. It names no rate or priority
  setting and does not say whether the copy sends reduced data, so the slider
  is the model's and both cases are shown.

Estimates: μ = 400,000 IOPS-equivalents (no Dell performance figure for a
named prior model was read), k = 32 IOPS-equivalents per MB/s, the 1,200 TB
estate (the trace's own figure), that the estate reduces at the guaranteed
5:1, and the floor itself. They move the hours by large factors; the result
to keep is the structure. A real array may hold a copy back by host latency
and not by a fixed share; the model treats the two as one.

### The trace with the copy paced from the floor (`?scenario=paced-copy`)

`GET /api/join?scenario=paced-copy` (`backend/app/paced.py`, pure) replays the
join with the copy charged to the prior array. `&share=<1..15>` sets the copy's
percent of that array; left out, it is the floor's 15 % cap. `GET
/api/scenarios` lists it beside the default (`live-join`); an unknown id is a
404, and a share outside the range, or on the default trace, is a 422. The UI
reads `#scenario=paced-copy`, with `&share=N` and with `&step=N` or
`&phase=<name>`. It has a picker in the playback panel and, under the pace
panel's slider, a box that plays the join at the slider's share. The default
answer, with no `scenario` or with `scenario=live-join`, is byte-identical to
before, and the tour always plays the default (its signature step
`zero-downtime-join` and every cursor are unchanged).

- At share u the copy runs at u × 400,000 / 32 MB/s. At the cap that is
  1,875 MB/s, and 240 TB of reduced data takes 128,000 s (35.6 h); at 8 %,
  66.7 h; at 1 %, 533.3 h. The window ends that long after the mesh step
  (720 s), and the cutover, repurpose and steady steps move by the same amount
  (107,120 s at the cap).
- Hosts still on the prior array get 1 − u of their rate; moved volumes are
  served as in the default trace. Served IOPS is `250(1 − m)(1 − u) + 300m`
  thousands, rounded half up. The Elite's side is not charged.
- One step is added an hour into the copy so the dip shows (215K at the cap,
  with 3 % moved). The default's mid-copy step keeps its place in the window,
  so 66 % have moved there: 270K at the cap, 276K at 8 %, 282K at 1 %, against
  the default's 283K. The trace has 12 steps, and its `#step=` numbers are its
  own.
- Every default invariant still holds at every share: downtime 0, the 85 %
  floor, ≤ 1.2x before cutover and ≥ 3x after, the rebalance the unique longest
  stage, data only moving forward (`backend/tests/test_paced.py`).
- The catalog item expected 44 hours from 4:1; Dell's 5:1 guarantee for the
  prior generation gives 35.6. Whether the default trace's 5.8-hour copy
  should be stretched to match is the owner's call; it is not changed.
