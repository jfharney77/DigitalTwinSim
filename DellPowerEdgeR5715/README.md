# Dell PowerEdge R5715

A 2U, one-socket AMD EPYC 9005 server with twelve 3.5-inch drive bays, run as a
backup target (DCI-277). StorageReview, in a report Dell publishes on InfoHub,
tested it with twelve 20 TB hard drives in RAID 6 under Proxmox Backup Server.

The one idea: **the disks set the clock.** A backup box has three jobs and three
very different times, and the processor decides none of them.

| Job | What sets the time | Time (estimate) |
|---|---|---|
| Take in a night's 1.5 TB of new chunks | the ten data drives' streaming rate, 2,066 MB/s, under a 25 GbE port's 2,938 MB/s | 12.1 minutes |
| Restore 1 TB of one machine's chunks | seek-bound chunk reads, 170 MB/s at 64 KiB strips | 1.63 hours |
| Verify all 140 TB stored | the same seek-bound reads with 16 read threads, 236 MB/s | 6.87 days |

Dell's 32-core EPYC 9335 costs $3,393.59 more than the 8-core EPYC 9015 on
dell.com (US, 2026-12-19), is rated 85 W higher, and gives the same three times.

**Every time on this twin is an estimate.** The server's facts are Dell's; the
drive's speed and seeks, the datastore's size and the processor's per-thread
rates are not. See "What is sourced" below, and above all the caution about the
one published random-read measurement.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR5715        # backend :8163, frontend :5336
```

Pages: the three clocks (default), `#anatomy`, `#components`, `#usecases`,
`#tour` (signature step `#tour/the-disks-set-the-clock`), `#scenario=<id>`,
`#step=N`, `#phase=<name>`.

## The trace

`GET /api/backup` serves ten steps: idle, three of ingest, two of restore,
three of verify, done. `elapsedHours` is terabytes over a rate; the playback
clock is the frontend's.

| Step | Phase | Label | Hours in | MB/s | Bound by | Cores busy |
|---|---|---|---|---|---|---|
| 0 | `idle` | Idle: twelve drives spinning, 140 TB stored | 0 | 0 | none | 0 |
| 1 | `ingest` | Ingest starts: 1.5 TB of new chunks arrive on 25 GbE | 0 | 2066.25 | disks-sequential | 6.91 |
| 2 | `ingest` | Ingest: the ten data drives' streaming rate sets the pace | 0.101 | 2066.25 | disks-sequential | 6.91 |
| 3 | `ingest` | Ingest done: 1.5 TB in 12.1 minutes | 0.202 | 2066.25 | disks-sequential | 6.91 |
| 4 | `restore` | Restore starts: chunks are read in index order, scattered across the platters | 0.202 | 170.4 | disks-seek | 0.13 |
| 5 | `restore` | Restore done: 1 TB in 1.63 hours | 1.832 | 170.4 | disks-seek | 0.13 |
| 6 | `verify` | Verify starts: every stored chunk is read, decompressed and hashed | 1.832 | 235.77 | disks-seek | 0.6 |
| 7 | `verify` | Verify: 0.6 of 8 cores busy, the rest wait for the disks | 84.304 | 235.77 | disks-seek | 0.6 |
| 8 | `verify` | Verify done: 140 TB in 6.87 days | 166.776 | 235.77 | disks-seek | 0.6 |
| 9 | `done` | Done: three clocks set by the disks, none by the processor | 166.776 | 0 | none | 0 |

## Scenarios

`GET /api/backup?scenario=<id>`, listed by `GET /api/scenarios`; an unknown id
is a 404. Each changes one thing about the story's build.

| Scenario | Ingest, minutes | Restore, hours per TB | Verify, days | Bound by (ingest, restore, verify) |
|---|---|---|---|---|
| `backup-night` | 12.1 | 1.63 | 6.87 | disks-sequential, disks-seek, disks-seek |
| `as-tested-1gbe` | 212.8 | 2.36 | 6.87 | network, network, disks-seek |
| `ten-gbe` | 21.3 | 1.63 | 6.87 | network, disks-seek, disks-seek |
| `default-read-thread` | 12.1 | 1.63 | 13.33 | disks-sequential, disks-seek, disks-seek |
| `one-mebibyte-strips` | 12.1 | 0.96 | 2.99 | disks-sequential, disks-seek, disks-seek |
| `thirty-two-cores` | 12.1 | 1.63 | 6.87 | disks-sequential, disks-seek, disks-seek |

