# PhysicsDataDomain: the model behind ingest, the stream bands and the licence

This file holds the derivations the engine rests on. The capacity ledger is
described in `README.md`; this file covers three additions made on
2026-12-05: the fingerprint index from first principles (DCI-053), today's
bytes stage by stage (DCI-051), and licensed capacity on the DD6410 (DCI-052).

Code: `backend/app/index_model.py` (pure functions), `backend/app/engine.py`
(the day loop). Checks: `backend/tests/test_index_model.py`,
`backend/tests/test_engine.py`, `backend/tests/test_properties.py`.

## 1. The fingerprint index (DCI-053)

### What it replaced

Until 2026-12-05 ingest was one guessed curve: once
`unique_chunks × 64 B × 5 %` passed the appliance's index RAM, ingest was
divided by `1 + 1.5 × pressure`. The 5 % and the 1.5 were estimates with no
mechanism behind them, and the curve said the wrong thing: that the index
lives in RAM and "spills". In Data Domain's published design the full index
is on disk by design, and RAM holds a filter and a cache.

### The published design

Zhu, Li and Patterson, "Avoiding the Disk Bottleneck in the Data Domain
Deduplication File System", USENIX FAST 2008
(<https://www.usenix.org/legacy/event/fast08/tech/full_papers/zhu/zhu.pdf>,
read in full on 2026-12-05). Three techniques:

- **Summary Vector**: a Bloom filter over every stored segment's
  fingerprint. It can say "certainly new" without touching disk.
- **Stream-Informed Segment Layout (SISL)**: new segments are packed into
  containers in the order the stream wrote them.
- **Locality Preserved Caching (LPC)**: when one segment is found in the
  on-disk index, the metadata section of its whole container is loaded into
  a segment cache, LRU by container.

Figures re-checked in the paper (section 4.2): "a container size of 4 MB,
an average segment size of 8 KB, and a Ziv-Lempel compression ratio of 2,
yield about 1K segments in a container", and "a segment descriptor size of
64 bytes". The spec draft assumed a 4.5 MB container and 576 chunks; the
paper's figure is 4 MB, and the number of chunks per container depends on
the compression they were written at. The engine uses
`K = (4 MiB / 8 KiB) × cf = 512 × cf`, which gives the paper's ~1K at
`cf = 2`.

Order of checks (section 4.4, quoted): segment cache first; on a miss, the
Summary Vector; if the vector says "maybe", the on-disk index, and on a hit
the container's metadata is loaded into the cache.

### Terms

| Symbol | Meaning | Value |
|---|---|---|
| `S` | chunk (segment) size | 8 KiB (FAST 2008) |
| `K` | chunks per container | `512 × cf` (FAST 2008) |
| `s` | chunks per change region | 128 (1 MiB, estimate) |
| `r` | regions per container | `K / s` |
| `c` | fraction of regions rewritten per day | the dataset's daily change |
| `n` | incremental backups since the full the image descends from | tracked per day |
| `b` | Summary Vector bits per unique chunk | vector bits ÷ unique chunks |
| `k` | hash functions | 4 (FAST 2008: "m/n is about 8 ... k around 4 or 5") |
| `f` | Summary Vector false-positive rate | `(1 − e^(−k/b))^k` |
| `m` | cache misses per duplicate chunk | below |
| `ν` | novel share of today's chunks | unique logical ÷ logical |
| `Q` | random reads per second, all data drives | drives × per-drive IOPS (estimate) |

The engine uses the paper's fixed `k = 4`, not the best real-valued `k`.
`bloom_fpr(b)` without `k` gives the optimum `0.6185^b` and the tests pin
both; at `b = 8`, `k = 4` gives 2.4 % against 2.1 % at the optimum.

### Disk reads per incoming chunk

A novel chunk misses the cache. The vector clears it with probability
`1 − f` (no read) or falsely says "maybe" (one wasted index read). A
duplicate chunk hits the cache with probability `1 − m`; on a miss it costs
one index read and one container-metadata read. So

```
L = ν · f + (1 − ν) · 2m
```

### The cache miss rate from the age of the data

SISL writes each day's new regions contiguously in stream order. A region
last written `k` days ago sits in day `k`'s log segment, which held `c·N`
chunks when written (`N` the image size in chunks); the base full's segment
held `N`. The fraction of day `k`'s segment that today's stream still
contains is `(1 − c)^k`; for the base, `(1 − c)^n`.

**Large cache** (every container loaded at most once per backup). A
container covers `r` regions, each still live independently with
probability `p`, so it is touched with probability `1 − (1 − p)^r`.
Containers touched over duplicate chunks `N(1 − c)`:

```
m_∞(c, n) = [ (1/K)(1 − (1 − (1−c)^n)^r) + Σ_{k=1}^{n−1} (c/K)(1 − (1 − (1−c)^k)^r) ] / (1 − c)
```

