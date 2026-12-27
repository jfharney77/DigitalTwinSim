# TI-084 DellCyberDetect: retention counted in copies can be spent by the attacker, who only has to take seven more snapshots
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin's array keeps a fixed seven snapshots. Someone holding rights to create
snapshots or shorten the schedule need not delete anything: each new copy of already
corrupted data pushes a clean one out. The scenario ends with seven snapshots, all
dirty, and a correct verdict of none clean, reached in minutes instead of the week the
dwell-time scenario needs. A time-based lock on the clean copies prevents it.

## Current state
`DellCyberDetect/backend/app/models.py` (around line 196) says the array keeps a fixed
number of snapshots and counts `snapshots_expired`. `scenarios.py` has
`dwell-exceeds-retention` (retention 7 x 24 h) and `scenario_intermittent.py` covers
partial encryption. A grep for "flood" or manual snapshots finds nothing. The catalog's
immutability category mentions a retention lock but no trace exercises one against
eviction.

## Proposed design
Add `snapshot-flood` beside the existing scenarios, same `DetectState`: seven
clean-then-dirty slots, then an `adminuse` step (a stolen storage credential), `flood`
(on-demand snapshots, `snapshotsExpired` climbing one per copy), `inspect`, `verdict`
(`lastCleanSnapshot` -1), `recover` from the vault. A second branch parameter
`locked=true`: copies are held until an expiry time, the eviction is refused, and the
verdict still names a clean copy. `metadataAlerts` stays 0 in the unflagged branch; note
that a burst of snapshot requests is itself something an audit log could show, and that
the twin does not claim Cyber Detect watches it. The timeline draws evicted slots
leaving at the left.

## Implementation steps
1. Read the PowerStore and PowerMax snapshot documentation for how count and expiry
   interact, and for secure or locked snapshots; record it in the README.
2. If arrays expire by time only, restate the mechanism as shortening the retention
   period and keep the lesson.
3. Add the scenario, leveled copy, tests, `#scenario=snapshot-flood`.

## Acceptance criteria
- After the flood, all seven retained copies are corrupt and `snapshots_taken -
  snapshots_expired == 7`.
- The verdict reports no clean copy and never names a corrupt one.
- With the lock, the last clean copy is still present and named.
- Elapsed time from first extra snapshot to total loss is under one schedule interval.
- Baseline and dwell traces are byte-identical.

## Sources to confirm
To confirm: real eviction rules and permissions on each array, and the lock feature's
name and limits. Seven slots, intervals and timings are illustrative.

## Risks
Real arrays may not evict by count at all. Step 1 gates the wording; do not ship the
scenario as a PowerStore behaviour unless the documentation supports it.
