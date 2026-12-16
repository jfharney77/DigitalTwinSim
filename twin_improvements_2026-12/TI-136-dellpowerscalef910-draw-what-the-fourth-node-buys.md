# TI-136 DellPowerScaleF910: in the minimum pool of three a third of the raw space is protection, so a fourth node adds 369 TB usable, its entire raw size
- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin teaches that three is the minimum. It does not show that the minimum
is also the most expensive way to own each usable terabyte. Draw the stripe
for each pool and a ghost fourth node with what it would add.

## Current state
- `DellPowerScaleF910/backend/app/engine.py`: `usable_fraction(nodes)` returns
  `(nodes - 1) / nodes`, the twin's derivation for +2d:1n.
- F910 node raw is 24 x 15.36 = 368.64 TB; the pool of three is 1,105.92 raw
  and 737.28 usable.
- The same function gives 1,105.92 usable for four nodes: an increase of
  368.64 TB. Three nodes cost 1.5 raw per usable TB, four cost 1.33.
- The counters show raw and usable totals; nothing shows where the difference
  goes, and the two scenarios are three nodes and one node.

## Proposed design
- `PoolState` gains `stripe_data_units` and `stripe_parity_units` (2N-2 and 2
  from the same derivation), plus `next_node_usable_tb`.
- Under each pool on the map, a strip of 2N unit cells, two per node, parity
  cells hatched. F600 pool of four: 6+2. F910 pool of three: 4+2.
- A dashed ghost node after the F910 pool labelled "+1 node: +369 TB usable",
  on the `pool` and `tiered` phases.
- Use-case card: a small table for 3 to 6 F910 nodes: raw, usable, raw per
  usable.
- The label says "upper bound, before metadata and reserve", as the function's
  docstring does.
- Cap the table and the derivation where Dell's protection table stops
  applying this stripe; beyond it the twin does not extrapolate.

## Implementation steps
1. Add the three fields with identity tests.
2. Add `frontend/src/stripeGlyphs.ts`, pure, with unit tests.
3. Draw the strips and ghost in the map component; give them accessible names.
4. Accept the golden change for the added fields.

## Acceptance criteria
- `data / (data + parity) == usable / raw` for every pool state.
- `next_node_usable_tb` equals usable(N+1) minus usable(N): 368.64 for the
  F910 pool.
- Each node contributes exactly two cells to its pool's strip.
- The single-node scenario draws no strip for the unprovisioned node and no
  usable figure for it.
- All existing field values are unchanged.

## Sources to confirm
- Dell's OneFS protection table: that +2d:1n on three nodes is 4+2 and on four
  is 6+2. These match the derivation but were not read for this spec.
- Whether 24-drive all-flash pools of this size are suggested a different
  protection policy by OneFS; if so, the strip follows it.

## Risks
- Virtual hot spare and metadata reduce both figures; the absolute TB are
  optimistic while the step from three to four holds.
- The sentence "adds its entire raw size" is true only while the stripe can
  widen by two units per node. State that beside it.
