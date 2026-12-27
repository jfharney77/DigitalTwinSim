# DellPowerScale

A digital twin of Dell PowerScale running OneFS: scale-out NAS where every node
adds compute, networking and storage, and the cluster presents one file system
over NFS, SMB, S3 and HDFS. The one idea is that there are no volumes. Growing
the cluster means adding a node, never planning a migration, so the trace's
hero counters are `namespaces` (always 1) and `migrationsRequired` (always 0).

## Run it

```bash
scripts/dev.sh DellPowerScale                 # from the repo root
# or
./DellPowerScale/scripts/start_all.sh         # backend :8023, frontend :5196
```

The trace endpoint is `GET /api/namespace`.

## Per-node fill gauges

Each state of the trace carries two optional dicts keyed by node region id:
`nodeUsedTb` (terabytes held) and `nodeCapacityTb` (raw capacity). Both are
empty before the cluster forms, and a node that has not joined has no key.
The cluster map draws one vertical gauge per node from them, with a dashed
line at the cluster mean. `ClusterView` takes both as optional props and
draws the map as before without them. The frontend holds no node size.

The engine derives both from figures the state already had
(`_node_fill` in `backend/app/engine.py`), so every earlier field is
unchanged; `tests/test_trace_pin.py` pins them by digest.

- Cluster used TB is `capacityTb * usedPercent / 100`. Each node's capacity
  is `capacityTb / nodes`.
- A node that joins at a state reads 0 there, and the older nodes keep what
  they held.
- A rebalancing state moves every node `REBALANCE_FRACTION` (0.5) of its
  distance to the cluster mean. The trace has one rebalance state, so the
  drawing shows the job halfway: 67.5 TB on each old node, 27 TB on each new.
- In every other state the data is spread evenly over the live nodes.
- Values are rounded to 0.001 TB. In this trace every value is exact.

Invariants, in `tests/test_engine.py`:

- the sum of `nodeUsedTb` equals cluster used TB in every state where it is
  populated, within 0.0005 TB per node (the rounding bound);
- the sum of `nodeCapacityTb` equals `capacityTb`, and no node holds more
  than its capacity;
- at the first `addnode` state the two new nodes read 0;
- a rebalance never raises the fullest-minus-emptiest spread, and moves data
  without adding any;
- at `served` every node is within 1 percentage point of the mean.

The 0.5 fraction and the even spread are illustrative. Real OneFS places
data per file by protection policy, and AutoBalance is a job whose rate
depends on load; the twin shows the direction and the end state, not a rate.

## What protection costs (DCI-394)

The trace counts raw terabytes. `backend/app/overhead.py` (pure) prices them
with Dell's published layouts for +2d:1n, the level Dell recommends, and
`GET /api/overhead` serves the result: Dell's table, the trace's eight steps
priced under both outcomes of the expansion, and the two background jobs.
The namespace page shows it as a usable-capacity counter, a protection band
at the foot of every node gauge and a "What protection costs" card.

| | Four nodes | Six nodes |
|---|---|---|
| Layout (Dell) | 6 + 2, 25% | 10 + 2, 17% |
| Raw | 400 TB | 600 TB |
| Usable | 300 TB | 500 TB (450 TB if every file stayed 6 + 2) |

The 243 TB of files on disk at the expansion take 324 TB at 6 + 2, which is
the trace's own 54% of 600 TB, so the default trace implies the files keep
their four-node layout. Rewritten at 10 + 2 they take 291.6 TB (48.6%),
returning 32.4 TB. With old files at 6 + 2 and the free space filled at
10 + 2 the cluster holds 473 TB of files.

`GET /api/namespace?scenario=reprotect` (`#scenario=reprotect`) plays that
second outcome: used reads 54% at the join, 51% halfway through the rewrite
(307.8 TB) and 52% at the end (309.6 TB, with the same 18 TB of client
writes that take the default trace to 57%). `GET /api/scenarios` lists both;
an unknown id is a 404. The default trace is byte-identical to what it was:
the seven new `NamespaceState` fields are left off the wire unless the
scenario sets them.

Invariants (`tests/test_overhead.py`): the default ledger reproduces the
trace's raw figures to the terabyte; both outcomes hold the same file data
on every step; per-node figures sum to the raw space on disk; one namespace
and zero migrations in both traces; a node count Dell's table does not
publish is refused, not interpolated.

Sourced, read 2026-12-18:

- The layouts, percentages, the recommendation of +2d:1n and the "very rough
  guide" caveat: Dell Info Hub,
  https://www.dell.com/en-us/infohub/articles/unstructured-data-quick-tips-onefs-protection-overhead
- MultiScan runs AutoBalance after a node joins and balances free space to
  within 5 percent: Dell Info Hub,
  https://www.dell.com/en-us/infohub/articles/powerscale-onefs-job-engine-1
- A restriper goal that widens striping where the cluster allows, covered by
  the rebalance goal: a Dell engineer's own 2020 blog, not a Dell page,
  http://www.unstructureddatatips.com/onefs-re-protection-and-cluster-expansion/

Not settled, and not claimed: whether a file already on disk is rewritten at
the wider layout after nodes join. The Job Engine paper does not say; the
page shows both outcomes and says so.

The twin's own, labelled on the page: every terabyte figure (arithmetic on
an illustrative cluster); 2 GB/s of background write throughput, an estimate
Dell publishes no figure for, which gives about 15 h to move 108 TB onto the
new nodes and about 40.5 h to rewrite 291.6 TB; counting the rewrite as
every stripe written in full, which is an upper bound; an even spread of
data and protection across nodes. Small files are mirrored and cost more
than the table shows; the Protection odds page prices that.

## Protection odds (DCI-008)

