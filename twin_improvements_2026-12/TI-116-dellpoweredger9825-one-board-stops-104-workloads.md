# TI-116 DellPowerEdgeR9825: after 13-to-1 a single fault stops all 104 workloads, and the second server that fixes it needs the memory as well as the cores
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The copy says the honest ratio is 13 to 2, but no trace shows why. Play the fault.
At 13 to 1, after the old row is pulled, 104 workloads stop and there is nowhere
to start them. At 13 to 2, 52 stop and restart on the survivor, which then holds
416 of 512 cores. Cores are the easy half: 13 old servers at the twin's 384 GB are
4,992 GB, so the survivor needs more than 4,096 GB, which 32 slots of 128 GB do
not give and 32 of 256 GB do.

## Current state
- `DellPowerEdgeR9825/backend/app/engine.py`: eleven-step project trace with one
  new server; no `scenario` parameter.
- `fallback.py` (DCI-195) prices how long to keep the old row, not a fault after
  it is gone.
- The 13-to-2 point is prose in `engine.py`, `tour.py`, `usecases.py` and one
  catalog option; the 5 TB memory point is in `anatomy.py` and `catalog.py`.

## Proposed design
- `scenarios.py`: `lone-server-fails` and `one-of-two-fails`, starting from the
  consolidated state. Phases `running -> fault -> restart -> degraded -> repaired`.
- New counters on scenario traces: `workloadsDown`, `memoryNeededGb`,
  `memoryOnSurvivorGb`, with a DIMM size control (128 or 256 GB).
- With 128 GB DIMMs some workloads cannot restart; compute how many at the
  illustrative 48 GB per workload (384 / 8): 4,096 / 48 allows 85 of 104.
- Map: the second R9825 drawn only in the two-server scenario.
- `GET /api/consolidate?scenario=`, `/api/scenarios`, 404 for unknown.

## Implementation steps
1. Scenario plans as data, reusing the workload ledger functions.
2. Routes, digests, map glyph, hash route, one tour-independent caption.
3. Tests and smoke manifest.

## Acceptance criteria
- Default trace digest unchanged.
- `lone-server-fails`: `workloadsDown == 104` until repair; ledger still sums to 104.
- `one-of-two-fails`, 256 GB DIMMs: down 52 then 0, committed cores 416 <= 512.
- Same with 128 GB DIMMs: 19 remain down, limited by memory with cores free.
- Restarts are counted; no live migration is implied for a failed host.

## Sources to confirm
No new source; DIMM capacities follow the twin's 32-slot, 8 TB figure. 384 GB and
8 workloads per old server are illustrative, as are times. Say nothing about
repair time beyond "illustrative".

## Risks
Shared storage is assumed so workloads can restart elsewhere. State it on screen;
with local disks the survivor could restart nothing.
