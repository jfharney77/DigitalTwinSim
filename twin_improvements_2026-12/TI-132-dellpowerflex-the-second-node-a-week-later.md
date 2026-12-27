# TI-132 DellPowerFlex: the first node loss spends the spare, so whether a second one is repaired in full depends on a fill level chosen months earlier
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace ends at five nodes with protection at 100 % and a sentence saying a
pool filled past its reserve stays degraded. Nothing shows it. Lose a second
node before the spare is restored and compare two fill levels.

## Current state
- `DellPowerFlex/backend/app/engine.py` steps 5 to 8: one node dies, five
  survivors rebuild, `protected_percent` returns to 100.
- `ClusterState` has no fill level and no capacity.
- `protection.py` (DCI-114) compares schemes and prices the chance of further
  failures during a rebuild; `spare_fraction(nodes, spares=1)` is one node.
  It does not ask what happens after the rebuild has used that spare.

## Proposed design
- `GET /api/cluster?scenario=second-node&fill=70|90`, mirrored pool, default
  response byte-identical.
- Capacity model in raw node units: six nodes, one reserved as spare, usable
  data `(6 - 1) / 2 = 2.5` units. At fill f the copies occupy `5f` units.
- After one loss: 5 units of raw, copies need `5f <= 5`, so protection returns
  to 100 % at any legal fill, with no spare left.
- After a second loss: 4 units of raw. Below f = 0.8 the copies fit again. At
  f = 0.9 they need 4.5 units, the shortfall is 0.5, and 0.5 / 2.25 = 22 % of
  chunks stay single-copy, so protection settles at 78 %.
- General threshold: `(n - 2) / (n - 1)` of usable; the card shows it for 6,
  11 and 100 nodes (80 %, 90 %, 99 %).
- New optional state fields `fill_pct`, `spare_nodes_free`, emitted only in
  the scenario. `rebuildParticipants` is 4 on the second rebuild.
- The second failure is stated to arrive after the first rebuild finished, so
  no data is lost in either run.

## Implementation steps
1. Add a pure `capacity.py` with the arithmetic above.
2. Build the scenario trace on the existing state model.
3. Add `#scenario=second-node`, the fill toggle, and a capacity bar (data,
   copies, spare) under `ClusterView`.
4. Reword the step 7 sentence to point at the scenario.

## Acceptance criteria
- Fill 70 ends at `protected_percent == 100`; fill 90 ends at 78.
- Both runs keep IOPS above zero on every step.
- The threshold function returns 0.8 at six nodes and equals the fill at which
  the shortfall first becomes positive.
- No step in either run reports data lost.
- Default trace digest unchanged.

## Sources to confirm
- Dell's PowerFlex 4.x guidance on spare capacity percentage (commonly one
  node or fault set) and on the capacity alerts that block over-filling.
- Whether free unreserved capacity is used for rebuild beyond the spare; the
  model assumes all free raw capacity is.
- Node sizes are equal by assumption; fill levels are illustrative.

## Risks
- Real pools are refused new volumes before they reach 90 %; say that the
  high-fill run assumes thin volumes grew or alerts were ignored.
- IOPS during the second rebuild would be an invented number; scale it from
  the existing per-node 300k and label it.
