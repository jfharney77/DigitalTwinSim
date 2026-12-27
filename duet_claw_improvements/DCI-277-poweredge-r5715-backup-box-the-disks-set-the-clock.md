# DCI-277 PowerEdge R5715 twin: the 2U one-socket box Dell tested as a backup target with twelve 20 TB drives in RAID 6, where the cheapest 8-core processor is enough and the disks set every clock: a night's new data lands in about 13 minutes, a 1 TB restore takes about an hour, and checking every stored chunk takes about a week (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-13

## Summary

The PowerEdge R5715 is a 2U, one-socket AMD EPYC 9005 server that Dell
launched in March 2026 for storage capacity and I/O, beside the 1U
R4715. Dell's own write-up tests it as a Proxmox Backup Server target
with twelve 20 TB hard drives in RAID 6. Neither branch models it, and
no twin in the repo is a hard-drive backup target whose processor is
nearly idle.

The twin's lesson is that in a backup box the processor choice barely
matters and the drives decide three very different clocks:

| Job | What binds | Time (estimates, scenario below) |
|---|---|---|
| Ingest a night's 1.5 TB of new chunks | the RAID 6 set's sequential write, about 1.96 GB/s, just under a 25 GbE port's ~2.9 GB/s | about 13 minutes |
| Restore one 1 TB virtual machine | seek-bound chunk reads, about 170 MB/s at 64 KiB strips | about 1.6 hours (about 1 hour at 1 MiB strips) |
| Verify every chunk in a 140 TB datastore | the same seek-bound reads at 16 readers, about 236 MB/s | about 6.9 days (about 3 days at 1 MiB strips) |

The ingest is sequential, so it runs near the drives' streaming rate.
Restore and verify read chunks in the order the backup index names them,
which is scattered across the disks, so they run at a fraction of it.
The 8-core EPYC 9015 finishes the hashing and decompression a verify
needs with most of its cores idle, so the 32-core EPYC 9335 buys none of
the three times and costs up to 85 W more at full load.

The seek-bound figures come from the positioning model in DCI-278. Until
that lands, the twin pins them as estimates with a pointer to it.

## Motivation

- Every storage twin in the repo is flash or an array with its own
  controllers (PowerStore, PowerMax, ME5, PowerScale, Data Domain). A
  general-purpose server full of hard drives running backup software is
  the most common small-business backup target and is missing.
- The R5715 is a current Dell product: it is on dell.com's PowerEdge
  server listing and has its own product page, and Dell's InfoHub
  article uses exactly this workload.
- "Buy the bigger processor" is the instinct the twin corrects, and the
  "verify takes a week" finding is something an owner discovers only
  after the first weekly verify job never finishes.

## Current state

- Neither branch mentions the R5715 or R4715 (`git grep` on `main` and
  `add-ai-factory-twins` at `5f368ec`), and no catalog item does.
- Closest twins: `PhysicsME5` (hard drives behind array controllers,
  with flat constants of 80 IOPS a 7.2k drive and an 8 ms service time in
  `backend/app/constants.py`), `PhysicsDataDomain` (dedup appliance
  ingest, DCI-053), `DellPowerProtect` (lifecycle of copies) and
  `DellPowerEdgeR6715` (the same EPYC 9005 socket in 1U, a memory
  lesson).
- Server twins scaffold as `DellPowerEdgeR570` and `DellPowerEdgeT560`
  do: `backend/app/{models,engine,anatomy,catalog,tour,usecases,viz}.py`,
  a data-driven `ServerView`, and a hero counter that exists to be zero.

## Facts read on dell.com (cited)

From the R5715 product page (dell.com/en-in/shop/ipovw/poweredge-r5715,
read 2026-12-13) and Dell's InfoHub article "From database and
virtualized workloads to backup: Dell PowerEdge R4715 and R5715 for SMB
realities" (dell.com/en-us/infohub/articles/...):

- 2U; one 5th Gen AMD EPYC 9005 processor, up to 32 Zen 5 cores. Four
  processor options listed for both servers: EPYC 9015 (8 cores, 125 W
  default TDP, 120 to 155 W cTDP), 9135 (16, 200 W), 9255 (24, 200 W),
  9335 (32, 210 W, 200 to 240 W cTDP).
- 24 DDR5 RDIMM slots, 1.5 TB maximum, up to 5200 MT/s.
- Front bays: up to 12 x 3.5-inch SAS/SATA or up to 16 x 2.5-inch
  SAS/SATA; mid and rear bays N/A. InfoHub gives 288 TB raw for the
  3.5-inch build.
- Internal PERC H365i and H965i; BOSS-N1 DC-MHS boot.
- Up to four PCIe Gen5 x16 full-height slots; two optional OCP NIC 3.0
  cards at 1, 10 or 25 GbE; 1 GbE dedicated BMC port.
- Platinum or Titanium supplies at 800 W or 1100 W; up to six hot-plug
  fans; air cooled; no GPU, DPU or Fibre Channel support.
- 86.80 mm high, 482.00 mm wide, 802.40 mm deep with bezel; 26.85 kg
  maximum.
- Dell's test: Proxmox Backup Server, twelve 20 TB HDDs in RAID 6.

Not published on those pages and kept as labelled estimates: the drive's
streaming rate and seek times, the PERC strip size options, operating
temperature, and per-component power.

## Proposed design

### Scenario (all estimates unless cited)