`as-tested-1gbe` is the link StorageReview's Proxmox run actually had: the
report says backup and restore "were somewhat limited by the system's 1GbE
networking connection" and publishes no rate. The story assumes the 25 GbE card
the report recommends.

`GET /api/builds` serves all 288 builds the page's controls reach (four
processors, three strip sizes, three link speeds, one or two ports, four
verify read-thread counts) with their three times.

## The model

All three rates are megabytes a second of stored chunk bytes, and each is the
smallest of what the disks, the link and the processor can do (`backend/app/clocks.py`).

- **Ingest** is sequential: `min(link, 10 data drives x 206.625 MB/s)`.
  The link is line rate over eight, times 0.94.
- **Restore and verify** read 2 MiB chunks in index order. The rates are a
  table computed by the repo's drive model, `twinkit.hdd.chunk_read_stats`
  (DCI-278), for twelve 20 TB drives in RAID 6, and pinned in `clocks.py` so the
  engine imports nothing outside its package. `tests/test_clocks.py` recomputes
  every cell from the model. MB/s, by strip size and chunks kept outstanding:

| Strip | 1 | 4 | 16 | 32 |
|---|---|---|---|---|
| 64 KiB | 121.55 | 170.4 | 235.77 | 273.33 |
| 256 KiB | 113.45 | 190.61 | 284.39 | 334.63 |
| 1 MiB | 106.85 | 288.95 | 542.23 | 666.65 |

  A restore keeps 4 outstanding; a verify keeps as many as it has read threads.
- **The processor** is counted in cores: stored rate x 2 (chunks expand to
  4 MiB) over 783.43 MB/s a thread to decompress and hash, plus stored rate over
  1,267.41 MB/s a thread for TLS. Ingest pays both (the server checks an
  unencrypted chunk as it is uploaded), restore pays TLS, verify pays the check.
  The story's EPYC 9015 has 6.91 of 8 cores busy during ingest, 0.13 during
  restore and 0.6 during verify.

## Invariants (pytest)

- `cpuBoundStages` is 0 on every step of every scenario and for all 288 builds
  (Hypothesis over the build space, and the full grid).
- Changing the processor changes none of the three times, for every build.
- `largestCpuElapsedHours` equals `elapsedHours` on every step.
- Written and read terabytes never decrease; the clock never runs backwards;
  each stage's hours are its terabytes over its rate.
- Every stage's rate is at most what the disks can do for it; verify is always
  `disks-seek`; busy plus idle cores is the processor's core count.
- Every pinned chunk-read cell is within 2% of one run of `twinkit.hdd`, and the
  three headline cells equal its ten-seed mean.
- The catalog item's own figures (1.96 GB/s, about 13 minutes, 170 / 290 and
  236 / 540 MB/s, 0.4 of a core) are pinned beside the built ones.
- Trace invariants, determinism and engine purity from `twinkit.testing`; the
  tour's signature step points at the trace step making the same claim.

## What is sourced, what is an estimate, what was not found

**Read on 2026-12-19** (`sources.json`):

- Dell's India product page, Tech Specs: 2U, one EPYC 9005 processor up to 32
  cores, 24 DDR5 RDIMM slots and 1.5 TB, up to 5200 MT/s, 12 x 3.5-inch or
  16 x 2.5-inch SAS/SATA front bays and no mid or rear bays, PERC H365i and
  H965i, BOSS-N1 DC-MHS, four x16 Gen5 slots, two OCP NIC 3.0 slots at 1, 10
  and 25 GbE, 800 W and 1,100 W supplies, up to six hot-plug fans, air cooling,
  86.80 x 482.00 x 802.40 mm, 26.85 kg.
- Dell's US product page, configurator: Starting at $8,298.99; the four
  processors with cores, threads, TDP, base clock, cache and price difference
  (EPYC 9335 +$3,393.59); 3.5-inch 7.2K drives up to 24 TB; the OCP cards.
- StorageReview's report on Dell InfoHub: the March 2026 launch, the four
  processors' cTDP and boost clocks, 288 TB raw, the tested build (EPYC 9015,
  384 GB, twelve 20 TB drives in RAID 6, Proxmox Backup Server 4.2.0, a 1 GbE
  link) and the FIO table.
