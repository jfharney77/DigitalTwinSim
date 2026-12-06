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
