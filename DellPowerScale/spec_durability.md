# DCI-008 second pass: mirroring, neighborhoods and node outages that end

Built 2026-12-26 on the 2026-12-10 protection explorer. Code:
`backend/app/durability_views.py` (`GET`/`POST /api/durability`),
`twinkit/durability.py` (`node_chain_transient`, `unavailable_share`,
`transient_cluster_durability`), the "Mirroring, neighborhoods and outages
that end" card in `frontend/src/components/DurabilitySection.tsx`. Second
implementation: `tools/onefs_durability_check.py`. The derivation is in
[`MODEL.md`](MODEL.md), "Mirroring, neighborhoods and outages that end"; this
file records what was asked, what was built and where they differ.

## Derivation in brief

- A `k`x mirror is the cross-node chain with one unit per node, `k − 1`
  parity units and one data unit: `node_chain(u = 1, m = k − 1)`, and a
  reprotect reads one unit per unit rebuilt.
- Neighborhoods are independent chains, one per neighborhood, each over its
  own nodes and drives. Independent exponential losses add: `1/MTTDL =
  Σ 1/MTTDL_i`.
- Outages that end add a third count `c` to the state. Loss needs permanent
  units beyond parity, `u·a + b > m`; reprotects wait while `u(a + c) + b >
  m`; the URE term applies only at `c = 0, u·a + b = m`. With no outages
  that end it is `node_chain` transition for transition.

## Checked

| Check | Where | Result |
|---|---|---|
| Transient chain = node_chain with no outages that end | `twinkit/tests/test_durability.py` | every transition, mean time to 1e-12, split to 1e-9 |
| Exact rational solve | same | to 1e-9 on random layouts |
| Seeded random walk | same | mean within 3 %, paths within 1.5 points |
| One layout by hand | same | every transition pinned |
| URE term never helps | same | property test |
| Split rate between "all permanent" and "outages left out" | same | holds to 1e-4 when nodes return no slower than a reprotect and without the URE term; the counter-cases are pinned |
| Second implementation (component-by-component build, rational solve) | `tools/onefs_durability_check.py`, `tests/test_durability_views.py` | equal to 1e-9 on ten cases, on split and one-group figures at 40 stand-alone and 21 chassis nodes, and on 2x to 4x; neighborhood sizes equal for 4 to 40 nodes, both styles |
| Every outage permanent = the explorer | `tests/test_durability_views.py` | to 1e-12, every policy |
| Below the split, neighborhoods = one group | same | to 1e-12 |
| 3x = +2n without URE on six nodes | same | to 1e-9 |

## Deviations

| Asked | Built | Why |
|---|---|---|
| Mirroring as a protection choice | 2x to 8x on a new route, beside the explorer's table | Default answers byte-identical. "Survives k − 1" is the twin's reading of "mirrored over 2 to 8 nodes". |
| Neighborhoods / failure domains | Neighborhood sizes and independent pricing; chassis failure in words only | A chassis event takes several nodes of one neighborhood at once and needs its own chain and rate; no rate was found. |
| Dell's sizing rule | The blog's growth patterns, including its chassis "(19, 20)" one over its stated maximum of 19 | Followed the pattern; Dell's own pages 403 today. |
| Copy at five levels | Every block of the new view, loss-path words included | The explorer's own intro has levels 1, 3 and 5 and its caveat, notes and loss-path words are standard-only or 1/3/5. Filling them in changes `/api/protection` at levels 1, 2, 4 and 5, so it waits for the owner. The new words use different level-3 text on purpose: leveling is keyed on it. |
| Close the 5,000-year gap | An opt-in "outages that end" model beside the old one, both inputs labelled estimates | The default answer is unchanged. The gap closes only at the no-URE end; with the datasheet ceiling as a rate it does not. |
| Outages that end always help | They can hurt when a node stays away much longer than a reprotect takes | A long outage leaves stripes short of parity and stalls reprotects; pinned and stated on the page. |
