# TI-141 PhysicsME5: losing a controller turns off write-back, so writes wait for the disks, but today the scenario says so and only adds 0.5 ms
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The event log, the guided scenario and the README all say the surviving
controller drops to write-through. The model has no write-back to drop from.
Write latency is disk latency before and after. Model both.

## Current state
- `PhysicsME5/backend/app/engine.py`, `fail-controller`: logs "write cache
  drops to write-through". Afterwards only `ctrl_alive` changes.
- Latency is one figure: drive latency over `(1 - util)`, plus controller
  overhead, plus `failover_latency_ms` 0.5. Writes and reads are identical.
- `controller-failover` run on 2026-12-12 (RAID 10, 10k disks, 2.5k IOPS,
  70 % read): 29.69 ms before, 30.19 ms after. The whole change is the 0.5 ms.
- `README.md` says write caching is not modelled, and also that the scenario
  shows the cache falling to write-through.

## Proposed design
- Split latency into `read_latency_ms` and `write_latency_ms`; the headline
  `latency_ms` is their mix by read share.
- Write-back (two controllers): a write is acknowledged from mirrored cache,
  `cache_ack_ms` (estimate 0.3), while the cache can drain. Drain rate is the
  backend's write capacity (host writes x penalty); dirty data accumulates when
  arrivals exceed it, and a full cache gives the disk latency.
- Write-through (one controller, or a single-controller config): every write
  pays the disk path, including the RAID penalty's read-then-write rounds
  (estimate: two rounds for parity RAID, one for mirroring).
- The backend IOPS identity is unchanged: caching moves when the host is told,
  not how many disk I/Os happen. No write coalescing is claimed.
- State adds `write_cache_mode` and `cache_dirty_pct`.
- The scenario text quotes the two write latencies.

## Implementation steps
1. Add the constants with units and `estimated=True`.
2. Implement the dirty-level update as a pure per-tick rule.
3. Update the strip charts, the scenario narration at levels 1, 3 and 5, the
   labs' thresholds and `MODEL` text in the README.
4. Accept the golden changes, naming this item.

## Acceptance criteria
- With two controllers and an unsaturated backend, write latency is below read
  latency on spinning disks.
- After `fail-controller`, write latency rises by more than the 0.5 ms constant
  and read latency by about 0.5 ms only.
- `backend_disk_kiops` is unchanged on every tick of every existing scenario.
- Sustained writes above backend capacity fill the cache and converge to the
  write-through latency.
- `restore-controller` returns to write-back.

## Sources to confirm
- ME5 Administrator's Guide on write policy, automatic write-through triggers
  (controller failure, supercapacitor, temperature) and whether a survivor
  stays in write-through. Behaviour differs between arrays; confirm before
  building.
- Cache size and acknowledgement time are estimates.

## Risks
- Graded labs may depend on the single latency figure; check `labs.py`.
- DCI-094's read cache splits read latency already; reuse its formula.