`#protection` prices one node pool under every erasure-coding policy in Dell's
protection table (+1n to +4n): mean time to data loss (MTTDL) as a range, the
odds of losing data in one and five years, and the most likely way it
happens, beside the same drives as RAID 6 inside one box per node.
`GET /api/protection` answers the default pool, the trace's final state (six
nodes, 600 TB raw, 57% used); `POST /api/protection` prices any pool, and the
hosted site runs the same pure module under Pyodide. The chain is
`twinkit.durability.node_chain`, shared with PhysicsME5's RAID model.

Sourced from Dell's High Availability and Data Protection white paper
(https://www.dell.com/en-us/infohub/articles/high-availability-and-data-protection-with-dell-powerscale-scale-out-nas,
read 2026-12-10): what each policy tolerates, the double and triple stripe
widths, the seven-node minimum for +3n, the +2d:1n default and the parallel
reprotect. The drive failure rate is Backblaze's 2024 fleet figure
(https://www.backblaze.com/blog/backblaze-drive-stats-for-2024/, read
2026-12-10), carried as an estimate. Illustrative and labelled as estimates:
the node failure rate, the reprotect speed, the wait before a dead node is
reprotected, the 16-unit stripe cap, the correlated-failure factor and the
URE ceiling. Not a Dell figure: Dell states an aim of at least 5,000 years,
and the page shows where and why the model lands below it. Derivation,
checks and limits: [`MODEL.md`](MODEL.md). Tests: `tests/test_protection.py`
and `twinkit/tests/test_durability.py`.

## Mirroring, neighborhoods and outages that end (DCI-008, 2026-12-26)

A second card on `#protection`, from its own route (`GET /api/durability`
for the default pool, `POST` for any other), so `/api/protection` answers as
before. Three views of the same pool and chain:

- **Mirroring**, 2x to 8x, priced as `k` copies on `k` nodes. 3x survives the
  same failures as +2n and matches it with no unreadable sectors; with the
  datasheet ceiling it does better, because its reprotect reads one copy.
- **Neighborhoods**, OneFS's failure domains inside a node pool, by the sizing
  rules a Dell engineer's blog states (stand-alone F-series split at 40
  nodes; chassis H- and A-series at 20, and into four of ten at 40). Each is
  priced on its own and the pool loses data if any one does. The table shows
  only on a pool that splits; below that nothing changes. A chassis
  failure is described, not priced.
- **Node outages that end.** The explorer treats every node failure as
  permanent; here only a share (10 %, an estimate) needs a rebuild and the
  rest end after a set time (24 h, an estimate) with the node and its data
  back (`twinkit.durability.node_chain_transient`). Shown beside the
  permanent-only answer, never in its place. Dell's default +2d:1n moves from
  about 9 to 800 years to about 90 to 8,000: Dell's stated aim of 5,000+ years
  falls inside the bracket only here, and only at the "no unreadable
  sectors" end.

Sources, read 2026-12-26: Nick Trimbee's blog (a Dell engineer's own site, not
a Dell page): http://www.unstructureddatatips.com/onefs-protection-overhead/,
http://www.unstructureddatatips.com/onefs-neighborhoods/,
http://www.unstructureddatatips.com/powerscale-h-and-a-series-journal-mirroring-and-hardware-resilience/
and http://www.unstructureddatatips.com/onefs-flexprotect/. Dell's own pages
returned 403 today and were not re-read. Derivation, checks and limits:
[`MODEL.md`](MODEL.md), "Mirroring, neighborhoods and outages that end", and
[`spec_durability.md`](spec_durability.md). Tests:
`tests/test_durability_views.py`, `twinkit/tests/test_durability.py`;
second implementation `tools/onefs_durability_check.py`.

## File size (TI-134)

The same page shows what one file of a chosen size costs on disk, without
small-file packing. At or below 128 KiB OneFS mirrors the file's 8 KiB blocks,
so on six nodes at +2d:1n a 4 KiB file takes 24 KiB (17 % efficient), a 128 KiB
file 384 KiB (33 %) and a large file 10 data + 2 parity (83 %). A file-size
dial, a policy picker, a drawing of the blocks on the nodes, a curve from 1 KiB
to 1 GiB and a two-or-three-class mix (usable TB against the large-file figure)
come from `GET /api/protection?file_kib=` or a POST. Sizes between the two ends
are the twin's arithmetic: [`MODEL.md`](MODEL.md), "File size". Tests:
`tests/test_file_size.py`. Sources, read 2026-12-12: Dell Info Hub's OneFS
best practices (https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices),
technical overview (https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-technical-overview),
data reduction paper (https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-data-reduction-and-storage-efficiency)
and a 2015 Dell Community answer
(https://www.dell.com/community/en/conversations/isilon/space-calculation/647f50d6f4ccf8a8de9c65dd).

## Guided tour

`#tour` is a narrated walk through the cluster (`GET /api/tour`, built in
`backend/app/tour.py` following `DellPowerStore/TOUR_PATTERN.md`). It has nine
beats: the protocol band over six identical nodes, the cluster forming, the
namespace as the only shape that spans every node, the signature beat
`onefs-stripe` (every node holds part of every file), serving, filling, two
nodes joining with no migration, the live rebalance, and the reassembled
six-node cluster. Every script is authored at reading levels 1, 3 and 5.
Deep links such as `#tour/onefs-stripe` open the tour on that beat.

## Test and build

```bash
pytest DellPowerScale                         # from the repo root
cd DellPowerScale/frontend && npm run build
```

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `powerscale-f600-nodes`: Three Dell PowerScale F600 all-flash nodes racked as one cluster. Each 1U node holds its own NVMe drives behind the bezel; the twin draws six such nodes. Credit: Btrs · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_PowerScale_F600_nodes_in_storage_cluster.jpg).
