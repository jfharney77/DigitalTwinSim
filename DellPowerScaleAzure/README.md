# DellPowerScaleAzure

A digital twin of **Dell PowerScale for Microsoft Azure** — launched in April
2024 as *Dell APEX File Storage for Microsoft Azure* and since renamed. It is
PowerScale's operating system, OneFS, running as software on Azure virtual
machines with managed disks, inside a customer's virtual network.

The one idea: **the same file system with the hardware deleted.** OneFS does
not know it is in a cloud. A directory replicated from an on-premises cluster
with SyncIQ arrives in Azure as the same tree, at the same path, with the same
permissions, served over the same NFS, SMB and S3, and cloud GPUs mount it
unchanged. The trace's hero counters exist to be zero — `formatConversions`,
`applicationChanges`, `dellHardwareInAzure` — beside `namespaces`, which is 1
from the moment the cloud cluster forms.

The costs are modelled, not just mentioned:

- **Bounded by the link.** Every transferred terabyte is link rate × transfer
  minutes (asserted per step). The first full sync is the unique longest
  stage: 108 TB at 8 Gb/s is 30 hours, whatever sits at either end.
- **Protection paid twice.** OneFS applies +2n across nodes on managed disks
  Azure already keeps redundant; at four nodes about half the raw capacity is
  usable (illustrative).
- **A low ceiling.** 4 to 18 nodes and 5,760 TiB raw for the customer-managed
  edition, against 252 nodes on-premises.
- **A replica, not a backup.** The SyncIQ target is read-only throughout
  the extension trace (`targetWritable` is false on every step) and deletions
  replicate.

## Run it

```bash
./DellPowerScaleAzure/scripts/start_all.sh      # backend :8063, frontend :5236
```

The trace endpoint is `GET /api/extend`, returning `ExtendResponse` (the trace
plus an `arithmetic` block with the dataset, link and limit constants the
trace is computed from). Phase order:
`onprem → deploy → form → serve → pair → replicate → incremental → attach → steady`.

Pages: `/` (extending into Azure), `#anatomy`, `#components`, `#usecases`,
`#tour`; `#phase=<name>` and `#step=N` open the trace at that point.

## Failover and the way home (`?scenario=`)

`GET /api/extend?scenario=outage|cluster-lost&days=N` (ids from
`GET /api/scenarios`, 404 otherwise, `#scenario=<id>` in the UI;
`backend/app/failback.py`). Steps: `fail, allow_writes, azure_work, return,
reverse_sync, quiesce, home`. Allow-writes moves no bytes. `writableSides` is
never 2. With three days of work in Azure:

| Case | Copied home | Time at 8 Gb/s | Egress |
|---|---|---|---|
| Site unreachable | 6.48 TB | 108 min | 162 USD |
| Cluster lost | 114.48 TB | 31.8 h | 2,862 USD |

The egress price is Microsoft's metered ExpressRoute Zone 1 list price (0.025
USD per GB, read 2026-12-12), editable on the page. It does not apply to the
VPN in the recovery use case, which is slower and billed at internet rates.
Assumed: a replacement cluster needs a new policy and a full copy; every
changed byte is new data; the copy home runs at 8 Gb/s. Not modelled: client
redirection, obtaining hardware, and the catch-up run for work saved during the
copy home, so the figures are floors. The default trace is unchanged.

## How current the copy is (`GET /api/schedule`)

Shown under the map on the `incremental`, `attach` and `steady` steps
(`backend/app/schedule.py`). A job takes a fixed time, then sends what changed,
so worst-case loss is the interval plus the job: about 24.7 hours nightly, 68
minutes hourly, 21 minutes every quarter hour. The fixed time sets the shortest
schedule (5.25 minutes) while the link is under 5% busy at peak. A 1 TB drop
makes a 15-minute job run 22.4 minutes and miss one start; the worst loss is
then 37.4 minutes. The 5-minute fixed time, 80% of the daily change landing in
10 business hours and the burst are estimates, editable on the panel. Dell's
SyncIQ architecture guide
(<https://www.dell.com/en-us/infohub/articles/dell-powerscale-synciq-architecture-configuration-and-considerations>,
read through a summary) defines RPO as the time since the start of the last
successful job and lists the snapshot and change computation that precede any
transfer. It gives no duration for them, and nothing read says what a scheduled
start does while the previous job is still running, so the model assumes jobs
of one policy never overlap.

