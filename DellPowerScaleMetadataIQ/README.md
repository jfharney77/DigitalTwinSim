# DellPowerScaleMetadataIQ — off-cluster metadata index digital twin

A digital twin of **Dell PowerScale MetadataIQ**, a OneFS feature introduced
in release 9.10 (shipped 10 December 2024). Each PowerScale cluster exports
file system metadata, on a schedule, to an **Elasticsearch** index that runs
on a separate Linux host, with **Kibana** in front of it. One index can hold
several geographically separate clusters, which is why Dell calls it a global
metadata catalog. It is shipping software: part of OneFS, updated through
OneFS 9.15.

## The one idea

**The question never walks the file system.** Without an index, a question
about files (which, where, how old, which owner ID) is answered by mounting a
cluster and opening every directory. With MetadataIQ the clusters export
their metadata first, so the question is put to the index and no directory is
opened on any cluster to answer it.

`directoriesWalkedByQuery` is the hero counter and exists to be 0. It is
computed, not typed in: the anatomy carries the path as a directed graph, the
engine follows the `ask` hops from the client, and the counter is the
directory count of every cluster that walk reaches, which is none. Handed a
reach that includes a cluster's file system, the same function returns that
cluster's directories; that is the 60 million a tree walk would open.

The costs are in the trace, not hidden:

- **The first build ships everything.** The first cycle has no earlier
  snapshot, so its changelist is every entry: 1,610 million across three
  clusters, 786,135 batches, 310 minutes for the largest cluster. It is the
  unique longest stage.
- **The cluster does make one full pass.** `clusterFullPasses` goes 0 → 3 at
  the baseline and never rises again. The walk is not abolished; it is done
  once, by the cluster's Job Engine, on the cluster's schedule, and not by
  any question.
- **The index is never current.** `indexAgeMinutes` is `null` until an index
  exists and positive ever after: it reflects a snapshot, and a snapshot is
  at least one cycle old by the time it lands. On the trace's 30-minute
  schedule the age runs between 4 and 34 minutes. The question is asked late
  in the interval on purpose; the answer is 28 minutes old.

| Cluster (illustrative) | Path | Entries | Directories | First build | Changes/min |
|---|---|---|---|---|---|
| ams-prod, Amsterdam | /ifs/data | 420 M | 20 M | 140 min | 5 K |
| aus-media, Austin | /ifs/media | 260 M | 10 M | 87 min | 8 K |
| sgp-archive, Singapore | /ifs | 930 M | 30 M | 310 min | 2 K |

## What it shows

- **Index and query** (`/`) — the trace: no index, configuration, the first
  snapshot, the first full build (two steps), a scheduled cycle (two steps),
  drift, the question, the answer, steady state. Endpoint `GET /api/index`.
- **The metadata path** (`/#anatomy`) — three clusters, each drawn as path →
  snapshot pair → changelist job → transfer services; the network strip; the
  Elasticsearch index, Kibana and the client; and the tree walk drawn dashed
  along the bottom and never lit.
- **Components & options** (`/#components`) — OneFS release, what is indexed,
  snapshots, change detection, cluster services, schedule and freshness,
  network link, the index, asking, and what the index replaces and does not.
- **Use cases** (`/#usecases`) — cold data across three sites, a usage report
  by owner and group, and choosing what to move before a migration or an AI
  project. Below the build sheet, **Size the index** (`/#usecases/sizing`,
  `GET` or `POST /api/sizing`).
- **Guided tour** (`/#tour`, `/#tour/<stepId>`) — nine beats; the signature
  step is `question-never-walks`.

Deep links: `#phase=<name>` and `#step=N` open the trace at that point, and
`#scenario=<id>` (alone or with `&phase=`) opens an index-lost scenario or
`bulk-acl`.

## Sizing the index

`backend/app/sizing.py` (pure) turns a document count into disk, primary
shards and the fewest data nodes. **The outputs are estimates, not a Dell
recommendation.** Decimal units: 1 GB = 1e9 bytes.

    primary = documents x bytes per document
    disk    = primary x (1 + replicas) / (1 - headroom)
    shards  = ceil(primary / target shard size)

