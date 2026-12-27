# TI-140 DellPowerStoreElite: a volume's host paths should move when that volume moves, not at one later cutover, because one appliance does not serve another's data
- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace moves all the data to the Elite while the old array goes on serving
it, then switches every host path later. As far as this spec's author
understands PowerStore clustering, block I/O is served by the appliance that
holds the volume, and each migration ends in its own path switch. Verify this
first; if confirmed, reorder the trace.

## Current state
- `DellPowerStoreElite/backend/app/engine.py` step 6: data copies across the
  cluster network "while the prior array keeps serving hosts through its own
  ports (the Elite's front end stays dark until cutover)".
- Step 7: 100 % resident on the Elite, hosts "still being served through the
  paths they always used". Step 8 switches all paths.
- `data_on_elite_pct` is 66 then 100 while `serving_front_end` stays `prior`,
  and DCI-160 draws exactly that.
- IOPS stay at most 1.2x until step 8, by test.
- `anatomy.py` cites white paper H18157 for the cluster networks.

## Proposed design
If Dell confirms that the source appliance does not serve a migrated volume:
- Migration is per volume (or volume group): copy, final sync, path switch,
  next volume.
- Replace `serving_front_end` with `served_by_elite_pct`, equal to
  `data_on_elite_pct` on every step.
- Step 6: both front ends serve. Step 7: the last volume switches. Step 8
  becomes "performance released": the workload limit is lifted now that
  everything is on the Elite, keeping the phase name `cutover`.
- The network between appliances carries copy traffic only, and the text says
  so.
- IOPS rise during rebalance in proportion to volumes moved, at most to the
  twin's post-cutover figure, labelled illustrative.
If Dell documents forwarding for Elite, keep the trace, cite the statement in
step 6 and close this item.

## Implementation steps
1. Read H18157 and any Elite migration document; record the finding in
   `sources.json`.
2. Change engine fields and prose at all levels; update the invariants.
3. Update the chassis glyphs, the tour beats and `README.md`.
4. Accept the golden change with the citation as the reason.

## Acceptance criteria
- A written finding with the quoted sentence exists before any code change.
- `served_by_elite_pct == data_on_elite_pct` on every step.
- `downtime_seconds` stays 0 and IOPS stay at or above the 85 % floor.
- No prose says hosts read migrated data through the prior array.
- Hosts are stated to be mapped to both appliances before the first move.

## Sources to confirm
- H18157, sections on volume migration and host connectivity. Not read for
  this spec.
- Whether Elite's announced "rebalance" differs from today's migration.

## Risks
- This reverses a recently built drawing (DCI-160); tell the owner before
  changing it.
- The "3x only after cutover" test is part of the twin's story and will need
  restating, not deleting.
