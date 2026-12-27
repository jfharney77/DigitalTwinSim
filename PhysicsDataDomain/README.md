# PhysicsDataDomain — the dedupe deep dive

A physics-grade simulator of **Dell PowerProtect Data Domain**'s soul:
variable-length deduplication. Product #4 of the expansion roster
(`physics_specs/10-additional-products.md`), built on the suite's shared
architecture (`physics_specs/BUILD_PLAN.md`, template
`DellPowerEdgeR760Thermal/`).

**The one idea: the dedupe ratio is emergent, not configured.** Nothing in
the scenario sets a ratio. Backup streams are chunked, fingerprinted, and
only novel chunks are stored; the ratio is the quotient of a capacity
ledger that balances to the terabyte every simulated day
(`physical(t) = physical(t−1) + novel − reclaimed`, asserted in the
tests). It rises with retention, falls with churn, and collapses to ~1:1
the day a source starts encrypting before backup — because session-keyed
ciphertext never matches anything, including itself.

The entropy instrument is the app's bridge to the security twins: the
same randomness that ruins the ratio is the earliest honest signal of
ransomware. In the smoke-alarm scenario the entropy of *today's changed
data* trips within a day or two of the attack, weeks before any capacity
curve bends — the physics Dell Cyber Detect reads from the snapshot side
(`DellCyberDetect/`), seen here from the ingest side. The narrative vault
twin (`DellPowerProtect/`) is the other companion: it shows where the
surviving copy lives; this app shows why thirty copies fit on one shelf.

## Run

```
./PhysicsDataDomain/scripts/start_all.sh   # backend :8042, frontend :5215
./PhysicsDataDomain/scripts/stop_all.sh
```

Backend tests: `cd PhysicsDataDomain/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd PhysicsDataDomain/frontend && npm run build`

`POST /api/simulate` takes a Scenario (appliance, dataset properties,
retention, timed events — encrypt-the-source, ransomware) and returns
Validation[] + a day-by-day SimState[] trace + LogEntry[] + Summary; GET
runs the default (the "thirty fulls" founding demo). The engine
(`backend/app/engine.py`) is pure — AST-checked, no fastapi/time/random —
and the playback clock lives in the frontend.

## Guided scenarios

1. **Why 30 backups fit in 2×** — generational dedupe emerges live.
2. **The encrypted-source mistake** — day 30: novelty → 100%, the
   capacity curve breaks, the store fills mid-run, the backup window
   explodes.
3. **Entropy as a smoke alarm** — ransomware at day 40; the alarm beats
   the capacity trend-break by weeks (asserted in
   `test_acceptance_entropy_alarm_fires_before_capacity_notices`).
4. **The index is on disk, and the disk gets slower** (id `index-knee`,
   kept for deep links): on the DD3410 the nightly ingest time grows about
   3.5 times between day 2 and day 60 with no change in RAM, because the
   image fragments across more days of log and the Summary Vector thins.
5. **Retention is the ratio's engine** — the ratio climbs for exactly as
   many days as you keep generations, then GC starts and it plateaus.
6. **The licence fills before the disks do** (`licence-bump`): a DD6410
   licensed at 24 TBu on its 40 TBu hardware warns on day 24; a key on day
   26 raises the licence to 40 TBu with nothing installed.
7. **Past the licence, a shelf has to arrive** (`installed-ceiling`): the
   80 TBu tier fully licensed reaches its disks on day 70; a shelf ordered on
   day 60 with a 21-day lead arrives on day 81, so the store is full from day
   70 to day 81. Ordered on day 49 it would have arrived in time.

## The model (DCI-051, DCI-052, DCI-053)

The derivations are in [`MODEL.md`](MODEL.md). In short:

- **Ingest** is the lowest of three ceilings: the drives' random reads over
  the reads each chunk costs, the sequential write rate over what is novel,
  and Dell's published maximum with DD Boost. Reads per chunk follow the
  published Data Domain design (Zhu, Li and Patterson, FAST 2008): a Bloom
  filter (the Summary Vector) clears most novel chunks, a cache of container
  metadata catches most duplicates, and the full index is on disk. The
  cache misses more as today's unchanged data spreads over containers
  written on many different days, and the filter's false positives rise as
  unique chunks accumulate. The cache miss formula is checked against a
  seeded simulation (within 5 %).
- **Today's bytes** are drawn on the pipeline map as one band that narrows
  at DD Boost (dedupe) and again at the chunker (compression), with the
  factors written underneath; old versions peel off inside the store and
  cleaning's reclaimed bytes leave it.
