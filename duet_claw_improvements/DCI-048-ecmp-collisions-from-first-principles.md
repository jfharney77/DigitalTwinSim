# DCI-048 ECMP collisions from first principles: the fabric's three imbalance guesses become balls in bins

- **Category:** Intelligence
- **Tag:** Deep reasoning
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens: the derivation,
  an exact evaluator, a Monte Carlo cross-check, and re-pinning every
  PhysicsFabric lab, preset and test that reads the old constants)
- **Added:** 2026-12-05

## Summary

PhysicsFabric prices hash collisions with three hand-set constants:
`imbalance_uniform = 0.25`, `imbalance_alltoall = 0.50` and
`imbalance_elephant = 0.85` ("fraction over fair share"), each marked
`estimated=True`, and a fourth, `adaptive_residual = 0.15`, for adaptive
routing. None depends on how many spines there are or how many flows share
them. This item replaces them with the exact expected maximum load of flows
hashed onto equal-cost links, a model whose inputs are the fabric's own
dials (spines alive, leaves, endpoints per leaf, flows per endpoint, flow
sizes). Two results fall out that the current constants get backwards:
the imbalance **grows with the number of spines** for a fixed flow count,
and an all-to-all made of many flows collides **less**, not more, than a
handful of elephants.

## Motivation

- A synchronous collective finishes when its slowest flow finishes, so the
  link that matters is the most loaded one in the whole fabric, not a
  typical one. The model below gives that link's load exactly.
- The twin's labs ("the hash collision under a power budget") grade on the
  worst-link utilisation. With fixed constants, adding spines cannot make
  collisions worse; physically it does (more bins, same few balls). A lab
  built on the wrong sign teaches the wrong sizing rule.
- It gives `adaptive_residual` a mechanism (flowlet rebalancing, or a
  power-of-two-choices pick) instead of a 15 % guess, and shows when
  adaptive routing pays (few, large flows) and when it barely matters (many
  small ones).
- Distinct from DCI-038 (DCQCN and PFC: what happens *after* a link is
  oversubscribed), DCI-033 (link health), DCI-012 (pace of synchronous
  training across GPUs), and DCI-021 (drawing credits on the Quantum-X800
  map). `TWIN_IMPROVEMENTS.md`'s SN6000 items and `physics_specs/03` describe
  ECMP collisions qualitatively; none derives them.

## Current state

All paths on `add-ai-factory-twins`.

- `PhysicsFabric/backend/app/constants.py`: the four constants above, each
  "estimate".
- `PhysicsFabric/backend/app/engine.py` `_imbalance(pattern)` maps
  `uniform` and `incast` → `imbalance_uniform`, `alltoall`,
  `elephant`; in `simulate`, `fair = demand / leaves / spines_alive`,
  `imb *= adaptive_residual` when adaptive, and
  `worst_link_gbps = fair × (1 + imb) × link_demand_scale`.
- `PhysicsFabric/backend/app/labs.py`: `EQ_ECMP = "worst link = fair share ×
  (1 + imbalance); adaptive ⇒ imbalance × 0.15"`; three labs and their
  `REFERENCE_SOLUTIONS` / `GAMING_ATTEMPTS` depend on it.
- `FabricConfig`: `spines` 1–8, `leaves` 2–16, `endpoints_per_leaf` 1–64.
  There is no flows-per-endpoint dial and no flow-size distribution.
- `DellPowerSwitchSN6000/backend/app/engine.py` narrates "an unlucky
  collision stays unlucky for the job" without a number.

## Proposed design

### 1. The model

A two-tier leaf–spine fabric with `L` leaves and `S` live spines. Each leaf
has `S` uplinks; each spine has one downlink to each leaf.

A flow from leaf `a` to leaf `b` is hashed once, at `a`, onto one of the `S`
spines, uniformly and independently (static ECMP). That one choice fixes
both links it crosses: uplink `(a, s)` and downlink `(s, b)`.

So the fabric's links fall into `2L` groups of `S` equal-cost links:

- the `L` uplink groups (one per source leaf), each receiving that leaf's
  outbound flows;
- the `L` downlink groups (one per destination leaf), each receiving that
  leaf's inbound flows, whose spine choices were made independently at
  their sources.