Limits, each a test: `n = 1` gives `1/(K(1 − c))`, one load per container
of sequential data; `c = 0` gives `1/K` at every depth; as old segments thin
out each surviving region costs its own container and `m → 1/s`. The ratio
`K/s` is the most fragmentation can cost on the duplicate path.

The engine does not assume a constant `c`. It keeps one record per log
segment (its size, the part of it today's stream still contains, the `K` it
was packed at) and sums the same expression over them
(`segment_miss_rate`). With a constant rate this is `m_∞` exactly, to
1e-12 (`test_segment_form_is_the_closed_form_for_a_constant_rate`), and a
change-rate event, a ransomware day or a re-baseline changes the history
the sum runs over.

**Single-container cache** (`M = 1`): a miss at every break in stored
adjacency. Two stream-adjacent duplicate regions are stored together only
if they were last written on the same day:

```
π = c(1 − (1−c)^{2(n−1)})/(2 − c) + (1 − c)^{2(n−1)}
E = s / (1 − (1 − c)π)
m_1 ≈ 1/E + (1 − 1/E)/K
```

It runs up to about 10 % high because it assumes extents start anywhere in a
container, while they start on region boundaries. It is documented and
tested as an upper approximation, and the engine does not use it.

**Finite cache** (`miss_rate_finite`): the characteristic-time (Che)
approximation for LRU. A container stays cached for `T` stream regions, the
span in which the stream touches `M` distinct containers. It tends to `m_∞`
as `M` grows and is within 10 % of the simulation at 8, 32 and 128
containers.

### Checked against a seeded simulation

`tests/lpc_simulation.py` builds 20,000 regions of 128 chunks in containers
of 576, writes a stream-order log, applies a seeded random change pattern
each day, and runs an exact LRU cache over the last day's duplicate stream.
On the nine rows of the spec's table (`c` from 1 % to 10 %, `n` from 1 to
90): `m_∞` agrees within 5 %; `m_1` is between the simulation and 15 % above
it; the finite-cache approximation is within 10 % at 8, 32 and 128
containers; at 32 containers and 90 days the miss rate is more than 1.4 ×
the large-cache value, so the cache size matters until it is large.

Each appliance's estimated RAM buys a cache of more than 10,000 containers.
At that size the finite-cache value equals `m_∞` within 1 % for every case
tested (up to 729 days), which is why the engine uses `m_∞`.

### Ingest: three ceilings

```
G_disk  = Q · S / L                         lookups, logical bytes/s
G_write = W_seq / (novel physical per logical byte)
G_cpu   = Dell's maximum with DD Boost      (the spec sheet's TB/hr)
ingest  = min(G_disk, G_write, G_cpu)
```

A ceiling that does not exist today (no lookup reaches disk, nothing novel
to write) is reported as none. The trace names the one that binds
(`ingestLimit`). The spec asked for a per-core fingerprinting rate as the
CPU ceiling; Dell publishes no such figure, so the engine uses the one
published throughput per appliance, Dell's maximum with DD Boost, as the
appliance's own ceiling.

### What it shows

At 3 % daily change and 90-day retention, day 2 to day 91, RAM unchanged:

| Appliance (estimated drives) | full | disk ceiling | window |
|---|---|---|---|
| DD3410 (12 HDD) | 10 TB | 4.25 → 1.47 GB/s | 0.65 → 1.90 h (2.9 ×) |
| DD6410 (20 HDD) | 30 TB | 7.13 → 2.88 GB/s | 1.17 → 2.90 h (2.5 ×) |
| DD9910 (180 HDD) | 100 TB | 64.2 → 25.7 GB/s | 0.77 → 1.08 h (1.4 ×) |

On the DD9910 Dell's DD Boost maximum binds on day 2, so the window grows by
less than the disk ceiling fell; by day 91 the disks bind. On the DD9910F
(flash) the disks never bind and the same fragmentation costs nothing.

Two effects move the disk ceiling: the cache misses more as the image
fragments across more days of log, and the Summary Vector thins as unique
chunks accumulate behind a fixed RAM budget. The guided scenario "The index
is on disk, and the disk gets slower" separates them, and the test
`test_the_guided_index_scenario_says_what_the_trace_says` holds its prose to
the trace.

The real "index outgrows RAM" knee is the Summary Vector on a day when
every chunk is novel (a first full, a host-encrypted day), where
`G_disk = Q·S/f`. On 3,000 random reads a second that crosses 1 GB/s at
`f ≈ 2.5 %`, which the best filter reaches at about 7.7 bits per chunk.

### What this model does not capture

- **Change is independent per region.** Real estates have hot regions that
  change daily and cold ones that never do. A two-class mixture is the
  first extension.
- **No cleaning defragmentation.** Data Domain's cleaner copies live chunks
  forward into new containers, which partly defragments. The model ignores
  it, so fragmentation here is an upper bound. A longer retention does not
  change the miss rate in this model; it only thins the Summary Vector.