## The map

Two columns and a gap (`backend/app/anatomy.py`, 100×64). Every on-premises
block has an identically sized twin at the mirrored position in Azure. Above
the machine row the twins are the same kind (client, protocol, namespace); from
the machine row down they are replaced (node → vm, media → manageddisk,
facility → platform). SyncIQ sits in the gap level with the namespaces it
joins; the WAN link sits level with the machines and is the narrowest block in
its row. `tests/test_anatomy.py` pins all of it. The map draws the
customer-managed edition, because that is the one whose architecture Dell
publishes.

### The replication, drawn (DCI-280)

On the main page the map also draws the numbers the counters print. Nothing is
new arithmetic and the engine, models and served answers are unchanged:
`frontend/src/replicationGlyphs.ts` divides them out of the trace step and the
response's `arithmetic` block, and `HybridView` takes them through its `glyphs`
prop.

- **The pipe.** The WAN link's thickness is the 10 Gb/s circuit. While a sync
  runs, 8 of 10 is filled and the other 2 Gb/s is hatched and labelled "left
  for everything else". Idle, the pipe is empty.
- **The seed gauge.** Beside the Azure namespace, a bar marked at half and at
  108 TB: 54 TB and 15 h at step 5, 108 TB and 30 h at step 6. It never
  overfills; the nightly changes show as "+2.16 TB a night" above it.
- **The 24-hour ring.** From the first incremental sync, the outer circle is
  one day, the solid arc on it is the night's 36 minutes (2.5 % of the ring,
  9 degrees), and the hatched lap and a quarter inside is the 30-hour first
  copy at the same scale.
- **The lock.** On the Azure namespace while the copy holds data and cannot be
  written (the same rule as the "Azure copy" counter). On a failover it comes
  off while Azure takes writes; the gauge and ring are not drawn there.

Tests: `cd frontend && npm test` (node --test, eight cases pinned to the trace
saved by `backend/tests/test_frontend_fixture.py`; rewrite the fixture with
`WRITE_FIXTURES=1`). The dataset, link share and change rate are illustrative,
as everywhere in this twin.

## Guided tour

`#tour` is nine beats (`backend/app/tour.py`, following
`DellPowerStore/TOUR_PATTERN.md`), authored at reading levels 1, 3 and 5. The
signature beat is `hardware-deleted`, pinned to the trace step in which OneFS
forms a cluster on virtual machines. `#tour/hardware-deleted` opens it there.

## What is sourced, and what is not

Sourced (URLs in the anatomy `sources`): the April 2024 launch and the rename;
the two editions; 4–18 nodes, the supported virtual machine series, uniform
nodes and disks, 10–5,760 TiB raw and +2n default (Dell's deployment guide);
18 nodes and 5.6 PiB (Microsoft, November 2024); the Dell-managed edition's
announcement (November 2024), public preview (November 2025) and general
availability on September 10, 2026 in East US with up to 8.4 PB in one
namespace (Microsoft's Azure Storage blog); NFS, SMB, S3, SyncIQ, compression,
deduplication and CloudPools tiering to Blob.

Illustrative: the 108 TB dataset, the 2% daily change, the 10 Gb/s circuit and
8 Gb/s effective rate, the disk count and size (20 × 4 TiB per node), the
usable fraction, and every timing.

Not published, and not invented here: the Dell-managed edition's node, disk and
protection layout (Blocks & Files reports custom NVRAM-enabled compute
exclusive to Dell); pricing for either edition; which standard disk tiers each
virtual machine series supports (the catalog says to check the guide). Dell's
"up to 4x the performance of our closest competitor" is reported as Dell's
claim with the competitor unnamed. The general-availability date rests on
Microsoft's blog post; no separate Dell press release was found.

## Cross-references

`DellPowerScale/` (the file system itself: no volumes, growth without
migration — this twin retells none of it), `DellAPEX/initial_spec.md`
(consumption economics; the only price here is the egress rate above),
`DellPowerProtect/` (replication is not a backup), `DellPrivateCloud/` (the
on-premises side of a hybrid estate), `DellExascale/` (the parallel tier beside
PowerScale), `GPU/` (why a starved accelerator is the expensive failure).

## Test and build

```bash
cd DellPowerScaleAzure/backend && . .venv/bin/activate && python -m pytest -q
cd DellPowerScaleAzure/frontend && npm run build
```

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