Within a group, `F` equal flows land in `S` bins as a multinomial
`(F; 1/S, …, 1/S)`. For flows of equal size, a link's load is its flow
count, the fair share is `F/S`, and the imbalance the engine wants is

```
imbalance = E[max over all links of count] / (F/S) − 1
```

### 2. The exact distribution of the maximum in one group

For `F` balls into `S` bins,

```
P(max ≤ k) = F! / S^F · [x^F] ( Σ_{j=0}^{k} x^j / j! )^S
```

(the exponential generating function of bins holding at most `k`).

Numerically stable evaluation (no factorial overflow): sweep the bins one at
a time, with state `r` = balls not yet placed:

```
dp_S(F) = 1
for b = S, S−1, …, 1:
    for each r with dp(r) > 0:
        for j = 0 … min(k, r):              # balls this bin takes
            p = C(r, j) (1/b)^j (1 − 1/b)^(r − j)   # binomial split
            dp'(r − j) += dp(r) · p
    (the last bin must take all remaining: allowed only if r ≤ k)
P(max ≤ k) = dp(0)
```

Cost `O(S · F · k)` per `k`, so a full distribution is `O(S · F²)` worst
case; for the twin's ranges (`S ≤ 8`, `F ≤ ~1,000`) that is milliseconds.

### 3. The whole fabric

Treat the `2L` groups as independent (exact for the uplink groups; an
approximation for the downlink groups, whose counts are correlated with the
uplink counts through shared flows; the Monte Carlo check below bounds the
error):

```
P(fabric max ≤ k) = P(max ≤ k)^(2L)
E[fabric max]     = Σ_{k ≥ 0} (1 − P(max ≤ k)^(2L))
```

### 4. Unequal flow sizes

A link's load is the sum of the sizes of the flows hashed onto it. With `F`
flows of sizes `x_i`, one link's load has mean `μ = Σx/S` and variance
`σ² = (1/S)(1 − 1/S) Σ x_i²`. Two regimes:

- many comparable flows: the load is near-normal and the maximum over `n =
  2LS` links is about `μ + σ·√(2 ln n)`, so
  `imbalance ≈ √(2 ln n · (S − 1) · Σx² ) / Σx`; it shrinks as `1/√F`.
- a few elephants among mice: the elephants dominate; evaluate the
  elephants exactly with §2 (their count per link) and add the mice as the
  normal term. The engine exposes this as the `elephant` pattern.

The cross-check below shows how the elephants swamp the mice.

### 5. Adaptive routing

Two mechanisms, each a closed form or a bound, replacing the 0.15 guess:

- **Flowlet / per-chunk rebalancing.** Each flow is split into `k` chunks,
  each sent on the currently least-loaded link. Greedy least-loaded
  placement of equal chunks keeps every link within one chunk of the mean,
  so `imbalance ≤ S / (F·k)`.