- **Restore** (TI-091, modelled): tonight's backup is read back one
  container at a time, a seek plus a 4 MiB transfer on every data drive,
  and capped at the DD Boost maximum. The logical data one load returns is
  the chunk size over containers per chunk, taken over the whole image, so
  restores slow as the chain ages: a DD3410 with a 20 TB full at 3 % change
  goes from about 2.8 GB/s (2.0 h) to about 1.1 GB/s (5.0 h) by day 90.
- **Licensed capacity** (DD6410 only): the store is full at the licence,
  the installed disks set how far a key can raise it, and a shelf raises
  that ceiling when it arrives.

### Invariants (tests)

- Capacity conservation every day; the ratio is the ledger's quotient.
- The capacity, entropy and alarm numbers of every earlier scenario are
  pinned by digest (`test_capacity_ledger_is_byte_identical_to_before`):
  DCI-051/052/053 moved no alarm day, capacity notice day or store-full day.
- `novel ≤ unique ≤ logical` every day; all three equal under host
  encryption; unique equals novel at entropy 100 with no encryption.
- Ingest is the lowest ceiling that exists that day, and the trace names it.
- The engine's miss rate is the closed form `m_∞` on a constant-rate run.
- At a constant change rate the restore hours never fall from day 2 on; a
  re-baseline returns the restore speed to the first full's.
- On the DD9910F every shipped scenario and preset restores at the appliance
  ceiling. That is not true of every input: incompressible data (entropy
  100) changing 1 to 3 % a day falls under 1 % short of it after 119 to 268
  days.
- At 3 %/day and 90-day retention the disk ceiling falls by at least 1.5 ×
  from day 2 to day 91 on every hard-drive appliance, and so does the
  backup window wherever the disks bind on both days.
- The licence is a whole number of 4 TBu steps, at least 12 TBu, never above
  the installed ceiling; a key past it is refused and logged.

### Sourced, estimated, unpublished

- **Sourced**: chunk size, container size, descriptor size, the Summary
  Vector's hash count and the order of checks (FAST 2008); every appliance's
  usable capacity and DD Boost maximum (Dell family spec sheet); the
  DD6410's licence step, minimum, six hardware tiers, drive counts and
  256 GB memory (Dell product page and the InfoHub article carrying white
  paper H04492.1, read 2026-12-05).
- **Estimated** (flagged in the constants table and badged "est." in the
  UI): drive counts for the DD3410, DD9910 and DD9910F, random reads per
  drive, sequential write rates, index RAM and its even split between filter
  and cache, the 1 MiB change region, the 21-day shelf lead time, and the
  DD6410's DD Boost maximum (no throughput is printed on the pages read).
- **Where Dell's sources disagree** on the DD6410 the app picks no side:
  logical capacity 19.2 PB (product page) against 16.6 PB (datasheet);
  Cloud Tier 768 TB (page, datasheet) against 512 TBu (white paper);
  reduction 75:1 (white paper) against 65x (datasheet). 19.2 PB ÷ 256 TB =
  75 and 16.6 PB ÷ 256 TB ≈ 65: one capacity at two reduction claims.
- **Unpublished**: Data Domain's current cache and prefetch policies; the
  model is SISL as published in 2008, with no cleaning defragmentation, so
  its fragmentation is an upper bound.

## What we don't model

No real hashing, chunk boundaries, or container layout — chunk novelty is
computed **analytically** from change rate, entropy, and encryption state
(an approximation of chunk liveness, not a hash-level simulation). No
replication, Cloud Tier, MTrees, or Retention Lock.

**Restore figures are modelled, not Dell's.** The model loads each container
once, keeps every data drive busy, and caps the result at the DD Boost
ingest maximum. It leaves out read-ahead, restore caches and cleaning's
copy-forward, which would make a real restore faster, and stream count,
network, client and RAID overhead, which would make it slower, so it is not
a bound in either direction. It differs widely from published figures: a
Dell and Commvault test of the DD9910F reports restores of up to 51 TB/hr
under ideal conditions
(<https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-appliance-with-commvault>,
read 2026-12-12), against the model's 130 TB/hr. FAST 2008 measured read
throughput on a 15-drive system of its day: over 100 MB/s for one stream,
and for four streams 211 MB/s on the first generation falling to about
140 MB/s on later ones. That supports the direction, a restore that slows as
generations accumulate, and none of the magnitudes here. The read rates and
the seek time are estimates. The

