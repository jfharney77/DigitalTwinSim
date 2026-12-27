# DCI-053 The fingerprint index from first principles: summary vector, locality cache and fragmentation replace PhysicsDataDomain's ingest knee

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-05

## Summary

`PhysicsDataDomain` slows ingest with one guessed curve: once
`unique_chunks × 64 B × 5 %` exceeds the appliance's index RAM, ingest is
divided by `1 + 1.5 × pressure`. The constants' own source note says the
5 % is "a modeling stand-in" for the design in Zhu, Li and Patterson (FAST
2008), which the twin already cites: a Bloom-filter summary vector in RAM
and a locality-preserved cache of container metadata, over a log written in
stream order. This item replaces the guess with that mechanism, worked out
here. The result changes the lesson. With realistic RAM the summary vector
almost never matters; what slows a Data Domain over months is
**fragmentation**: as retention grows, today's unchanged data sits in
containers written on many different days, so each container fetched for
the cache serves fewer of today's chunks and the disks do more seeks per
gigabyte. At 3 % daily change the disk-limited ceiling falls from about
7.0 GB/s the day after a full to about 3.3 GB/s after 90 days, with no
change in RAM at all.

## Motivation

- The current knee is the largest unsourced effect in the twin: three
  estimated constants (`ram_resident_fraction`, `index_entry_bytes`,
  `index_knee_factor`) produce the ingest lesson, and DCI-050's sensitivity
  sweep would flag it.
- It reaches the wrong conclusion for the wrong reason: it says index RAM
  runs out, then lookups "spill". In SISL the full index is on disk by
  design; RAM holds a filter and a cache.
- Fragmentation is the real operational story (backup windows that creep
  out over months, restores of old generations that read slowly) and it
  follows from the twin's own change-rate and retention sliders.

## Current state

All paths on `add-ai-factory-twins` (head `bf67a14`).

- `PhysicsDataDomain/backend/app/engine.py`, end of the day loop:
  `unique_chunks = physical_data * 1e12 / chunk_bytes`;
  `index_gb = unique_chunks * entry_bytes * ram_fraction / 1e9`;
  `pressure = max(0, index_gb / appliance.index_ram_gb - 1)`;
  `ingest = base_ingest_gbps / (1 + knee * pressure)`.
- `constants.py`: `avg_chunk_kb` 8 (FAST 2008), `index_entry_bytes` 64,
  `ram_resident_fraction` 0.05, `index_knee_factor` 1.5, all estimates
  except the chunk size's source.
- `tests/test_engine.py::test_index_knee_degrades_ingest_before_the_store_fills`
  pins the current behaviour on the DD3410.
- The engine already tracks each day's churn, the stranded history window
  and retention, which is everything the age distribution below needs.

## Proposed design

### 1. Terms

- Chunk size `S` (8 KiB). Container holds `K` chunks: FAST 2008 describes
  ~4.5 MB containers, so `K ≈ 576` (re-check the figure in the paper before
  pinning it).