- **Power of two choices with stale information** (a switch compares two
  candidate ports' queue depth): the classical result is a maximum of
  `F/S + ln ln S / ln 2 + O(1)` chunks, far below random hashing's
  `Θ(ln S / ln ln S)` excess when `F ≈ S`. Evaluated by seeded simulation
  inside the tests, not in the engine.

The engine picks the mechanism by product (SN6000 adaptive routing; X800 is
credit-based and adaptive by design) and states it in the Explain entry.

### 6. Numbers (computed while writing this spec)

Imbalance (fabric maximum over fair share, minus 1) for the twin's default
`L = 4`, so `2L = 8` link groups, equal-size flows:

| S | F = 16 (one elephant per endpoint) | F = 64 (4 QPs each) | F = 128 (mice) | F = 768 (all-to-all) | power of two choices, F = 16 | flowlets k = 8, bound |
|---|---|---|---|---|---|---|
| 2 | 0.439 | 0.222 | 0.157 | 0.064 | 0.157 | 0.016 |
| 4 | 0.957 | 0.468 | 0.328 | 0.132 | 0.370 | 0.031 |
| 8 | 1.787 | 0.844 | 0.585 | 0.231 | 0.815 | 0.063 |

Other results:

- When `F = S` (one flow per link), the chance of no collision at all in a
  group is `S!/S^S`: 0.5 for S = 2, 0.094 for S = 4, 0.0024 for S = 8.
- Monte Carlo (seed 7, 20,000 trials) against the exact evaluator: S = 4,
  F = 4, 8 groups: 1.951 against 1.956; S = 8, F = 32: 1.225 against 1.225.
- Mixed sizes, S = 8, 8 groups, seeded Monte Carlo: 256 equal mice give
  0.41; adding 4 elephants of 64× a mouse gives 1.96; with 8 elephants,
  1.77. A few elephants set the fabric's worst link.

What this says about today's constants: at S = 2 the uniform guess (0.25) is
close to the mice case (0.157) but the all-to-all guess (0.50) is eight times
the computed 0.064, and at S = 8 the elephant guess (0.85) is less than half
the computed 1.79. The all-to-all pattern's real cost in the fabric is
receiver incast (the twin's separate `incast_concentration`), not hashing.

### 7. Data model changes

- `Workload`: add `flows_per_endpoint: int = 1` (1–64) and
  `elephant_share: float` (0–1, default by pattern), keeping today's
  `pattern` as presets of these.
- New pure module `PhysicsFabric/backend/app/ecmp.py`:
  `p_max_le(F, S, k)`, `expected_fabric_max(F, S, groups)`,
  `imbalance(F, S, groups, sizes=None)`, `adaptive_imbalance(F, S, k)`.
  Cached on `(F, S, groups)`; no randomness in the module.
- `constants.py`: the three imbalance constants and `adaptive_residual` are
  removed; new constants are arithmetic (no estimate) except the chunk count
  `k` for flowlets, which is sourced or flagged.
- `SimState`: add `worst_link_flows`, `fair_flows` and `p_no_collision` so
  the frontend can draw the bins.

## Implementation steps

1. Write `PhysicsFabric/spec_ecmp.md`: §1 to §5 with the proofs (the EGF
   identity, the DP's correctness, the greedy bound) and the table.
2. `ecmp.py` and `tests/test_ecmp.py`: pin the table; the S!/S^S
   probabilities; monotonicity (imbalance non-increasing in F, non-decreasing
   in S and in groups); a seeded Monte Carlo agreement within 2 % (in the
   test only).
3. Swap `_imbalance` in `engine.py` for `ecmp.imbalance`; keep the old path
   behind `legacy_imbalance=True` for one release so lab grading can be
   compared.
4. Re-run the three labs, their reference solutions and gaming attempts;
   re-pin what moves and record each change in the spec.
5. Update `EQ_ECMP`, the Explain entry and the SN6000 narration ("an unlucky
   collision") with the computed probability.

## Acceptance criteria

- No hash-imbalance number in PhysicsFabric is an estimate; each follows from
  the fabric's dials through `ecmp.py`.
- The engine reproduces the table for the default fabric to three decimals.
- Adding spines with a fixed elephant count raises the worst-link imbalance
  in the trace; switching to many small flows lowers it.
- Every lab still has a passing reference solution and failing gaming
  attempts, re-pinned and documented.

## Effort estimate with reasoning

XL, deep reasoning. The evaluator is small, but the work is in the proofs,
the independence approximation for downlink groups (bounded by simulation),
the unequal-size regime, choosing an adaptive mechanism per product, and
re-grading three labs whose numbers were tuned to the old constants.

## Risks

- Real switches hash on 5-tuples with imperfect hash functions; the uniform,
  independent model is a lower bound on collisions for badly chosen hashes.
  The spec says so and keeps the ideal hash as the baseline.
- RoCE traffic often uses several queue pairs per connection; the
  `flows_per_endpoint` default changes the answer a lot. Presets must state
  their choice.
- The downlink-group independence is an approximation; if the Monte Carlo
  gap exceeds 2 % for some preset, compute that preset by exact joint
  enumeration instead.

## Status history

- 2026-12-05: Proposed. Table and checks computed with an exact evaluator
  and seeded Monte Carlo while writing the spec.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsFabric/backend/app/ecmp.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built; default traces changed. Differs from this spec or still missing: Random destinations sit 2 to 6% low (a tested lower bound). No elephant flows.