"appliance ingest time" instrument is novel-data arithmetic on the appliance
side only: the clients' read-and-fingerprint time over every logical byte
(DD Boost moves that cost, it does not delete it) is not modelled, so it is
a lower bound on a real backup window. Files ransomware has encrypted stop
churning (nobody can edit them), which is why daily novel data falls after
an attack halts. The capacity notice (`Summary.capacityNoticeDay`, a log
line, and the trend strip under the capacity chart) is this simulator's own
rule: physical more than 20% above a straight line fitted to the 10 days
before the first disturbance; both numbers are labeled estimates. On the default path GC is
instantaneous at generation expiry; the cleaning schedule below is the
opt-in alternative (real cleaning is scheduled and throttled). The distinction the model does keep honest: *static*
high-entropy data still dedupes across generations (it just won't
compress); only session-keyed encryption defeats deduplication itself.

Appliance usable capacities are the maxima in Dell's PowerProtect Data
Domain family spec sheet (DD3410 40 TB, DD9910 2.1 PB, all-flash DD9910F
1.1 PB; checked September 2026); the DD6410 is sourced as listed above.
Drive counts, index RAM, the compression curve and the disk rates are
estimates. Every constant in
`backend/app/constants.py` carries units and a `source` field, and
estimates say so.

## Graded labs

Three labs follow `docs/LAB_PATTERN.md` (`backend/app/labs.py`, `#labs` /
`#lab=<id>` in the UI; `GET /api/labs`, `POST /api/labs/{id}/grade`). Delivered
work is `protectedTbMean`: logical TB under protection averaged over every day
of the run, store-full days counting zero. It is an illustrative proxy. Every
constraint is a criterion measured from the trace, and grading also runs
in the browser on the static build.

| Lab | Difficulty | Lesson |
|---|---|---|
| `branch-box-memory` | 1 | On the DD3410 the nightly ingest time passes 4 hours long before the disks reach 85%: more retention leaves more unique chunks behind the same Summary Vector, so its false positives set the longest retention. |
| `encrypted-tenant` | 2 | Under host-side encryption every chunk is novel and only the Summary Vector's false positives reach disk. On hard drives they set the window; on the all-flash box they do not, and capacity is the limit left. |
| `late-alarm` | 3 | Heavy honest churn dilutes slow ransomware, the entropy alarm fires about 52 days late, and retention has to outlast that dwell time. |

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.

## The cleaner's schedule and Retention Lock (DCI-294)

`POST /api/simulate` reclaims an expired backup's space the day it leaves
retention. `POST /api/cleaning/simulate` runs the same engine with a
`cleaning` policy beside the scenario: space comes back only on a clean day
(`cleanEveryDays`, `cleanWeekday`), a Retention Lock (`lockDays`) refuses a
delete that arrives while it stands, and a refused delete is sent again only
if `deleteRetry` is `daily` or from `retryFromDay` on. `GET /api/cleaning`
serves two guided scenarios (`#cleaning=tuesdays-clean`,
`#cleaning=lock-outlived-catalog`), the sources and the assumptions. The
answer is `/api/simulate`'s shape plus a per-day `ledger` and a `cleaning`
summary. `/api/simulate`, its trace and every existing preset are unchanged,
and a default policy reproduces them exactly.

Invariants (`backend/tests/test_cleaning.py`):

- `physical = live + reclaimable + held_by_lock + orphaned_by_lock`, every
  day of every shipped scenario under five policies.
- A default policy gives `simulate`'s trace and summary byte for byte.
- Weekly clean on the branch preset: a 7-day sawtooth from 6.133 TB on the
  clean day to 6.418 TB the day before the next, `S + d(c - 1)`.
- 45-day lock on 30-day retention with deletes re-sent: floor
  `S + d(L - R)` = 6.846 TB.
- The same lock with no re-send: the store grows `d` = 0.0475 TB a day from
  day 31 and reaches the 90% alert on the 40 TB DD3410 on day 659.

Sourced (search summaries of Dell KB pages read 2026-12-19; the pages
themselves returned 403): the weekly default schedule, the 50% default
throttle, locked files read-only until the lock ends, the 90% warning
threshold. Assumed and labelled in the UI: a clean frees everything on the
day it runs, the day ordering (expiry before the clean), whether an
application re-sends a refused delete, that a lock ending deletes nothing,
and no fragmentation cost for a daily clean. Not modelled: the clean's
duration at the throttle, repeat cleans, replication and snapshot holds,
governance-mode lock reverts.

Reusable pure arithmetic, in `backend/app/cleaning.py`:
`expired_per_day_tb`, `sawtooth_peak_tb`, `lock_overhang_tb`,
`days_to_fill`, `leak_alert_day`, `is_clean_day`, `next_clean_in_days`.
