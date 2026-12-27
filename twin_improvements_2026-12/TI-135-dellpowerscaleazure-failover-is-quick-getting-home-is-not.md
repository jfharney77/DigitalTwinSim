# TI-135 DellPowerScaleAzure: failover moves no data, but getting home moves whatever the failure destroyed, from 36 minutes of changes to 30 hours and an egress bill
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin builds the recovery copy and never uses it. Run the failover and the
failback, in two cases: the data centre was only unreachable, or its cluster
was lost.

## Current state
- `DellPowerScaleAzure/backend/app/engine.py`: the trace ends in `steady` with
  `target_writable=False` on every step. Steps mention allow-writes as "the
  failover action" but none performs it.
- The twin already computes `FULL_SYNC_MINUTES` 1,800 and
  `INCREMENTAL_MINUTES` 36 for 108 TB and 2.16 TB at 8 Gb/s.
- `catalog.py` has a `failover-failback` option and says egress is charged.
- `schedule.py` (DCI-189) covers how much work is lost (RPO), not the return.

## Proposed design
- `GET /api/extend?scenario=outage|cluster-lost&days=N`; default unchanged.
- Steps: site fails; allow-writes (target writable, no bytes move); N days of
  work in Azure; site returns; reverse sync; writes move back.
- `outage`: the old data is intact, so only changes made in Azure return. With
  the twin's 2 % a day and N = 3: about 6.5 TB, about 108 minutes.
- `cluster-lost`: a replacement cluster needs everything: 108 TB plus growth,
  30 hours or more.
- Fields, scenario only: `returned_tb`, `egress_usd`, `source_writable`,
  `writable_sides`, which must never be 2.
- Egress = returned GB times an illustrative price per GB, editable; at an
  assumed 0.025 USD/GB the two cases are about 160 USD and 2,900 USD. The
  point shown is the ratio and the hours; the price is a placeholder.
- A one-line table: RTO to read-write, time to get home, data moved, cost.

## Implementation steps
1. Add the scenario trace using the existing transfer arithmetic.
2. Add `?scenario=`, `GET /api/scenarios`, 404, and `#scenario=` in the UI.
3. Extend the "somewhere to fail over to" use case with the table.
4. Author levels 1, 3 and 5.

## Acceptance criteria
- `writable_sides` is 1 on every step after allow-writes until the return,
  and 0 or 1 during the switch back.
- `returned_tb` in `outage` equals days x daily change; in `cluster-lost` it
  is at least the dataset.
- Transfer minutes match `transfer_minutes()` for both.
- No bytes move on the allow-writes step.
- Default trace digest unchanged.

## Sources to confirm
- Dell's SyncIQ failover and failback documentation, including resync-prep and
  what it needs from the original source.
- Azure's current egress or ExpressRoute data-transfer price; until read the
  figure is labelled an assumption and is user-editable.
- Failover RTO (mounts, DNS) is not modelled with numbers.

## Risks
- Client redirection is often the longest part of a real failover; name it as
  unmodelled so "quick" is not read as a promise.
- A resync may transfer more than the changed bytes; say the figure is the
  floor.