- **Data Domain's actual cache and prefetch policies are not public.** The
  model is SISL as published in 2008.
- **Absolute GB/s rest on estimates**: drive counts, 100 random reads a
  second per hard drive (the paper's 10 ms access), 20,000 per flash drive,
  sequential write rates, and an even RAM split between vector and cache.
  The lesson is in ratios across days, which those estimates cancel out of.
- **Restore is a coarse ceiling** (below), for the newest backup only.
  `PhysicsResilience`'s constant restore throughput is not fed by it.
- The client side of DD Boost (reading and fingerprinting every logical
  byte on the source) is outside the appliance ingest time.

### Restore ceiling (TI-091)

A restore reads every chunk of the chosen backup, so containers per chunk
`χ` is taken over all live image chunks: the same sum as `m_∞`, over every
segment including today's. At depth 0 it is `1/K`.

```
loads/s  = data drives / (1/IOPS + container bytes / sequential read rate)
restore  = min(loads/s × S/χ, Dell's maximum with DD Boost)
hours    = logical bytes of the backup / restore
```

DD3410, first full: 12 / (10 ms + 4 MiB / 200 MB/s) = 387 loads a second,
`K = 870`, so one load returns 7.1 MB and the ceiling is 2.8 GB/s. At depth
89 (3 % a day) a load returns 2.8 MB and the ceiling is 1.1 GB/s.

Read rates are taken equal to the write rates (estimates). The DD Boost
figure is a backup rate reused as the appliance's ceiling, an assumption.
No read-ahead, restore cache, copy-forward, stream limit, network or client
is modelled, so the figure is not a bound in either direction; the DD9910F
cap of 130 TB/hr is well above the 51 TB/hr of the Dell and Commvault test
cited in `README.md`.

## 2. Today's bytes, stage by stage (DCI-051)

Two fields expose quantities the ledger already computed:

- `todaysUniqueLogicalTb`: logical bytes that matched no stored chunk. The
  whole backup on a first full, on every host-encrypted day, and on the
  first clear backup after encryption is switched off; otherwise churn plus
  newly encrypted data.
- `todaysStrandedTb`: physical bytes moved from the current image into
  history today.

Identities, asserted every day of every guided scenario and preset and on
200 generated scenarios:

1. `novel ≤ unique ≤ logical`.
2. On host-encrypted days all three are equal.
3. With entropy 100 and no encryption, unique = novel: compression is gone,
   dedupe is intact.
4. The capacity identity is untouched: stranded bytes move inside the store
   and do not appear in `physical(t) − physical(t−1)`.

`frontend/src/streamBands.ts` maps these to band widths on one linear scale
per run (the run's largest backup is 4 map units). A band under 0.4 units is
drawn at 0.4 with a diamond and a "not to scale" title. The labels under DD
Boost and the chunker are `logical ÷ unique` and `unique ÷ novel`; under
1.05 they are drawn in the warning colour.

## 3. Licensed capacity on the DD6410 (DCI-052)

The DD6410 is sold as a licence in 4 TBu steps from 12 TBu, on disks
installed in six fixed configurations. Sources and their three
disagreements are in the appliance's `source` in `constants.py` and in
`README.md`.

- The store is full at the licence, not at the installed disks.
- `add-licence` raises the licence by whole steps (rounded up). A request
  past the installed tier's Active Tier figure is refused and logged.
- `add-shelf` moves to the next tier after a lead time; the ceiling rises
  on arrival and the licence does not.
- A planning line is logged when the trend over the last 10 days reaches the
  installed ceiling within the 21-day shelf lead time (an estimate; Dell
  publishes none).
- The installed tier also sets the drive count, so a larger tier has a
  higher disk ceiling on ingest.

Table 3's usable figures are used as printed. They are not derived from raw
TB: the 256 TBu at four shelves is below what the lower tiers' ratio would
predict.

## The cleaning schedule (DCI-294): what is still left out

`engine.simulate_cleaning` puts the cleaner on a schedule and adds Retention
Lock (README, "The cleaner's schedule and Retention Lock"). Two things about
cleaning are still not modelled, with or without a policy:

- **The 50% throttle.** A clean reclaims everything reclaimable on the day it
  runs. A real clean takes hours at the default throttle and may need
  repeating, so the real peak before a clean is a little higher than
  `S + d(c - 1)`.
- **Cleaning defragmentation.** The cleaner's copy-forward still does not
  re-pack the log, so the lookup and restore figures are unchanged by the
  schedule, and a daily clean carries no fragmentation cost.

Chunks waiting for a clean, held by a lock or orphaned stay in the
fingerprint index (`unique_chunks_m`, `index_gb`), and backups the lock kept
count in `generations_retained` and `logical_tb`: they are still files on
the appliance. Deleted backups waiting for the clean do not.