| Input | Default | Unit | Basis |
|---|---|---|---|
| Documents | 1,610,000,000 | documents | the engine's cluster list, one per entry (illustrative clusters) |
| Bytes per indexed document | 500 (200 to 1,500) | bytes of primary index | **assumed**, unmeasured, the weakest number here |
| Replicas | 1 (0 or 1) | copies besides the primary | assumed; also Elasticsearch's default |
| Target shard size | 50 (10 to 50) | GB | Elastic's shard sizing guidance, top of its range |
| Disk headroom | 25 (0 to 90) | percent left free | **assumed** |

Fixed figures: 200 million documents per shard (Elastic's guidance), a hard
limit of 2,147,483,519 documents per shard (Elastic, Lucene's limit), 8 shards
and 20 GB (Dell's paper: an example setting and a "20+GB is recommended").

At the defaults: 805 GB primary; 101 GB and 201 million documents per shard on
8 shards, over both of Elastic's limits; 17 shards at 50 GB (9 would satisfy
the document limit alone); about 2.1 TB of disk; two data nodes at least; one
shard alone would be 75% of the hard limit. 20 GB would allow about 12 bytes a
document. The 310-minute rebuild assumes the index host keeps up, which the
planner does not model. Nor does it model memory or processors.

Changing the shard count copies the index: a split (the new count a multiple
of the old) or a reindex. Dell's CLI synopsis lists `--nshards` with no
description; this twin does not claim what changing it does on a cluster.

The default plan is a `GET`; a moved slider sends a `POST`, so the hosted
static site can answer it with the same `sizing.py` in the browser.

## Losing the index host (DCI-245)

`backend/app/indexhost.py` (pure) starts where the main trace ends and fails
the index host's disk. `GET /api/scenarios` lists the ids;
`GET /api/index?scenario=<id>` serves the trace plus an `indexHost` table, and
an unknown id is a 404. The main trace is unchanged.

| Scenario | Setup | Minutes with no index |
|---|---|---|
| `index-lost` | one host, no backup | 310, the engine's first build, as a floor |
| `index-lost-restore` | one host, index snapshot kept elsewhere | 27 (11 to 81) |
| `index-lost-replica` | two data nodes, one replica | 0 |

Invariants (`test_indexhost.py`): `directoriesWalkedByQuery` is 60 million
exactly while the index is empty and 0 otherwise; the gap equals
`recovery_minutes(mode, bytes)`; documents equal the entries at the snapshot
the index reflects; the first step matches the main trace's last.

Sourced (Elastic): a replica never shares a node with its primary; a one-node
cluster recovers lost indices from a snapshot; a two-node cluster tolerates
losing one particular node and not the other, so a third master-eligible node
is advised. Assumed: 200, 500 and 1,500 bytes a document (the planner's range),
a 0.5 GB/s restore, and a backup taken right after the last cycle. Not
modelled: finding a replacement host, how a cluster is told to export from
nothing, and how long a returning node takes to refill its replica.

## What the index cannot see, per cluster (DCI-370)

The trace's counter is fleet-wide: `changes_not_in_index = change rate ×
index_age`. The trace page's map draws the same product per cluster, from
what `/api/index` already serves (the ledger's rates and each step's age), so
no served answer changed.

- **A wedge on each cluster's path block**, labelled in thousands. Its area
  follows the count on one scale for the whole trace: the full wedge (dashed
  outline) is the most any one cluster ever holds, 2,656 thousand on
  aus-media at step 5, when the index is 332 minutes old. The largest wedge
  is marked "most unseen".
- **An age clock on the index block.** One turn is an hour, and a tick marks
  the youngest the index gets in the run (4 minutes), so it never reads 0.
- **First-build bars on the changelist blocks**, on the two baseline steps:
  140, 87 and 310 minutes, with the slowest marked "sets the wait".

| Step | Index age (min) | ams-prod (5 k/min) | aus-media (8 k/min) | sgp-archive (2 k/min) | Fleet |
|---|---|---|---|---|---|
| 4 first build done | 310 | 1,550 k | 2,480 k | 620 k | 4,650 k |
| 5 second snapshot taken | 332 | 1,660 k | 2,656 k | 664 k | 4,980 k |
| 6 after a cycle | 4 | 20 k | 32 k | 8 k | 60 k |
| 7 drift | 26 | 130 k | 208 k | 52 k | 390 k |
| 8 question | 27 | 135 k | 216 k | 54 k | 405 k |
| 9 answer | 28 | 140 k | 224 k | 56 k | 420 k |
| 10 steady | 4 | 20 k | 32 k | 8 k | 60 k |

The two clusters swap roles. Singapore, the quietest, is the largest and sets
the 310-minute wait for the index to exist. Austin, the smallest, holds 8 of
every 15 thousand changes the index is behind by, at any age. The change
rates and the 3,000 thousand entries a minute export rate are this twin's
illustrative values; Dell publishes neither, and the page says so under the
map.

`engine.unseen_by_cluster_k(age)` is the split, and `tests/test_unseen.py`
pins that it adds up to the fleet counter on every step of the main trace
and the three index-lost traces. `frontend/src/blindWedges.ts` is the pure
drawing arithmetic; `npm test` checks it against
`frontend/test/fixtures/unseen.json`, which the backend test keeps equal to
the engine (`WRITE_FIXTURES=1 pytest DellPowerScaleMetadataIQ` rewrites it).
The layer is behind `IndexPathView`'s optional `blind` prop: the tour, the
side-by-side view and the anatomy page do not pass it and draw as before.

## How often to export, and what a burst does (DCI-328)

`backend/app/cadence.py` (pure) works out what sits under "every 30 minutes"
and under `rate × age`. `GET` or `POST /api/cadence` (`period`, `beta`, `w`)
is the planner; `GET /api/index?scenario=bulk-acl` is a nine-step trace with
the planner at its defaults attached; `#scenario=bulk-acl` opens both. The
main trace and the index-lost traces are unchanged. **Every output is an
estimate.** The derivation, the tables and the deviations from the catalog
spec are in [`spec_cadence.md`](spec_cadence.md).

- **The fixed cost sets the floor.** A cycle costs 3 minutes before it sends
  an entry and about 0.05 minutes for the entries, so the shortest period
  inside a job budget is close to 3 minutes divided by the budget: 30.2 to
  30.8 minutes at 10%, which is Dell's example schedule.
- **Repeated edits count once.** With the assumed hot sets a 30-minute
  changelist is 95 to 98% of the raw change count, and a daily one 47 to 72%.
- **A fleet-wide answer is as old as its oldest part.** At 30 minutes the mean
  is 18.1 minutes with the three schedules aligned, 25.6 with unrelated
  schedules and 28.1 staggered by a third. The worst is 33.1 in all three.
- **The index is never current, and `rate × age` can be far off.** In
  `bulk-acl` one recursive permission change touches all 420 million ams-prod
  entries. The next changelist is 420,030 thousand entries and takes 143
  minutes; four ticks find the job busy; that part of the index reaches 173
  minutes old. At that minute 420,173 thousand entries differ from the index
  where `rate × age` says 865 thousand, about 486 times too few. The main
  trace's `changesNotInIndexK` is still `rate × age` and is right for it:
  with no burst and a 4 to 34 minute age the two counts differ by under 6%.

Assumed, and listed in the panel under "What is assumed": the hot sets, the
index host's 1,500 thousand documents a minute, the burst, and that a tick
which fires during a cycle is skipped. Dell's MetadataIQ and Job Engine
papers, read on 2026-12-19, do not say what happens to such a tick, so the
planner shows the queued alternative beside it (same 173-minute wait, normal
age five minutes later).

Invariants (`test_cadence.py`): unique changes never exceed raw and are
concave; the mean age is `D + P/2` against sampled query times; the budget
period is inside the budget and minimal to 0.1 minute; aligned ≤ any phases ≤
staggered; two cycles of one cluster never overlap under either rule; the
burst trace starts and ends where the main trace ends, walks no directory and
lights exactly the question's reach when the question is asked.
`tools/metadataiq_cadence_tables.py` recomputes every table with no backend
code (drawn change events, sampled ages, a fixed-point and a grid search, an
event loop for the burst) and the tests compare the two.
`frontend/src/cadence.ts` places the age bands; `npm test` checks it against
`frontend/test/fixtures/cadence.json`, which the backend test keeps current.

## Run

```
./DellPowerScaleMetadataIQ/scripts/start_all.sh    # backend :8084, frontend :5257
./DellPowerScaleMetadataIQ/scripts/stop_all.sh
```

- Backend tests: `cd DellPowerScaleMetadataIQ/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd DellPowerScaleMetadataIQ/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8084`.

## Key invariants (backend/tests/)

Engine (`test_engine.py`; the engine is pure and AST-checked, `random` banned):

- `directoriesWalkedByQuery == 0` on every step, and equal to
  `directories_walked_k(query_reach())`, where `query_reach()` is read off the
  map's `ask` links and is exactly `{kibana, index}`.
- The zero is not vacuous: the same function counts a cluster's directories
  when its file system is in reach; when the question is asked the index
  holds all three clusters and the question matches real documents.
- On the query and answer steps the lit set is exactly the question's reach
  plus the client. No cluster region and no boundary is lit.
- The tree walk is never lit.
- The first changelist is every entry; the first build is the unique max
  `cycleCost`; the index is empty until it lands.
- One full pass per cluster, at baseline, and none after.
- Later cycles carry only the delta (`rate × minutes since the last
  snapshot`), and batches are `ceil(entries / 2,048)` per cluster.
- `indexAgeMinutes` is `now − indexed snapshot time`, never 0, at least one
  cycle long; it grows between cycles and drops only on a step where a
  transfer lands.
- `changesNotInIndexK == change rate × indexAgeMinutes`.
- Ledger: `entriesOnClustersK − docsInIndexK` equals the net new entries
  since the indexed snapshot, exactly.
- Documents and batches change only on steps where the boundary and the
  index are lit; two snapshots per cluster are held only while a delta is
  computed; clusters light as a set.
- The timeline is derived from the schedule (`next_tick`) and the export
  rate, not typed in.

Anatomy (`test_anatomy.py`):

- Three identical clusters, each one row read left to right.
- **The index lives off the cluster**: every cluster part is strictly left of
  the boundary strip; the index, Kibana and the client strictly right.
- The index stands between whoever asks and the clusters, and is the largest
  thing off the cluster.
- The tree walk is the only region that crosses the boundary.
- Graph: a question reaches the index and stops; every cluster's metadata
  reaches the index; nothing flows from the index back to a cluster; the
  ghost is on no path.
- Unpublished figures are said to be unpublished; ownership is never
  described as names.

Tour (`test_tour.py`): the shared `assert_tour_invariants`, plus: the
signature step's `trace_cursor` is the trace step labelled "A question is
asked of the index, and no cluster hears it" and lights exactly what that
step lights; the staleness beat comes before the question; the longest stage
has a beat; the ghost is never lit.

## Where research changed the brief

- **The suggested idea held, with one correction of emphasis.** The brief
  said the question is answered "without a tree walk on any of them". That
  is true of the question. It is not true of the cluster's whole history: on
  the first cycle there is no earlier snapshot, and the changelist covers
  every entry. The twin counts that as one full pass per cluster and shows
  it.
- **How the index is populated** (verified): a producer service takes a
  snapshot on a schedule, runs the Job Engine's ChangelistCreate job against
  the previous snapshot, and a consumer service's transfer agent sends the
  changelist in batches of up to 2,048 entries to Elasticsearch.
- **How fresh it is** (verified as far as Dell says): as fresh as the last
  completed cycle. A schedule is mandatory; Dell's examples are every 30
  minutes and every 2 hours. Dell publishes no freshness or latency figure.
- **"Whose" is a number.** The schema has `uid` and `gid`; names are not in
  it. The copy says owner ID, not owner.
- **One path per cluster** in the initial version, and Elasticsearch is the
  only supported store.

## Sourced, illustrative, unpublished

**Sourced (Dell's Info Hub paper and release article):** introduced in OneFS
9.10, shipped 10 December 2024; Elasticsearch and Kibana off the cluster, in
Docker on a Linux host, verified at 8.12.2; producer, consumer and transfer
agent and what each does; snapshot naming and one-year expiry; two-phase
snapshot removal; ChangelistCreate against the previous snapshot, with the
old snapshot set to HEAD (ID 0) when no prior cycle completed; fetch size
2,048; schedule mandatory, with the 30-minute and 2-hour examples; single
path under /ifs; the schema fields, including numeric uid and gid, recursive
size and counts, and cluster name and GUID; multi-cluster index; SnapshotIQ
licence required; `reset` and `resync`; the pre-9.15 rename behaviour and the
automatic resync on an incompatible upgrade.

**The twin's reading, labelled as such in the copy:** that the first cycle
is a full listing of the path (Dell's paper does not use the word baseline);
the comparison with FSAnalyze and InsightIQ; the framing against a tree walk.

**Illustrative (stand-ins):** the three clusters, their sizes and change
rates; the export rate of 3 million entries a minute; the 3-minute cycle
overhead; every duration and therefore every index age; one change in five
being a new entry; 2.3 million matching files and the 0.9 s response; the
exact syntax of the question (field names are Dell's).

**Assumed by the sizing planner** (see "Sizing the index"): 500 bytes a
document, one replica, 25% headroom. No Dell sizing figure was found for
MetadataIQ documents or hosts.

**Unpublished by Dell, and said so:** throughput of the changelist job or the
transfer; index sizing, document limits and query performance; a maximum
number of clusters per index; a minimum schedule interval; any freshness
figure; whether MetadataIQ runs on OneFS deployed in a public cloud.

**Inconsistencies in the source, left visible:** Dell's text says
ChangelistCreate is retried four times while its API example shows a retry
setting of 2; the schema table gives `size_norecurs` the same description as
`size`.

## Cross-references

- `DellPowerScale/` — the namespace this indexes. That twin's idea is one
  namespace per cluster with no volumes; this one catalogs several such
  namespaces side by side without merging them.
- `DellDataLakehouse/` — the opposite choice. There the query travels to the
  data at the moment it is asked and nothing is copied first; here the
  metadata is copied first so the question need not travel. Current and paid
  at query time, versus minutes old and free at query time.
- `DellExascale/` — "metadata leaves the data path" in a different sense: a
  metadata server stepping out of the way of reads, not a copy of the
  metadata leaving the cluster.
- `DellPowerScaleAzure/` — OneFS on Azure; whether MetadataIQ runs there is
  not confirmed by this twin's sources.
- `DellAIDataPlatform/initial_spec.md` — retrieval by meaning with
  citations. This index is by attribute only and reads no file content; it
  is a cheap way to choose what is worth that more expensive indexing.

## Sources

Opened and read:

- Dell Info Hub, "PowerScale OneFS 9.10" (Nick Trimbee) —
  https://www.dell.com/en-us/infohub/articles/powerscale-onefs-9-10
- Dell Info Hub, "Data Indexing and Discovery with PowerScale OneFS
  MetadataIQ" (H04497, updated for OneFS 9.15; read again on 2026-12-19 for
  the Producer cycle and the Consumer's queue) —
  https://www.dell.com/en-us/infohub/articles/data-indexing-and-discovery-with-powerscale-onefs-metadataiq
- Dell Info Hub, "Dell PowerScale OneFS Job Engine" (read 2026-12-19: three
  jobs at once, ChangelistCreate in no exclusion set) —
  https://www.dell.com/en-us/infohub/articles/powerscale-onefs-job-engine-1

Elastic, read for the sizing planner (through a summarising fetch,
2026-12-12):

- Size your shards —
  https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards
- Split index API —
  https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-split
- Index settings —
  https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules

Read only as search-result excerpts:

- Elastic, red or yellow cluster health (replica placement) —
  https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status
- Elastic, Resilience in small clusters, one and two nodes (read through a
  page summariser on 2026-12-15):
  https://www.elastic.co/guide/en/elasticsearch/reference/8.19/high-availability-cluster-small-clusters.html

- Dell KB 000337012, SnapshotDelete performance on OneFS 9.10 —
  https://www.dell.com/support/kbdoc/en-bb/000337012/powerscale-onefs-9-10-rare-performance-issues-while-running-snapshotdelete-job
- Dell Info Hub, SnapshotIQ: the changelist job and snapshots —
  https://infohub.delltechnologies.com/en-au/l/data-protection-with-dell-powerscale-snapshotiq/changelist-job-and-snapshots
- Dell Info Hub, OneFS Job Engine: job list and default schedules —
  https://infohub.delltechnologies.com/l/powerscale-onefs-job-engine-1/job-engine-jobs
- Dell OneFS software features data sheet (H18275), Dutch and Italian
  editions.

Could not be opened:

- unstructureddatatips.com, "OneFS MetadataIQ Cluster-side Configuration",
  "Using OneFS MetadataIQ" and "OneFS MetadataIQ Automatic Directory Rename
  Propagation" (self-signed certificate; seen as search excerpts only, which
  is where the every-5-minutes schedule example and the `isi_metadata_index`
  index name come from; neither is used in the twin).
- Dell's OneFS 9.11 CLI Administration Guide, "Modify MetadataIQ settings":
  the page opened but the section lay beyond what could be read.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `powerscale-f600-nodes`: Three Dell PowerScale F600 nodes racked as one small cluster. MetadataIQ is software; this is the kind of cluster it exports changes from, one of three in the twin. Credit: Btrs · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_PowerScale_F600_nodes_in_storage_cluster.jpg).