- Proxmox Backup Server's documentation: fixed chunks of typically 4 MiB;
  verify jobs default to 1 read thread and 4 verify threads, 1 to 32 allowed;
  the benchmark's sample output (TLS 1,267.41 MB/s, verify 783.43 MB/s, scored
  at about 100% of a Ryzen 7 2700X); HDD datastores want a metadata cache.
- Proxmox Backup Server's source, `upload_chunk.rs`: an unencrypted chunk is
  verified as it is uploaded.

**Estimates, labelled as such in the code and on the page:**

- The drive. Dell's pages give 20 TB and 7.2K and no maker. The twin uses
  `twinkit.hdd.EXOS_X20_CLASS`: 285 MB/s at the outer edge (the Seagate Exos X20
  datasheet as that module records it; quoted, not re-read here), an inner to
  outer radius of 0.45, seeks from 0.5 to 16 ms.
- Chunk starts spread evenly over the array, which is the pessimistic case.
- The datastore: 70% full, 1.5 TB a night, chunks compressed to 2 MiB, a
  restore of 1 TB with 4 chunks outstanding.
- Strip sizes of 64 KiB, 256 KiB and 1 MiB.
- 94% of line rate on the link.
- The per-thread rates applied to a Zen 5 core: they are the documentation's
  sample, about a Ryzen 7 2700X, so the core counts are upper estimates.
- RAID 6 writing at the data drives' streaming rate.

**A caution the page shows.** StorageReview's FIO run on this array measured
2,199 MB/s of sequential read on four threads, 6% from the model's 2,066 MB/s.
Its 4 KiB random read measured 256 IOPS on one thread and 919 on four, at
latencies that imply about 32 and 128 requests outstanding. The drive model
gives about 1,252 and 1,766 IOPS for twelve drives at those depths. The
measurement is between a fifth and a half of the model. If chunk reads fall
short the same way, restore and verify take two to five times longer than the
twin shows. Its sequential write, 3,727 MB/s, is more than twelve of the twin's
drives stream at their outer edge, so a cache took part of that test and the
twin does not use it.

**Not found, and not modelled:**

- Dell's PERC 12 guide (strip sizes) and the R5715 manuals: Dell's support site
  returns HTTP 403 to automated readers. The report does not say which
  controller its RAID 6 array used.
- Operating temperature, per-component power and any thermal restriction
  table. The twin has no power or thermal model; "85 W" is the difference
  between two TDP ratings.
- The 16 x 2.5-inch chassis, RAID 10 and 24 TB drives: the drive model covers
  RAID 6 on the tested drive class only.
- One backup stream is limited to about one thread of TLS; an ingest at the
  array's rate needs two or more clients sending at once. Garbage collection,
  the metadata cache Proxmox recommends for hard drives, and chunk placement
  closer than uniform are not modelled.

## Where the catalog item and the build differ

| Catalog item (DCI-277) | Built | Why |
|---|---|---|
| "Dell tested" the backup target | StorageReview tested; Dell publishes the report | the InfoHub page is filed under 3rd Party Briefs |
| The test implies a fast link | the test had 1 GbE and was limited by it | the report says so; kept as `as-tested-1gbe` |
| Drive 270 / 196 / 122 MB/s, set 1.96 GB/s, ingest about 13 minutes | 285 / 206.6 / 128.25, 2.07 GB/s, 12.1 minutes | follows `twinkit.hdd` as DCI-278 landed |
| Verify at 16 readers | 16 in the story; 1, 4 and 32 offered | Proxmox's default is 1 read thread: 13.33 days |
| Verify occupies about 0.4 of a core | 0.6 | the item left out the expansion to plain bytes |
| The processor is nearly idle | 6.91 of 8 cores during ingest | the server checks every uploaded chunk |
| SHA-256 1.5 GB/s and zstd 1 GB/s a core | 783.43 MB/s a thread to verify, 1,267.41 MB/s of TLS | Proxmox's documented sample |
| `bays`, `drive_tb`, `raid` as build fields | fixed to the tested array | the drive model is RAID 6 on one drive class |
| `nic_gbe` 10 or 25 | 1, 10 or 25 | the test's own link |
| Pinned table until DCI-278 lands | generated from `twinkit.hdd` and pinned, with a test that recomputes it | keeps the engine free of the simulator |