- Twelve 20 TB 7,200 rpm drives (Dell's test), RAID 6: ten data drives,
  200 TB of data capacity before the file system.
- Datastore 70 % full: 140 TB of stored chunks.
- Chunks compressed to an average 2 MiB (Proxmox's fixed 4 MiB chunks
  for disk images, to be read in the Proxmox Backup Server docs, before
  zstd compression; the ratio is an estimate).
- 1.5 TB of new chunks a night; one 25 GbE OCP port.
- Drive streaming 270 MB/s outer to 122 MB/s inner, 196 MB/s averaged
  over the platter (DCI-278's zoned model).

### Data model (`DellPowerEdgeR5715/backend/app/models.py`)

```python
class R5715Build(CamelModel):
    processor: Literal["9015", "9135", "9255", "9335"]   # Dell's four
    bays: Literal["12x3.5", "16x2.5"]
    drive_tb: int                     # 20 in Dell's test; up to 24 (288 TB raw)
    raid: Literal["raid6", "raid10"]
    strip_kib: Literal[64, 256, 1024] # estimate options until the PERC 12 guide is read
    nic_gbe: Literal[10, 25]
    ports: Literal[1, 2]

class BackupClock(CamelModel):
    usable_tb: float
    ingest_minutes: float
    restore_hours_per_tb: float
    verify_days: float
    binding: dict[str, Literal["disks-sequential", "disks-seek", "network", "processor"]]
    cpu_busy_cores: float             # cores the verify's hashing and decompression occupy
    cpu_bound_stages: int = camel("cpuBoundStages", ge=0, le=0)  # hero counter, exists to be 0

class R5715State(CamelModel):        # one night, then a restore, then the weekly verify
    step: int
    phase: Literal["idle", "ingest", "restore", "verify", "done"]
    active_regions: list[str]
    tb_written: float
    tb_read: float
    elapsed_hours: float
    clock: BackupClock
```

### The three clocks

- Ingest: `min(network_GBps, n_data * drive_seq_MBps / 1000)`, with the
  network at `nic_gbe * ports / 8 * 0.94` (frame and protocol overhead,
  estimate). 1.5 TB / 1.96 GB/s = 765 s, about 13 minutes.
- Restore and verify: DCI-278's `chunk_read_rate(build, readers)`.
  Restore uses 4 readers (estimate) and verify 16 (estimate). Until
  DCI-278 lands, the twin pins the scratch model's values: 170 / 290 MB/s
  for restore and 236 / 540 MB/s for verify at 64 KiB / 1 MiB strips.
- Processor: verify needs SHA-256 over every chunk and zstd decompression.
  At about 1.5 GB/s of SHA-256 per Zen 5 core with SHA extensions and
  about 1 GB/s of zstd decompression per core (both estimates, to be
  read from published benchmarks), 236 MB/s occupies about 0.4 of a
  core. `cpu_bound_stages` counts stages whose processor time exceeds
  their disk or network time; it is 0 for every Dell processor option.

### Anatomy and UI

`ServerView` draws the twelve bays (each as a platter with a head arm
whose motion follows the phase: steady for ingest, darting for restore
and verify), the PERC, the EPYC socket with its cores lit by busy
fraction, 24 DIMM slots, two OCP NICs and two supplies. A small
"three clocks" panel shows the table above with the binding resource
ringed.

## Implementation steps

1. Scaffold `DellPowerEdgeR5715` from `DellPowerEdgeR570`'s layout,
   with `anatomy.py` from the dell.com facts above, each stat sourced.
2. Read the Proxmox Backup Server docs for chunk sizes and the PERC 12
   user guide for H965i strip sizes; replace the estimate options.
3. Write `clocks.py` (pure) with the three formulas and the pinned
   seek-bound table; tests: ingest 13 ± 1 min, `cpu_bound_stages == 0`
   for all four processors, usable 200 TB at 12 x 20 TB RAID 6.
4. Engine trace (idle, ingest, restore, verify, done), golden digest,
   `ServerView`, the clocks panel, catalog, tour and two use cases
   (small business on 10 GbE; branch office on 25 GbE).
5. When DCI-278 lands, swap the pinned table for its function.

## Acceptance criteria

- Every dell.com figure in `anatomy.py` and `catalog.py` carries its
  source; every other number is marked as an estimate.
- With Dell's test build, `ingestMinutes` is about 13, `verifyDays`
  exceeds 6 at 64 KiB strips, and `binding` reads disks-sequential,
  disks-seek, disks-seek.
- Switching the processor from 9015 to 9335 changes none of the three
  times, and `cpuBoundStages` stays 0.
- The twin registers like the others, its tests pass and its frontend
  builds.

## Effort estimate with reasoning

L (1 to 2 days). A full twin scaffold (anatomy, engine, catalog, tour,
use cases, view) is a day on its own, as for DCI-252 and DCI-257. The
clocks are three short formulas once DCI-278 exists; without it the
table is pinned and the swap is a later hour.

## Risks

- The seek-bound numbers depend on DCI-278's estimates (seek curve,
  strip size, reader count). The twin labels them and shows the range
  across strip sizes rather than one figure.
- Proxmox is one backup product; the chunk-store behaviour (random
  chunk reads on restore and verify) is shared by other deduplicating
  stores, but the twin names Proxmox because Dell's test does.
- The "about a week" headline is sensitive to how full the datastore is;
  the twin shows it scaling linearly with stored TB.

## Sources (read for this item)

- dell.com PowerEdge R5715 product page (en-in), read 2026-12-13.
- dell.com InfoHub, "From database and virtualized workloads to backup:
  Dell PowerEdge R4715 and R5715 for SMB realities", read 2026-12-13.
- dell.com PowerEdge server listing, which shows the R4715 and R5715.

## Status history

- 2026-12-13: Proposed (12:00 ET slot). Product facts read on dell.com
  as cited; seek-bound times from a scratch run of DCI-278's model.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
