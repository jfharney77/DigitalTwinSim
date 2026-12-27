# DCI-294 PhysicsDataDomain's cleaner on Dell's weekly schedule, with Retention Lock: expired backups wait up to a week for the clean (about 5 % more disk on the branch preset), and a lock longer than retention keeps every "expired" backup forever unless the backup app deletes it again, so the branch DD3410 fills to its 90 % alert in about 1.7 years of backups the catalog says are gone

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

PhysicsDataDomain reclaims space the day a backup generation leaves the
retention window: its engine pops expired generations from `history` and
adds their bytes to `gc_reclaimed` every simulated day. The real appliance
does neither of those things on its own. DellPowerProtect's cleaning trace
already says, with Dell KB sources, that only a scheduled clean reclaims
space (default weekly, Tuesday 06:00, at a 50 % throttle), that Dell
advises against cleaning daily, and that Retention Lock refuses the backup
application's delete outright, so a locked file never even enters the
cleanable estimate, and "when the lock ends the appliance still does not
delete the file by itself".

This item gives PhysicsDataDomain those two rules as model parameters and
turns them into a capacity lesson the scripted DellPowerProtect trace
cannot teach, because it is ten hand-set steps rather than a schedule run
for a year:

1. **The weekly sawtooth.** Expired generations accumulate until the clean
   day, so the store peaks just before each clean. On the BRANCH preset
   (DD3410, 8 TB fulls, 30-day retention) that is up to about 0.29 to
   0.33 TB, about 5 % above the daily-clean steady state of 6.13 TB.
2. **The lock overhang.** With a 45-day lock on 30-day retention, the
   backup app's delete is refused on day 30 and, unless the app or an
   operator deletes again after day 45, never happens. Every day then adds
   about 0.048 TB that nothing will reclaim; the 40 TB DD3410 crosses its
   90 % alert after about 630 days. If the app retries its deletes, the
   store settles instead at about 0.71 TB above today's steady state.

## Motivation

- Capacity planning for backup appliances is mostly about *when* space
  comes back, not how much data there is. The twin's daily, instant GC
  hides both of the effects that surprise operators.
- The two Dell twins disagree today: DellPowerProtect narrates the weekly
  clean and the lock, PhysicsDataDomain models neither. DCI-015's fact check
  compares numbers, not mechanisms, so it cannot see this.
- The lock overhang is a real operating hazard with a quiet failure: the
  backup catalog says the copies are expired, the appliance holds them, and
  nothing alarms until the space alert.
- No catalog item covers it. DCI-052 (DD6410, licence fills first) and
  DCI-053 (fingerprint index) model ingest and capacity ceilings; DCI-056
  draws PhysicsResilience's vault copies; none models the cleaner's
  schedule or Retention Lock. `PhysicsDataDomain/MODEL.md` lists "No
  cleaning defragmentation" as a limit but not the schedule.

## Current state (add-ai-factory-twins, head `5f368ec`)

- `PhysicsDataDomain/backend/app/engine.py` around line 413: from day 2,
  `while len(history) > retention - 1: gc_reclaimed += history.pop(0)`,
  every day; `physical = physical_data × (1 + ovh)` with
  `metadata_overhead_fraction = 0.04` (estimate).
- `PhysicsDataDomain/backend/app/models.py`: `Schedule` has only
  `retention_days` (default 30). No clean interval, no lock.
- Running the unchanged engine:

| Preset | Appliance | Usable | Steady physical | Expired per day (`todays_stranded_tb`) |
|---|---|---|---|---|
| BRANCH (8 TB fulls, 1 %/day, 30 days) | DD3410 | 40.0 TB | 6.133 TB (15.3 %) | 0.0457 TB, 0.0475 TB with overhead |
| default (50 TB, 2 %/day, 30 days) | DD9910 | 2,100 TB | 48.33 TB (2.3 %) | 0.588 TB |
| DATACENTER (200 TB, 2 %/day, 60 days) | DD9910 | 2,100 TB | 266.7 TB (12.7 %) | 2.353 TB |

- `DellPowerProtect/backend/app/cleaning.py` carries the sources: Dell KB
  000012089 (only a filesys clean reclaims; default weekly Tuesday 06:00 at
  50 % throttle; daily cleaning fragments), 000054303 (cleanable estimate,
  repeated cleans, behaviour at 100 %), 000015007 (replication and snapshot
  holds), 000079803 (Retention Lock refuses the delete). Its ledger
  identity `stored = live + reclaimable + held(replication) +
  held(snapshot) + held(lock)` is the one to reuse.

## Proposed design

### Parameters (defaults reproduce today's traces exactly)

`Schedule` gains:

```python
clean_every_days: int = Field(1, ge=1, le=28)       # 1 = today's daily GC
clean_weekday: int = Field(0, ge=0, le=6)            # day-of-cycle the clean runs
lock_days: int = Field(0, ge=0, le=3650)             # Retention Lock; 0 = none
delete_retry: Literal["never", "daily"] = "never"    # app re-sends refused deletes
```

### Ledger

Each generation carries an age. On each day:

1. A generation older than `retention_days` is **expired by the app**.
   If its age is below `lock_days`, the delete is refused: it moves to
   `held_by_lock`. Otherwise it moves to `reclaimable`.
