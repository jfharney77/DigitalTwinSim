# PhysicsME5 — PowerVault ME5 RAID physics simulator

Product #3 of `physics_specs/10-additional-products.md`: the Dell
PowerVault ME5, the suite's *first* storage sim on purpose. The ME5 is
Dell's entry SAN — dual controllers, classic RAID, no dedupe — and its
simplicity is the pedagogy: learn the ledger here, and the machinery the
bigger arrays add (PowerStore's dedupe, PowerMax's fabric) becomes
legible by contrast.

**The one idea: protection is paid for in writes, and failures turn time
into risk.** Every host write is multiplied by the RAID write penalty
before it touches a drive — ×2 mirrored, ×4 RAID 5 (read data + parity,
write both), ×6 RAID 6 — and every drive failure opens a rebuild window
(capacity ÷ an honest ~50 MB/s) during which one more failure may mean
loss. Two identities are asserted per tick in the tests, house style:

- **IOPS balance** — backend disk I/O = reads × read-cost + writes ×
  penalty, every tick of every scenario.
- **Capacity arithmetic** — raw = usable + protection overhead + spares,
  exactly (the build plan's raw→usable→effective identity).

## Run

```
./PhysicsME5/scripts/start_all.sh    # backend :8041 background, frontend :5214 foreground
./PhysicsME5/scripts/stop_all.sh
```

Backend tests: `cd PhysicsME5/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd PhysicsME5/frontend && npm run build`
Vite proxies `/api` → `http://localhost:8041`. `POST /api/simulate`
takes a Scenario (array config, workload dials, timed events; ticks are
sim-*minutes*, coarsenable to hours because rebuilds are days) and
returns Validation[] + SimState[] + LogEntry[] + Summary; GET runs the
default scenario.

## Guided scenarios

RAID write penalty (R10 vs R6, exactly 3× apart) · Rebuild a 20 TB drive
(days, and why RAID 6 displaced RAID 5) · Second failure mid-rebuild
(R6 shrugs, R5 dies) · Lose a controller (service survives; write cache
falls to write-through and write latency goes from 0.3 to 30.19 ms while read
latency goes from 29.69 to 30.19 ms) · Where all-flash hits the ceiling (the
bottleneck moves to the controllers) · A rebuild every drive works on
(ADAPT against a hot spare) · Read cache, then failover (the cache
empties and takes hours to refill).

## What we don't model

Write coalescing and destage order in the write cache (it is one dirty level,
see "Write cache" below), the ME5's auto-write-through triggers other than a
lost controller, per-volume write policy, the ME5's auto-tiering,
snapshots, thin provisioning,
stripe geometry, SAS topology, multipathing, expansion shelves, and
RAID 10's lucky second failures (the engine deliberately takes the
unlucky mirror and logs that it did). Drive IOPS, rebuild rates, and the
per-controller ceiling are estimates pending calibration against Dell's
ME5 documentation (checked 2026-09: the enclosure bay counts are the
spec sheet's; the 640K IOPS array ceiling is Dell's launch claim as
reported by TechTarget, and the spec sheet publishes throughput, not
IOPS) — every constant carries units and a `source` field in
`backend/app/constants.py`, and estimate-derived readouts are labeled in
the UI. The ME5084 (5U84) sibling is mentioned, not modeled.

## Write cache (TI-141)

Read and write latency are separate. `latencyMs` is their mix by read share.

- **Write-back** (two controllers alive): a write is acknowledged from
  mirrored cache in `cache_ack_ms` (0.3 ms) while the cache has room. The
  cache fills when host writes arrive faster than the drives can absorb them
  (`engine.write_cache_step`, `cacheDirtyPct`). Once it is full, writes pay
  the write-through time, and it drains when the load falls.
- **Write-through** (one controller, after a failure or by build): every
  write waits for the drives, two service times on RAID 5, 6 and ADAPT (read,
  then write) and one on a mirror, plus the usual overheads.
- The disk I/O ledger is unchanged: caching moves when the host is told, not
  what the drives do. Served IOPS are unchanged too, so the cache never makes
  a saturated array serve more, and no coalescing is claimed.
- On a failover the survivor's pending writes are treated as flushed at once.