- Change region: the data changes in contiguous regions of `s` chunks
  (estimate; 1 MiB, `s = 128`). Each region changes on a given day with
  probability `c` (the twin's `daily_change_pct / 100`), independently.
- `n`: number of incremental backups since the last full that the current
  image descends from.
- Summary vector: Bloom filter of `b` bits per unique chunk with the
  optimal number of hash functions, false-positive rate
  `f(b) = 0.6185^b`.
- Locality-preserved cache (LPC): holds the fingerprints of the last `M`
  containers loaded, LRU.
- Disk random IOPS budget `Q` (estimate per HDD × data-drive count).

### 2. What each incoming chunk costs in disk I/O

Order of checks, as in SISL: LPC first, then the summary vector, then the
on-disk index.

- A novel chunk (fraction `ν` of today's chunks) misses the cache; the
  summary vector says "absent" with probability `1 − f(b)` (no I/O) or
  falsely "maybe" (one wasted index read).
- A duplicate chunk hits the LPC with probability `1 − m`. On a miss, one
  index read finds its container and one read loads that container's
  metadata into the LPC.

Expected random I/Os per incoming chunk:

```
L = ν · f(b) + (1 − ν) · 2m
```

### 3. The cache miss rate from the age of the data

The stream-informed layout writes each day's new regions contiguously in
stream order. A region last written `k` days ago sits in day `k`'s log
segment, which held `c·N` chunks when written (`N` the image size in
chunks); the base full's segment held `N`. Of day `k`'s segment, the
fraction still referenced by today's stream as duplicates is
`(1 − c)^k` (unchanged on each of the `k` days since, today included); for
the base, `(1 − c)^n`.

**Large cache bound** (`M` at least the number of segments in play): each
container that holds at least one of today's duplicates is loaded once.
A container covers `r = K/s` regions, each live independently, so it is
touched with probability `1 − (1 − p)^r`. Dividing containers touched by
today's duplicate chunks `N(1 − c)`:

```
m_∞(c, n) = [ (1/K)(1 − (1 − (1−c)^n)^r) + Σ_{k=1}^{n−1} (c/K)(1 − (1 − (1−c)^k)^r) ] / (1 − c)
```

Limits: `n = 1` gives `m ≈ 1/(K(1 − c))`, one load per container of
sequential data. As the live fraction of old segments falls, each surviving
region costs its own container and `m → 1/s`. The ratio of the two, `K/s`
(4.5 here), is the most fragmentation can cost on the duplicate path.

**Single-container cache** (`M = 1`): misses happen at every break in
stored adjacency. Two stream-adjacent duplicate regions are stored
adjacently iff they were last written on the same day. Conditioned on both
being unchanged today, their ages are independent with
`q_k = c(1 − c)^{k−1}` for `k = 1..n−1` and `q_base = (1 − c)^{n−1}`, so

```
π = Σ q_k² + q_base² = c(1 − (1−c)^{2(n−1)})/(2 − c) + (1 − c)^{2(n−1)}
E = s / (1 − (1 − c)π)            (mean stored-contiguous extent, chunks)
m_1 ≈ 1/E + (1 − 1/E)/K
```

### 4. Checked against a seeded simulation

A discrete check was run while writing this spec: 20,000 regions of 128
chunks, containers of 576 chunks, a stream-order log, a random change
pattern per day (seed 7), and an exact LRU cache over the last day's
duplicate stream. Misses per duplicate chunk:

| c | n | m_1 formula | m_1 sim | m_∞ formula | m_∞ sim | sim, M = 32 |
|---|---|---|---|---|---|---|
| 0.01 | 1 | 0.00181 | 0.00175 | 0.00175 | 0.00175 | 0.00175 |
| 0.01 | 30 | 0.00521 | 0.00479 | 0.00226 | 0.00226 | 0.00314 |
| 0.01 | 90 | 0.00821 | 0.00749 | 0.00311 | 0.00316 | 0.00577 |
| 0.03 | 1 | 0.00197 | 0.00179 | 0.00179 | 0.00179 | 0.00179 |
| 0.03 | 7 | 0.00425 | 0.00389 | 0.00211 | 0.00212 | 0.00218 |
| 0.03 | 30 | 0.00815 | 0.00740 | 0.00313 | 0.00317 | 0.00428 |
| 0.03 | 90 | 0.00939 | 0.00855 | 0.00380 | 0.00396 | 0.00609 |
| 0.10 | 7 | 0.00729 | 0.00650 | 0.00297 | 0.00300 | 0.00300 |
| 0.10 | 90 | 0.00917 | 0.00829 | 0.00391 | 0.00407 | 0.00415 |

`m_∞` agrees with the simulation to within 4 %. `m_1` runs about 10 % high:
it assumes extents start at a uniformly random offset in a container, but
extents start on region boundaries and `K/s = 4.5`, so the offsets are not
uniform. The engine uses `m_∞`, and the finite-cache column shows why the
cache size `M` must be a parameter, not an assumption: at `M = 32` and 90
days the miss rate is 1.5× the large-cache value.

### 5. Ingest

Three ceilings, each from a stated quantity:

```
G_disk  = Q · S / L                         (lookup-limited, logical bytes/s)
G_write = W_seq / (novel physical per logical byte)
G_cpu   = per-appliance fingerprinting rate  (estimate)
ingest  = min(G_disk, G_write, G_cpu)
```

Worked numbers, `Q = 20 HDDs × 150 IOPS = 3000` (estimate), `c = 0.03`,
`ν = 0.03`, `b = 13`:

| n | m_∞ | L (I/O per chunk) | G_disk |
|---|---|---|---|
| 1 | 0.00179 | 0.00353 | 6.96 GB/s |
| 7 | 0.00211 | 0.00415 | 5.92 GB/s |
| 30 | 0.00313 | 0.00613 | 4.01 GB/s |
| 90 | 0.00380 | 0.00744 | 3.30 GB/s |

The summary vector, by contrast: with the twin's 8 GB DD3410 index-RAM
estimate as the filter budget, a full 40 TB store gives `b ≈ 13.1` bits per
chunk and `f ≈ 0.0018`; it only bites on a first full or an encrypted day
(`ν ≈ 1`), where `G_disk = Q·S/f`. It needs `b` below about 7.7 bits
(`f > 2.5 %`) before a first full drops under 1 GB/s on these disks. That is
the real "index outgrows RAM" knee, and it sits far later than the
current model's.

### 6. Restores (stated, not built)

Restoring generation `g` days old reads its chunks in stream order; the
seeks per gigabyte follow the same `m` with `n` set to that generation's
depth. The spec records this so `PhysicsResilience`'s constant restore
throughput can be fed later; this item does not change that twin.

### 7. Data model

New constants (each with a source or `estimated=True`): `container_mb`,
`change_region_kib`, `lpc_containers`, `hdd_random_iops`,
`hdd_seq_write_mbps`, `filter_ram_fraction`, `fingerprint_gbps_per_core`.
New `Appliance` fields: `data_drives`, `cores` (where Dell publishes them;
estimates otherwise). New `SimState` fields: `chain_depth` (`n`),
`lpc_miss_rate`, `filter_fpr`, `io_per_chunk`, `ingest_limit` (one of
`disk`, `write`, `cpu`). Remove `index_knee_factor` and
`ram_resident_fraction`; keep `index_gb` for display only.

Cleaning in Data Domain copies live chunks forward into new containers,
which partly defragments. The base model ignores this (an upper bound on
fragmentation); a `cleaning_defrag` switch can reset the depth of
copied-forward segments, and its effect is reported separately.

## Implementation steps

1. Write `PhysicsDataDomain/spec_index.md` with the derivation above,
   re-checking the container size and the SISL check order in the FAST
   2008 paper, and the Bloom-filter optimum from a standard source.
2. Write a pure `index_model.py`: `bloom_fpr(b)`, `miss_rate_inf(c, n, K,
   s)`, `miss_rate_lru(...)` as the seeded discrete simulation (test-only
   helper), `io_per_chunk(...)`, `ingest_ceilings(...)`.
3. Pin the table in section 4 and the ingest table in section 5 as tests,
   tolerances stated.
4. Swap the engine's knee for `ingest_ceilings`; track `n` per day (reset
   by a full or a host-encryption baseline; the model treats the
   ransomware-encrypted share as changed regions).
5. Re-baseline `test_index_knee_degrades_ingest_before_the_store_fills`:
   replace it with "the backup window grows with retention at fixed RAM"
   and "the first-full rate falls only when bits per chunk drop below 8".
6. Instruments: show `io_per_chunk` and which ceiling binds.

## Acceptance criteria

- `miss_rate_inf` matches the seeded simulation within 5 % on the nine
  table rows; `m_1` is documented as an upper approximation.
- Every new constant has a source or is flagged estimated, and the UI badges
  readouts derived from estimates, as the twin already does.
- At 3 % change and 90-day retention the backup window on the DD9910 grows
  by at least 1.5× between day 2 and day 91 with RAM unchanged, whenever the disk ceiling is the one that binds.
- The ransomware and host-encryption presets keep their current lessons
  (entropy alarm day, capacity notice day) unchanged.

## Effort estimate with reasoning

XL, deep reasoning. The derivation, its checks against simulation, the
literature re-reads (FAST 2008 container size and check order, Bloom
optimum, HDD IOPS), and the re-baselining of tests that encode the old knee
are long verification passes rather than typing. About 400k to 700k tokens,
mostly in steps 1, 3 and 5.

## Risks

- Real change is not independent per region; hot regions change daily and
  cold ones never. A two-class mixture (hot fraction `h` at rate `c_h`) is
  the first extension and should be specified before coding if the single
  rate gives implausible windows.
- Data Domain's actual cache and prefetch policies are not public in
  detail; the model is SISL as published, labelled as such.
- HDD IOPS and the CPU ceiling are estimates and dominate absolute GB/s;
  the lesson rests on ratios, which they cancel out of.

## Status history

- 2026-12-05: Proposed. Formulas and both tables computed while writing
  the spec (closed forms plus a seeded discrete simulation).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsDataDomain/backend/app/index_model.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built; ingest fields changed. Differs from this spec or still missing: Two labs now grade ingest time.
