# DCI-278 Why a hard-drive backup store verifies about eight times slower than it streams: a positioning-time model for a 7,200 rpm drive (square-root seek curve, rotation, zoned transfer rate, shortest-positioning-time-first queueing) and a fork-join model of chunk reads across RAID 6 strips, which derives the ME5 twin's flat 80 IOPS from first principles and finds that a 2 MiB chunk store on twelve 20 TB drives verifies at about 236 MB/s with 64 KiB strips against 1.96 GB/s streaming, and that a 1 MiB strip more than doubles it (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 600k tokens: deriving the
  seek, rotation and zoning terms and their order statistics under a
  queue, building and validating an event-driven fork-join simulation,
  checking it against published drive figures without inventing them,
  and fitting a closed form fast enough for the UI)
- **Added:** 2026-12-13

## Summary

Every hard-drive twin in the repo treats a drive as a constant: `PhysicsME5`
uses 80 IOPS and an 8 ms service time for a 7.2k drive, and a flat
rebuild rate. That is enough until the question is "how fast can this
box read data that is scattered?", which is exactly what restore and
verify do in a deduplicating backup store (DCI-277's R5715), and what an
array does under random load at different queue depths.

This item builds `twinkit/hdd.py`, a physically grounded drive model,
and `twinkit/stripe.py`, a fork-join model of reading variable-size
chunks from a striped RAID 6 set. A scratch implementation for this spec
gives:

| Result (scratch model, estimates) | Value |
|---|---|
| Mean seek, uniform random | 8.77 ms |
| 4 KiB random reads at queue depth 1 | 77 IOPS (ME5's constant is 80) |
| 4 KiB random at queue depth 4 / 8 / 16 / 32 | 112 / 134 / 163 / 199 IOPS |
| Streaming rate, outer / averaged / inner | 270 / 196 / 122 MB/s |
| RAID 6 of 12, streaming (10 data drives) | 1.96 GB/s |
| 2 MiB chunks, 64 KiB strips, 1 / 4 / 16 / 64 readers | 121 / 170 / 236 / 313 MB/s |
| 2 MiB chunks, 1 MiB strips, same readers | 106 / 290 / 540 / 761 MB/s |
| 4 MiB chunks, 64 KiB strips | 229 / 316 / 433 / 555 MB/s |
| 4 MiB chunks, 1 MiB strips | 194 / 417 / 674 / 911 MB/s |

Two findings matter for the twins:

1. **Small strips spread one chunk over every drive.** A 2 MiB chunk in
   64 KiB strips touches all ten data drives, so every drive pays a full
   positioning time (about 13 ms) to move about 205 KiB (about 1 ms of
   transfer). In 1 MiB strips the same chunk touches two or three
   drives, so the other drives serve other chunks in parallel. With
   enough readers the larger strip wins by 2.3 times.
2. **With one reader, small strips win slightly** (121 against 106 MB/s
   for 2 MiB chunks): the chunk's latency is the slowest of its parts,
   and fewer, larger parts take longer each. The crossover is at about
   two readers, which is why "use a big stripe for backup" is right for
   a verify job and wrong for a single-stream restore tool that issues
   one chunk at a time.

## Motivation

- DCI-277 needs restore and verify times that come from the drives'
  mechanics, not from a guess, because the "verify takes a week" lesson
  rests on them.
- The ME5 twin's constants become derived values with a stated basis,
  and its random-load figures can respond to queue depth instead of
  staying flat.
- The model is reusable: PowerScale's H710 and A310 (DCI-047, DCI-268),
  PowerProtect and Data Domain's disk shelves and ObjectScale's HDD nodes
  all read scattered data from hard drives.

## Current state

- `PhysicsME5/backend/app/constants.py` on `add-ai-factory-twins`
  (`5f368ec`): `hdd_72k_iops = 80`, `hdd_10k_iops = 170`,
  `hdd_72k_latency_ms` and `hdd_latency_ms` as estimates "seek +
  rotational latency", and `hdd_rebuild_mbps` flat.
- `physics_specs/02-storage-platforms.md` sets HDD latency at about 8 ms
  as an estimate and an M/M/1 knee for queueing.
- `twinkit/` has no storage-media module (`ls twinkit`: models, units,
  viz, flow, labs and others).
- No catalog item models seek curves, rotation, zoning or queue
  reordering (searched for NCQ, seek, rotational, strip size: only
  DCI-053's index lookups and DCI-138's object read tail mention seeks,
  each with a fixed cost).

## Proposed design

### 1. One drive

Constants (all estimates for a 20 TB, 7,200 rpm enterprise drive, each
to be read from a datasheet where one publishes it):

| Symbol | Meaning | Value |
|---|---|---|
| `rpm` | spindle speed | 7,200 (published on every datasheet) |
| `T` | one revolution | 60,000 / rpm = 8.333 ms |
| `t_min` | track-to-track seek | 0.5 ms |
| `t_full` | full-stroke seek | 16 ms |
| `rho` | inner / outer data radius | 0.45 |
| `R_out` | outer-zone streaming rate | 270 MB/s (datasheet "max sustained") |

**Seek curve.** For a stroke fraction `d` in (0, 1]:

    t_seek(d) = t_min + (t_full - t_min) * sqrt(d),   t_seek(0) = 0

The square root follows from a constant-acceleration arm (distance
grows with the square of time); long seeks become coast-limited and
closer to linear, which the implementation adds as a second segment
above `d0 = 0.3` if a datasheet's average-seek figure demands it. For
two independent uniform positions, `|U1 - U2|` has density `2(1 - x)`,
so

    E[sqrt|U1 - U2|] = integral_0^1 2(1 - x) x^(1/2) dx = 2(2/3 - 2/5) = 8/15

and the mean seek is `0.5 + 15.5 * 8/15 = 8.77 ms`. Adding half a
revolution gives a 12.93 ms service time for a small read, so 77 IOPS at
queue depth 1, within 4 % of ME5's 80.

**Zoned recording.** Bytes per track grow with radius, so with logical
position `f` in [0, 1] (0 at the outer edge) the radius is

    r(f) = sqrt(1 - f (1 - rho^2))       (outer radius = 1)

because the area swept, not the radius, grows linearly with bytes. The
transfer rate is `R(f) = R_out * r(f)` and the arm's stroke position is
`x(f) = (1 - r(f)) / (1 - rho)`. The time-weighted mean rate over all
bytes (the harmonic mean of `R`) is 196 MB/s; the innermost zone runs at
122 MB/s.

**Queueing.** With `Q` requests outstanding, the drive serves the one
with the shortest positioning time: seek to its track, then wait for
its sector. If `S` is the seek and `W` the rotational wait after it, the
positioning time is `P = S + W`, and for `Q` independent candidates

    E[min P] = integral_0^inf Pr(P > t)^Q dt

There is no simple closed form because `S` and `W` are coupled through
the arm's start position and the platter's angle, so the module computes
it two ways: an exact event-driven simulation (state: arm position,
platter angle, queue; the angle advances during idle time as well as
service), and a fitted closed form `iops(Q) = iops(1) * Q^a` for the UI,
with `a` fitted per request size (the scratch run gives `a` near 0.27
for 4 KiB, 0.22 for 256 KiB and 0.17 for 1 MiB, as transfer time takes a
growing share). The fit's error against the simulation is reported, not
assumed.

### 2. Chunks on a RAID 6 set

A chunk of `c` bytes starts at a uniformly random offset `o` within a
strip of `s` bytes and covers `k = ceil((o + c) / s)` strips. Strips are
laid across `n` drives with two rotating parity positions per row
(`n - 2` data strips a row, left-symmetric), so the chunk's parts land on
`min(k, n - 2)` distinct drives, each part carrying the strips that fall
on that drive. A chunk is complete when its slowest part completes
(fork-join), so with `P` readers keeping `P` chunks outstanding, Little's
law gives

    throughput = P * c / E[max over parts of part latency]

and each drive's queue depth is about `P * E[drives touched] / n`.

Two limits check the simulation: with `s >= c` and many readers it
approaches `n_data` drives each serving `c`-sized reads at their queued
rate; with `P = 1` it is one chunk's fork-join latency. Parity is not
read on a healthy set (a degraded set reads it, and the module takes a
`failed_drives` input for that case).

### 3. Data model (`twinkit/hdd.py`, `twinkit/stripe.py`)

```python
@dataclass(frozen=True)
class DriveSpec:
    rpm: int
    t_min_ms: float
    t_full_ms: float
    rho: float
    r_out_mbs: float
    source: str                     # datasheet name, or "estimate"

def mean_seek_ms(d: DriveSpec) -> float
def streaming_mbs(d: DriveSpec, f: float | None = None) -> float     # None: time-weighted mean
def random_iops(d: DriveSpec, size_bytes: int, queue: int, seed: int = 0) -> float

@dataclass(frozen=True)
class StripeSet:
    drive: DriveSpec
    drives: int
    parity: int                     # 2 for RAID 6
    strip_bytes: int
    failed_drives: int = 0

def chunk_read_mbs(s: StripeSet, chunk_bytes: int, readers: int, seed: int = 0) -> float
def chunk_read_table(...) -> list[dict]          # the grid above, for tests and the UI
```

All functions are pure and seeded, so traces stay deterministic.

### 4. Algorithm

1. Event queue of (time, drive, chunk id, bytes). Each drive keeps its
   arm position, platter angle and queue.
2. When a drive is free and its queue is non-empty, pick the request
   with the least seek-plus-wait from the current arm and angle; advance
   the angle by elapsed idle time first.
3. A chunk's completion fires when its last part completes; a reader then
   issues the next chunk at a fresh random position.
4. Warm up for 500 chunks, measure 5,000, report the mean and a 95 %
   interval from 10 seeds.
5. Fit the closed forms on a grid and store the coefficients with the
   fit error.

### 5. Applying it

- `PhysicsME5`: derive `hdd_72k_iops` (77 at QD 1) and its latency from
  `DriveSpec`, keep the trace byte-identical by pinning the derived
  value where the golden digest needs it, and add queue depth as a lab
  input.
- DCI-277 (R5715): replace its pinned restore and verify table with
  `chunk_read_mbs`.

## Implementation steps

1. Read two published 20 TB-class enterprise drive datasheets for rpm,
   sustained rate, average seek and any random-IOPS-at-queue-depth
   figures; record which constants they settle.
2. Write `twinkit/hdd.py` with tests: `mean_seek_ms` equals the 8/15
   closed form within 0.5 %, queue-depth-1 IOPS within 2 % of
   `1000 / (mean_seek + T/2)`, IOPS monotone in queue depth, streaming
   mean is the harmonic mean of the zoned rate.
3. Write `twinkit/stripe.py` with tests: the two limits above; the
   2 MiB / 64 KiB / 16-reader point within 10 % of 236 MB/s; the
   crossover between 64 KiB and 1 MiB strips falls between 1 and 4
   readers; degraded reads with one failed drive are slower.
4. Fit and store the closed forms; test their error bound.
5. Wire into `PhysicsME5` (constants derived, golden unchanged) and
   DCI-277.
6. A short `twinkit/docs/hdd.md` with the derivations above.

## Acceptance criteria

- Mean seek, QD 1 IOPS and streaming mean match the closed forms.
- The chunk-read grid reproduces the table in this spec within 10 %
  (or the spec is updated with the reasons the implementation differs).
- Any datasheet figure read in step 1 is reproduced within 15 % or the
  constant it contradicts is changed and cited.
- `PhysicsME5`'s golden trace is unchanged; its derived constants carry
  their derivation as the source.

## Effort estimate with reasoning

XL, deep reasoning. The closed forms are short, but getting the coupled
seek and rotation order statistics right, building an event simulation
that does not cheat (the scratch version froze the platter while a drive
was idle), validating against real drive data without inventing it, and
fitting a closed form that is honest about its error all take long
verify-and-revise passes.

## Risks

- Drive makers publish few mechanical figures; several constants will
  stay estimates. The model shows sensitivity (via DCI-050's sweep) so
  a lesson that hinges on one is visible.
- Real drives add read-ahead, track skew and caching. Read-ahead helps
  sequential reads only, so the scattered-read results hold; it is
  noted.
- File-system allocation may place a backup's chunks closer together
  than uniform random; uniform is the pessimistic case and is labelled
  as such.

## Status history

- 2026-12-13: Proposed (12:00 ET slot). All numbers from a scratch
  Python implementation of the model above (outside the repo); ME5
  constants read on `5f368ec`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
