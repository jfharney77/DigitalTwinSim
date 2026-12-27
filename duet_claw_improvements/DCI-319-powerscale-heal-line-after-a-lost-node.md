# DCI-319 How full DellPowerScaleF910's pools may get and still heal a lost node: with the twin's own +2d:1n bound, an N-node pool can re-protect a failed node's data only below (N − 2)/(N − 1) of usable space, so the four-node F600 pool must stay under 66.7 % (the trace starts at 81.4 %, 27 TB over) and the new three-node F910 pool under 50 %

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

DellPowerScaleF910 derives a pool's usable space from its protection,
+2d:1n (two drives or one node), as an upper bound: a stripe may put at
most two units on a node, so its width is at most `2N` with two parity
units, and `usable_fraction(N) = (N − 1) / N`. The trace starts with a
four-node F600 pool at 81.4 % of 184.32 TB, adds a three-node F910 pool,
and moves 90 TB of training data onto it.

The twin never asks what happens when a node fails. Data stays readable
(that is what `:1n` buys), but the cluster then has to **re-protect**:
rebuild the lost node's units on the survivors, which are now one node
fewer, so both the raw space and the usable fraction shrink. Applying the
twin's own bound to `N − 1` nodes:

- usable before: `U = R (N − 1) / N`, with `R` the pool's raw space
- usable after losing a node: `U′ = R (N − 1)/N × (N − 2)/(N − 1) = R (N − 2) / N`
- so the pool can heal only if `used ≤ U′`, that is **used ≤ U × (N − 2)/(N − 1)**

| Nodes in pool | Heal line (share of usable) |
|---|---|
| 3 | 50.0 % |
| 4 | 66.7 % |
| 5 | 75.0 % |
| 7 | 83.3 % |
| 10 | 88.9 % |

On the twin's own numbers:

- **F600 pool, trace start:** raw 245.76 TB, usable 184.32 TB, 150 TB
  used (81.4 %). After a node loss: raw 184.32 TB, usable 122.88 TB. The
  pool is **27.12 TB over** its heal line: it would run degraded until the
  node is replaced, with a second node failure then losing data.
- **F600 pool, settled:** 60 TB used, under 122.88 TB. The move to the
  F910 pool is also what made the old pool healable, which the twin can
  say and does not.
- **F910 pool:** raw 1,105.92 TB, usable 737.28 TB; after a loss, 368.64
  TB (a two-node pool at the twin's bound). 90 TB is far below, but the
  heal line is 50 %: the new pool is the one that can be filled least
  before a failure becomes a problem, because it has the fewest nodes.

The general reading: **the smaller the pool, the more of it must stay
empty**, and Dell's three-node minimum for a new F-series pool is the
worst case.

## Motivation

- The F910 twin's lesson is "a denser node cannot join the old pool".
  This is that lesson's cost: every new pool starts at the minimum node
  count, where the free space a node failure needs is largest.
- The twin already reports pool fill on every step; a heal line on the
  same gauge turns it from a capacity figure into a risk figure.
- DCI-007 (built) draws per-node fill gauges; DCI-268 retires failing
  drives in the H710; DCI-243 schedules the SmartPools move. None of them
  asks whether a pool can absorb a node loss.

## Current state

- `DellPowerScaleF910/backend/app/engine.py` (`add-ai-factory-twins`,
  `5f368ec`): `MIN_NODES_PER_POOL = 3` (Dell InfoHub), `F910_DRIVES = 24`,
  `F910_DRIVE_TB = 15.36`, `F600_DRIVES = 8` and `F600_DRIVE_TB = 7.68`
  (illustrative), `usable_fraction(nodes) = (nodes − 1) / nodes` with its
  docstring calling it the twin's own bound that ignores metadata and
  reserve space; `_pool()` reports `usable_tb` and `used_percent`.
- The trace's text states 184.32 TB usable and 150 TB used (81.4 %) at the
  start, 737.28 TB added, and 60 TB (32.6 %) and 90 TB (12.2 %) settled.
- No node-failure event and no notion of space reserved for re-protection.

## Proposed design

### Data model

- `PoolState` gains `heal_line_tb` (`U′`), `heal_margin_tb`
  (`U′ − used`, may be negative) and `can_heal` (bool).
- A pure function in the engine:

```python
def heal_line_tb(raw_tb: float, nodes: int) -> float:
    """Usable space left after one node is lost, at the twin's +2d:1n bound.
    0 when fewer than three nodes remain to hold a stripe."""
```

### Rules

- `heal_line_tb = raw × (N − 2)/N` for `N ≥ 3`; for a pool that would drop
  below the protection level's minimum width, the function returns 0 and
  the step text says re-protection needs Dell's documented behaviour,
  which step 1 reads.
- The cluster counter shows the worst pool's margin.
- A use case card, "Can this pool lose a node?", explains the line with the
  table above.

### Optional event

`fail-node` on a what-if trace (`/api/expand?whatif=node-loss`): fail
`f600-1` at the trace's first step and show the degraded pool, then the
same at the settled step, where it heals. The happy-path trace is
unchanged.

## Implementation steps

1. Read Dell's OneFS documentation on protection levels and SmartFail
   (the minimum nodes for +2d:1n, what OneFS does when a pool drops below
   it, the Virtual Hot Spare reserve and its default, and whether
   SmartPools spillover lets re-protection use another pool). Record each
   figure with its source; if Virtual Hot Spare reserves space by default,
   subtract it from `U′` and say so.
2. Add `heal_line_tb` and the three `PoolState` fields with tests pinning
   122.88 TB (F600 at N = 4), 368.64 TB (F910 at N = 3), the −27.12 TB
   margin at the first step and positive margins once the move settles.
3. Add a property test: for fixed raw space per node, the heal line's
   share of usable space rises with `N`.
4. Draw the heal line as a tick on each pool's fill gauge in `ClusterView`
   and add the counter and the use-case card; regenerate the golden with a
   one-line digest note (new fields only, no changed values).
5. Optionally add the `node-loss` what-if trace.

## Acceptance criteria

- At the trace's first step the F600 pool reports `can_heal = false` and
  a margin of −27.12 TB; at the settled step both pools report true.
- The heal-line table above is reproduced by a parametrised test for
  N = 3, 4, 5, 7 and 10.
- No existing value in the golden changes; only fields are added.
- Every statement about OneFS behaviour in the copy carries a Dell source
  or is labelled as the twin's derivation.

## Effort estimate

M (3 to 5 hours): one function, three fields, tests, one gauge tick and a
card. The reading in step 1 is the uncertain part.

## Risks

- The bound is the twin's own and ignores metadata, the Virtual Hot Spare
  reserve and OneFS's actual stripe layout, so the real heal line is lower
  than shown. Present it as a best case.
- OneFS may protect a small pool with mirroring when the node count falls
  below the stripe minimum; the two-node figure may not apply. Step 1
  settles this before the F910 row is shown.
- The F600's drive count is illustrative in the twin; the F600 figures
  inherit that.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-fourth batch). All figures
  computed from `DellPowerScaleF910/backend/app/engine.py` on
  `add-ai-factory-twins` (`5f368ec`) with the twin's `usable_fraction`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