Dell's pages, read on 2026-12-12: the Administrator's Guide says "When the
ME5 system fails over to a single controller, the system switches to
write-through caching mode"
([Data protection during failover to a single controller](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/data-protection-during-failover-to-a-single-controller?guid=guid-ce6513c1-b648-44d7-9f72-272e2106615f&lang=en-us));
its caching page says write-back is on with both controllers running and
write-through is the default in a single-controller system or after a
controller failure
([Using write-back or write-through caching](https://www.dell.com/support/manuals/en-us/powervault-me5012/me5_series_ag/using-write-back-or-write-through-caching?guid=guid-7a103043-f6b7-4cd0-967a-95ca47d2a2b8&lang=en-us));
the CLI guide says the policy returns to each volume's setting when a trigger
condition is fixed
([controller-cache-parameters](https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_cli/controller-cache-parameters?guid=guid-7bad15f0-935c-4592-a5eb-4b12904a5348&lang=en-us)).
Estimates, none from Dell: the 0.3 ms acknowledgement, the 8 GB of room for
unwritten data (`write_cache_gb`) and the rounds per write-through write.

## Graded labs

The latency lines of `pay-the-write-tax` and `size-for-the-worst-day` grade
peak **read** latency, which is the figure they measured before writes were
timed separately, so their thresholds and scores are unchanged.

Four labs (`#labs`, `#lab=<id>`) follow `docs/LAB_PATTERN.md`: a goal, the
ordinary controls, and a pure grader (`backend/app/labs.py`, served by
`GET /api/labs` and `POST /api/labs/{id}/grade`). On the static site the same
module grades in the browser. Scores and the work measures (served kIOPS and
served write kIOPS, averaged over every tick) are illustrative.

| Lab | Difficulty | The lesson |
|---|---|---|
| `pay-the-write-tax` | 1 | RAID 6's ×6 saturates the spindles, RAID 10's ×2 passes on half the capacity, and RAID 5's ×4 fits just under the latency knee with nearly all of it. |
| `close-the-window` | 2 | The rebuild window follows the size of one drive and the host load, not the RAID level; parity only changes what the window costs. |
| `smallest-read-cache` | 2 | At a typical skew, about 2.5 TB of SSD read cache keeps every read under 2 ms; the hit ratio grows slowly with size, so the last few points of hit ratio cost the most SSD. |
| `size-for-the-worst-day` | 3 | Only RAID 6 survives two overlapping failures, and the load that fits the healthy array saturates the degraded one: reads cost 2, the rebuild reserves 20%. |

Reference solutions and the gaming attempts that must fail stay server-side
and are pinned in `backend/tests/test_labs.py`.

## What a rebuild reads (DCI-046)

While a rebuild runs, the enclosure draws one line from every drive it reads
to the drive it writes, a dashed red tie from the slot the lost member sat
in, and a caption with the arithmetic. RAID 5 and 6 read every surviving
member. RAID 1 and 10 read the one mirror partner. The trace carries the
membership (`rebuildTarget`, `rebuildReplaces`, `rebuildReads`), so the
drawing guesses nothing. Mirror pairs follow slot order, which is a
modelling convention and not Dell's published layout. ADAPT reads every
survivor and has no target drive (below).
The guided scenario `mirror-rebuild` shows the one-line case; switch it to
RAID 6 to see the fan.

The engine now tracks which missing member each rebuild fills. A fresh drive
put into a failed slot that no member is waiting for (the spare already
covers it, or its rebuild already finished) stands by as a hot spare. Before
this, that drive queued a second rebuild for one failure and the trace ended
with `drivesFailed` at -1. A queued rebuild also now starts when the running
rebuild's target fails.

## ADAPT distributed RAID (DCI-089)

`raidLevel: "adapt"` with `adaptWidth` 8 or 16 builds Dell's distributed
RAID: stripes of k + 2 chunks scattered over the whole group, no hot spare,
and two drives' worth of spare space on every drive (Dell's default, "the sum
of the largest two disks"). Usable capacity is (n·C − 2C) × k ÷ (k + 2):
35.2 TB at 8+2 and 39.1 TB at 16+2 on 24 × 2 TB, against 42 TB for RAID 6
with one spare.

The rebuild constant is read as what one drive gives a rebuild. A
traditional rebuild is bound by the one spare taking every write, so it runs
at that constant, as before. ADAPT rebuilds each lost chunk with k reads and
one write, spread over every survivor, so the group runs at
(n − 1) × b ÷ (k + 1). On 24 × 2 TB, unloaded: 11.1 h for RAID 6 onto a spare,
4.35 h at 8+2, 8.2 h at 16+2. The per-drive rate is an estimate; the ratio
(n − 1) ÷ ((k + 1) × u) is the robust part, and the UI leads with it. The
host-load derate multiplies the ADAPT rate exactly as it does the old one,
and the rebuild reserve stays a share of every surviving drive's budget.

`allocatedPct` (default 100) is quick rebuild: only stripes holding user data
are rebuilt first, so the window scales with the allocated share. Dell's
guide says quick rebuild applies to every RAID level of a virtual disk group,
so the twin applies it to all of them, not only ADAPT as the spec proposed.
The labs count a pool at the capacity it stores, so leaving it empty does not
close a rebuild window for free.

A failed ADAPT drive stays failed in the drawing: its data moves into spare
space, `rebuildTarget` is null, `rebuildDistributed` is true, every survivor
reads, and `spareSpaceDrives` counts the spare space left. A third failure
before a replacement finds no space and waits (Dell's REFT rebalancing is not
modelled). A fresh drive in a failed slot joins the group and adds a drive of
spare space. Degraded reads cost what RAID 6's do, the conservative side: in
reality only the stripes that touched the lost drive are degraded.

Rules, in Dell's words: ADAPT "Requires minimum of 12 disks"; "ADAPT disk
groups do not use global spares or dynamic spares"; and "16+2 can only be
selected with a minimum of 20 drives", which is quoted from Dell's H19551
best-practices paper by the spec. That PDF answered HTTP 403 when this was
built, so the rule was not re-read; the arithmetic (an 18-chunk stripe plus
two drives of spare space) agrees with it. Pages read on 2026-12-10:
[RAID levels](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/raid-levels?guid=guid-9b165030-450e-494c-ab4e-42639880d166&lang=en-us),
[ADAPT](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/adapt?guid=guid-8e800f7c-0e67-41fa-aaec-cd2cc976b983&lang=en-us),
[Spares](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/spares?guid=guid-e84c3178-af97-46c7-9623-877735b0b24d&lang=en-us),
[Quick rebuild](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/quick-rebuild?guid=guid-44252900-74a2-456c-8517-e1a8d07b4a51&lang=en-us),
[ADAPT reconstruction](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/adapt-reconstruction?guid=guid-a1a419e5-4e5b-4a2e-886a-3bc80e496227&lang=en-us)
and the [pool selection guidance](https://www.dell.com/support/kbdoc/en-us/000426601/powervault-me5-me52-pool-and-disk-group-selection-guidance)
(last modified 10 September 2026, which recommends ADAPT for "fastest
rebuild times" and gives no widths or figures). Guided scenario:
`distributed-rebuild`; explain entry: `adapt-rebuild`. `MODEL.md` has the
durability coupling.

## SSD read cache (DCI-094)

`readCacheTb` (0 is none), `readCacheSsds` (1 or 2), `readSkewAlpha` and
`hotVolumeTb` add a read-cache disk group. The hot volume's 4 MiB pages are
read with Zipf popularity, and Che's approximation for an LRU cache gives the
hit ratio (`app/readcache.py`, checked against a seeded LRU simulation to two
points). Hits are answered at SSD latency and never reach a drive, so the
IOPS ledger reads backend = (reads − cache reads) × read cost + writes ×
penalty, and read latency is overhead + h × SSD + (1 − h) × the drives'
queued service time. On 20 TB at α = 1.0, a 1.6 TB cache hits 78%.

Dell's rules, as read: one or two SSDs (NRAID or RAID 0), at most 4 TB, one
read-cache group per pool, not beside a flash tier, no added capacity, and
contents cleared on a controller restart or failover. The twin empties the
cache on `fail-controller` and `restore-controller`; it refills only by
promotion, so the hit ratio after a flush follows the best case
h(min(C, B·t ÷ s)): 1.6 TB needs at least 2.2 hours.

Sourced: the 4 MiB virtual page (Dell KB 000202221), the 4 TB cap, the rules
above. Illustrative: that the cache works in whole pages, that it behaves
like LRU, and the 200 MB/s promotion budget. Dell publishes no promotion
rule. The spec's tables were computed with another script and sit 0.3 to 1.5
points below this module's hit ratios; a rank-by-rank sum agrees with the
module, so `tests/test_readcache.py` pins the module's values. Not modelled:
scans that pollute the cache (the "broad" α = 0.8 stands in), the SSDs' own
IOPS ceiling, and steady-state promotion traffic once the cache is full.
Guided scenario: `cache-failover`; explain entry: `read-cache`; lab:
`smallest-read-cache`.

## Durability: time to data loss (DCI-008)

The Instruments panel shows, beside the unitless exposure index, what a
Markov model says about the build: mean time to data loss, the chance of
loss in one and five years, the most likely loss path, and the same drives
at each RAID level. Every figure is a range rounded to one significant
figure, and every one is the model's illustration, not a Dell figure.
[`MODEL.md`](MODEL.md) has the chain, the derivation, the sources read, the
five ways it was verified and what it leaves out. Code:
`twinkit/durability.py` (pure, shared with DellPowerScale's protection
explorer since 2026-12-10; the served numbers did not move),
`engine.durability_of`, and `Summary.durability` in the simulate response.

The model's main critique, read while building it: Greenan, Plank and Wylie,
"Mean time to meaningless: MTTDL, Markov models, and storage system
reliability", HotStorage '10,
https://www.usenix.org/legacy/event/hotstorage10/tech/full_papers/Greenan.pdf

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.

## Scattered reads: the drive model (DCI-278)

**Drive model** in the header (`#drive-model`, `GET /api/drive-model`) shows what a
7,200 rpm drive's mechanics say about reads that are scattered, as a restore or a
verify of a deduplicating backup store is. A square-root seek curve, a platter that
turns with the clock, bytes laid out by area and shortest-positioning-time-first
queueing give 78 IOPS at queue depth 1 (the twin's constant is 80) and 163 at depth
16 (Seagate's Exos X20 datasheet says 168). Twelve 20 TB drives in RAID 6 stream
2.07 GB/s; reading 2 MiB chunks with 16 readers they manage 236 MB/s on 64 KiB
strips, because every chunk lands on all twelve drives, and 542 MB/s on 1 MiB strips.

Unset, the engine does not use the model: its constants and every trace are unchanged.
**Queue depth** (2026-12-26): `ArrayConfig.queue_depth` (1 to 32, the build panel's
"Drive queue depth") switches a 7.2k array to figures derived from the model
(`app/queuedepth.py`, `GET /api/queue-depth`): the drive's ceiling is the simulated
4 KiB rate at that depth (78.1 to 198.5 IOPS) and its time at the drive comes from a
birth-death chain whose service rate rises with the commands waiting, by Little's law.
At depth 1 that chain is the engine's own `base / (1 - u)`, with 12.80 ms in place of
the pinned 10. Left unset (the default, and left off the wire) every trace, lab and
golden is byte-identical; on the 10k drive and SSDs a depth is ignored with a warning.
Every lab accepts it, and `tests/test_queue_depth.py` checks no depth lets a lab's start
or a 7.2k gaming attempt pass. It does open a second way through the rebuild-window
lab: 12 TB drives at the start's own load pass from depth 4 (94.7 h), an estimate.
Sourced: 7,200 rpm, the 285 MB/s outer rate and the two datasheet IOPS figures the
model is checked against. Estimates: both seek times, the inner/outer radius ratio,
the seek curve, uniform chunk placement and the strip sizes (not read from Dell).
[`spec_hdd_positioning.md`](spec_hdd_positioning.md) has the derivations, the
tables, the closed form's error (up to 54% high beyond one reader, so the page draws
the simulation) and the deviations from the catalog spec. `twinkit/hdd.py` is the
model; `tools/hdd_stripe_tables.py` is an independent second implementation that
agrees within 0.6%.