2. A `held_by_lock` generation whose age has passed `lock_days` moves to
   `reclaimable` only if `delete_retry == "daily"`; otherwise it stays in a
   new bucket, `orphaned_by_lock` (the catalog has forgotten it, the
   appliance has not).
3. On a clean day, `reclaimable` is reclaimed (whole, as today; DCI-053's
   fragmentation and the 50 % throttle's duration stay out of scope).

Identity, every day: `physical_data = live + reclaimable + held_by_lock +
orphaned_by_lock` (overhead applied as today). With `clean_every_days = 1`
and `lock_days = 0`, `reclaimable` is always emptied the day it fills and the
trace is byte-identical.

### Closed forms (the tests pin them)

Let d be the expired bytes per day with overhead (0.0475 TB on BRANCH),
S the daily-clean steady state, c the clean interval, L the lock, R the
retention:

- **Sawtooth peak** (L ≤ R): `S + d·(c − 1)` on the morning of a clean
  day, `S` just after it. Weekly on BRANCH: 6.13 + 0.29 = 6.42 TB (+4.7 %).
  If the clean runs before the day's expiry, `S + d·c` = 6.47 TB; the
  engine's day ordering decides which, and the test pins the engine's.
- **Lock with retry** (L > R, `daily`): steady `S + d·(L − R)`; 45/30 on
  BRANCH: 6.13 + 0.71 = 6.84 TB, plus the sawtooth on top.
- **Lock without retry** (L > R, `never`): no steady state. Physical grows
  by d a day from day L on; days from S to a fraction f of usable U:
  `(f·U − S) / d`. BRANCH at the 90 % alert: (36.0 − 6.13) / 0.0475 ≈ 629
  days, about 1.7 years. On the default DD9910 preset, (1,890 − 48.3) /
  0.588 / 1.04 ≈ 3,000 days: the large box hides the same leak for about
  eight years, which is its own lesson.

### Scenarios and readouts

- Guided scenario **"Tuesday's clean"** (BRANCH, weekly, 60 days): the
  sawtooth on the capacity chart, with the question "Why is the disk fuller
  on Monday than on Wednesday?".
- Guided scenario **"The lock outlived the catalog"** (BRANCH, 30-day
  retention, 45-day lock, `never`, 730 days): the overhang growing, the
  90 % alert near day 630, then an event `retry-deletes` at that day that
  makes the next clean reclaim it. Question: "The catalog says 30 backups.
  How many does the appliance hold?"
- `SimState` gains `reclaimable_tb`, `held_by_lock_tb`,
  `orphaned_by_lock_tb`, `next_clean_in_days`, and the capacity chart draws
  the buckets stacked in DellPowerProtect's colours.

## Implementation steps

1. Re-read Dell KB 000012089, 000054303 and 000079803 (the repo's citations)
   and the Data Domain Retention Lock section of the DDOS administration
   guide: confirm the default schedule, what governance and compliance mode
   do to the delete, and whether any backup application retries refused
   deletes by default (PowerProtect Data Manager first). Record each in
   `PhysicsDataDomain/sources.json`.
2. Add the four `Schedule` fields with a property test: defaults give the
   golden traces byte for byte.
3. Rewrite the GC block as the ledger above, with a per-day identity test
   and the three closed forms pinned on BRANCH (6.42 or 6.47 TB peak,
   6.84 TB with retry, 629 ± 5 days to 90 % without).
4. Add the event `retry-deletes`, the two guided scenarios, the stacked
   capacity chart and the new readouts.
5. Note in `MODEL.md` that the 50 % throttle (clean duration) and cleaning
   defragmentation are still not modelled.

## Acceptance criteria

- With default parameters every PhysicsDataDomain golden trace is
  unchanged.
- On "Tuesday's clean" the physical TB has a 7-day period after day 31,
  with peak minus trough equal to d·(c − 1) or d·c within 1 %.
- On "The lock outlived the catalog", `orphaned_by_lock_tb` grows by d a
  day from day 45, the 90 % space alert fires on day 629 ± 5, and after
  `retry-deletes` the next clean day returns physical to within 1 % of the
  sawtooth trough.
- The ledger identity holds on every day of every preset.

## Effort estimate

**M, about 5 to 6 hours.** One model block rewritten as a small ledger,
four parameters, three closed forms to pin, two guided scenarios and a
stacked chart that reuses the existing capacity chart. The KB re-reads are
short because the citations already exist in DellPowerProtect.

## Risks

- **Backup-application behaviour varies.** Whether the app re-sends a
  refused delete is product- and policy-specific; the parameter makes that
  explicit and the default (`never`) matches the KB's wording, but the
  scenario text must not claim it for every product.
- **Clean duration ignored.** A real clean takes hours at a 50 % throttle
  and may need repeating; reclaiming whole on the clean day understates
  the peak slightly.
- **Lock modes.** Governance mode allows an administrator to shorten or
  remove a lock and compliance mode does not; the scenario should say the
  overhang is fixable only by deletes after the lock ends.

## Status history

- 2026-12-14: Proposed (00:00 ET slot). Steady states and daily expiry
  from running PhysicsDataDomain's unchanged engine on
  `add-ai-factory-twins` at `5f368ec`; behaviours from the Dell KB
  citations in `DellPowerProtect/backend/app/cleaning.py` (to re-read).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
