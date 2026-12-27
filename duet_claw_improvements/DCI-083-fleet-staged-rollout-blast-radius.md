# DCI-083 Staged rollouts in PhysicsFleet: how wide each wave should be, so a bad release is caught on a dozen stores instead of five hundred

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-06

## Summary

PhysicsFleet's monthly release goes to every node in one undifferentiated
wave, and a bad change either reaches production (240 minutes of outage)
or is caught by Automation Studio's test gate. Real fleets of hundreds of
edge sites do something in between: they update a few sites, wait, and
widen. This item adds a physically and statistically grounded model of
that staged rollout:

- a bad release shows a symptom on each updated node at hazard λ per
  node-day, so the evidence a rollout gathers is its **exposure**, the
  node-days of updated nodes running so far;
- the **blast radius** is how many nodes run the bad release when the first
  symptom stops the rollout;
- a closed-form optimal wave schedule for a fixed rollout duration, its
  discrete version (the stages an operator actually runs), and a Bayesian
  extension for a hazard nobody knows in advance.

The headline, for the twin's own 500-store NativeEdge fleet with a hazard of
one symptom per 20 node-days and the 6.25 days the ops team already spends
patching: updating at a constant rate and stopping on the first symptom
exposes **50 stores** on average; shaping the same 6.25 days optimally
exposes **12.6**; not stopping at all exposes **500**. The best plan's
blast radius is close to **4 ÷ (λD)** nodes, **whatever the fleet's size**.

## Motivation

- `PhysicsFleet/backend/app/engine.py` lines 277 to 290 queue the whole
  fleet's patch hours on the release day (`nodes_total × per_node ×
  stack_factor`) and recover `version_current` as hours are worked. There
  is no order, no soak and no stop rule: a release is either good or, via
  the separate `bad-change` event, an outage of a fixed 240 minutes.
- The NativeEdge personality's 500-store fleet (`EDGE_500`) is where the
  choice matters most, and the twin already has the time budget that makes
  it a real trade: 500 nodes × 0.2 h at 16 h/day is 6.25 days of patching
  (`patch_node_auto_h`, `admin_capacity_h_day`). Staging costs no extra
  time if it is done within that window.
- The question "how big should the canary be, and how long should it
  soak?" is usually answered by habit (1 %, then 10 %, then everyone). It
  has a derivable answer, and the derivation teaches why: widen when the
  evidence says the release is probably good, and evidence is node-days.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsFleet/backend/app/engine.py`: tick of one day; `bad-change`
  event (lines 134 to 147) charges `bad_change_outage_minutes` (240) unless
  Automation Studio's `test_gate` holds; monthly wave every `update_days`
  (30); version currency recovers as admin hours are spent.
- `PhysicsFleet/backend/app/constants.py`: `patch_node_auto_h` 0.2,
  `patch_node_manual_h` 2.0, `admin_capacity_h_day` 16, all labelled
  estimates.
- `PhysicsFleet/backend/app/presets.py`: `EDGE_500` (500 sites × 1 node),
  `EDGE_HA` (50 × 2), `VXRAIL_8`, `PRIVATE_2STACK`, `STUDIO`.
- DCI-066 (Proposed) draws the release wave on `FleetView` as tiles; this
  item gives that drawing an order and a stop to show. No catalog item,
  repo spec or improvement list covers staged rollout or canaries
  (searched "canary", "staged rollout" and "rollout" on both branches and
  in this directory, 2026-12-06).

## The model

### Evidence is exposure

A release is bad with prior probability `p`. If it is bad, each updated
node independently shows its first symptom after an exponential time with
rate `λ` per node-day. Let `n(t)` be the number of updated nodes at time
`t` and

```
E(t) = ∫₀ᵗ n(s) ds          (exposure, node-days)
```

Given a bad release, the first symptom anywhere arrives at the first event
of a Poisson process with intensity `λ n(t)`, so

```
P(no symptom by t | bad) = S(E(t)) = exp(−λ E(t))
```

The rollout's evidence is a function of exposure alone, not of how it was
spread over nodes or days. After exposure `E` with no symptom, Bayes gives

```
p(E) = p S(E) / (p S(E) + 1 − p)        odds(E) = odds₀ · S(E)
```

### Blast radius

Assume the rollout stops on the first symptom (detection delay is treated
below). The number of nodes running the bad release at that moment is
`n(τ)`, with `τ` the symptom time. Changing variables from time to
exposure (`dE = n dt`), with `f(E) = −S′(E)` the density of the exposure at
detection,

```
B = E[n at detection] = ∫₀^{E_D} n(E) f(E) dE + N · S(E_D)
```

where `E_D` is the exposure when the rollout completes and the last term is
the bad release slipping through the whole rollout undetected (every node
exposed). The rollout's duration is

```
D = ∫₀^{E_D} dE / n(E)
```

### The optimal shape (calculus of variations)

Minimise `B` over increasing `n(E)` from a start `n₀` to `N`, for a fixed
duration `D`. The Lagrangian is `n f + μ / n`; its pointwise stationarity
gives

```
f(E) − μ / n² = 0   ⇒   n*(E) = sqrt(μ / f(E))
```

**The wave width at any moment is inversely proportional to the square
root of the current detection density.** For the exponential case
`f = λ e^{−λE}`, so `n* ∝ e^{λE/2} ∝ (odds₀ / odds(E))^{1/2}`: widen in
proportion to the inverse square root of the posterior odds that the
release is bad.

With `n*(E) = c e^{λE/2}` and `n*(E_D) = N`, the duration constraint gives
`(2/(cλ)) (1 − e^{−λE_D/2}) = D`. Writing `x = e^{λE_D/2}`:

```
x = 1 + N λ D / 2,    n₀ = c = N / x,    B* = N (2x − 1) / x²  ≈  4 / (λ D)  for large x
```

In time, `dE/dt = n` gives `n*(t) = c / (1 − cλt/2)`: hyperbolic growth that
reaches `N` exactly at `t = D`. The approximation `B* ≈ 4/(λD)` has no `N` in
it: for a fleet much larger than `4/(λD)`, the best possible staged rollout
exposes about the same number of nodes however big the fleet is.

### Not knowing λ

Some defects bite on every node within hours; others need a rare input.
Put a Gamma prior with shape `a` and mean `λ̄` on `λ` (rate `b = a/λ̄`).
Marginally,

```
S(E) = (1 + E/b)^{−a}        f(E) = (a/b) (1 + E/b)^{−a−1}
```

(a Lomax tail), and the same Euler–Lagrange condition gives

```
n*(E) ∝ (1 + E/b)^{(a+1)/2}
```

polynomial growth instead of exponential. As `a → ∞` it returns to the
known-λ schedule. With a heavy tail (`a = 1`) the evidence of a quiet
canary is weaker, so the right plan widens later and the achievable blast
radius is larger. The duration constraint is solved for the end exposure by
bisection on `y = 1 + E_D/b` (it is monotone), then `c = N / y^{(a+1)/2}`.

### Detection delay and stage granularity (in scope, solved numerically)

- A delay `d` between symptom and stop adds the nodes updated during it:
  `B_d = E[n(τ + d)]`. The stationarity condition becomes an integral
  equation; it is solved on the discrete stage plan below rather than in
  closed form.
- Operators run stages, not curves. A plan is `K` stages with cumulative
  node counts `n₁ < … < n_K = N`, each soaking `T_k`. With
  `E_k = Σ_{j ≤ k} n_j T_j`:

```
B(plan) = Σ_k n_k [S(E_{k−1}) − S(E_k)] + N S(E_K),    D = Σ_k T_k
```

  The optimiser fixes `K` and `D`, starts from the continuous optimum
  sampled at the stage starts, and improves by coordinate descent on
  integer `n_k` and a golden-section search on each `T_k`, with a fixed
  iteration count so the result is deterministic.
- The patching budget bounds the speed of a stage: updating `Δn` nodes
  takes `Δn × patch_node_auto_h / admin_capacity_h_day` days, which is a
  lower bound on that stage's length. The optimiser enforces it.

## Worked numbers

Computed with a short script while writing this spec (`N = 500`,
`λ = 0.05` per node-day, i.e. one symptom per 20 node-days; prior shapes
`a = 3` and `a = 1` with the same mean). Every λ here is illustrative and
labelled so in the twin.

| Plan | Duration D (days) | Exposure at end (node-days) | Blast radius, λ known | Gamma prior a = 3 | Gamma prior a = 1 |
|---|---|---|---|---|---|
| Big bang, no stop | 0 | 0 | 500.0 | 500.0 | 500.0 |
| Canary 10 for 3 d, then all | 3 | 30 | 119.3 | 155.2 | 206.0 |
| Canary 10 for 3 d, 100 for 3 d, then all | 6 | 330 | 30.1 | 38.1 | 68.9 |
| Doubling 1, 2, … 256, one day each, then all | 9 | 511 | 15.1 | 22.2 | 52.4 |
| Optimal continuous, D = 3 | 3 | 146.0 | **25.6** | | |
| Optimal continuous, D = 9 | 9 | 189.3 | **8.8** | | |

The optimal continuous plan under each prior, for `D = 3` and `D = 10`,
with the known-λ plan evaluated in the same world for comparison:

| Prior | D | n₀ | Optimal B | Known-λ plan's B in this world |
|---|---|---|---|---|
| a = 3 | 3 | 16.4 | 43.2 | 45.3 |
| a = 3 | 10 | 5.4 | 15.0 | 19.8 |
| a = 1 | 3 | 21.1 | 87.9 | 97.1 |
| a = 1 | 10 | 8.2 | 42.0 | 65.6 |

Checks done while writing: `B* = N(2x−1)/x²` agrees with direct numerical
integration of the optimal `n(E)` to five digits at `D = 3` (25.637), and
the duration of each optimal plan integrates back to `D` to three
decimals. A simple 5-stage plan sampled from the `D = 9` optimum at the
stage starts (5, 6, 8, 11, 22, then 500) gives 12.1; 10 stages give 9.6,
approaching 8.8.

**The twin's own fleet.** The 500-store wave already takes
`500 × 0.2 / 16 = 6.25` days. Patching at that constant rate (80 stores a
day) and stopping on the first symptom gives a blast radius of **50.1**;
the optimal shape over the same 6.25 days gives **12.6**, starting with 6.3
stores; with no stop rule it is **500**. The order costs nothing in time.

## Proposed design

### Data model

```python
class RolloutPolicy(CamelModel):
    mode: Literal["all-at-once", "constant-rate", "stages", "optimal"] = "all-at-once"
    stages: list[Stage] = []            # cumulative nodes, soak days
    stop_on_symptom: bool = True
    detection_delay_d: float = Field(0.0, ge=0, le=7)

class ReleaseRisk(CamelModel):
    p_bad: float = Field(0.05, ge=0, le=1)          # illustrative
    hazard_per_node_day: float = Field(0.05, gt=0)   # illustrative
    hazard_shape: float | None = None                # None = known λ; else Gamma shape a
```

`FleetConfig` gains `rollout: RolloutPolicy`; `Scenario` gains `release:
ReleaseRisk`. Defaults reproduce today's trace exactly (all at once, and no
bad release unless the existing `bad-change` event fires), so the golden
digests do not move.

### Pure module `PhysicsFleet/backend/app/rollout.py`

- `survival(E, risk)`, `density(E, risk)`
- `blast_radius(plan, risk, N)` (discrete formula above) and
  `blast_radius_curve(n_of_E, E_D, risk, N)` (trapezoid quadrature with a
  fixed step count)
- `optimal_continuous(N, D, risk)` (closed form for known λ, bisection for
  the Gamma prior)
- `optimal_stages(N, D, K, risk, min_stage_days)` (sampled start, then
  deterministic coordinate descent)
- `posterior_bad(E, risk)`

### Engine coupling

On a release day the engine builds the plan, updates nodes per the plan
day by day within the admin-hour budget, and accumulates exposure. For a
deterministic trace the bad release's first symptom is placed at the
**median** exposure `E½` where `S(E½) = ½` (`ln 2 / λ` for known λ), and
the blast radius at that point is reported alongside the expected value
from `rollout.py`. The log names the stage, the nodes exposed and the
posterior odds at each widening. Outage minutes scale with nodes exposed
(the existing 240 minutes becomes the fleet-wide value, scaled by
`exposed / N`, an explicitly labelled estimate).

### UI

- A rollout panel: mode, stages editor, delay, the prior; a small chart of
  `n(t)` for the chosen plan against the optimum for the same duration, and
  the blast radius of each.
- DCI-066's tile drawing, once built, colours tiles by stage.
- A guided scenario `widen-on-evidence` with three variants side by side
  (constant rate, canary-then-all, optimal), using the variants table the
  Private Cloud scenarios already use.

## Implementation steps

1. Write `PhysicsFleet/spec_rollout.md`: the derivations above in full
   (Poisson first-arrival, the change of variables, the Euler–Lagrange step
   including why the pointwise condition is sufficient here, since the
   integrand `n f + μ/n` is convex in `n`), the Gamma-mixture marginal, and
   both tables re-computed independently of this spec's script.
2. `rollout.py` with tests: closed form against quadrature (25.637 at
   `N = 500, λ = 0.05, D = 3`); `B* → 4/(λD)` as `N` grows (relative error
   under 1 % at `N = 10⁵`); `optimal_stages` never worse than the sampled
   start; the Gamma-prior optimum tends to the known-λ optimum as `a → ∞`;
   `posterior_bad` decreasing in exposure; both tables pinned.
3. Models and engine coupling behind the defaults; golden digests unchanged
   for every existing scenario.
4. Constants: `p_bad` and the hazard labelled estimates with a source line
   saying so; no invented industry statistic.
5. Rollout panel, the `n(t)` chart, and the guided scenario with its
   narration pinned to engine numbers (house style: the narration's numbers
   are tested).

## Acceptance criteria

- With the default policy every existing PhysicsFleet trace is
  byte-identical (golden digests pass).
- On `EDGE_500` with `λ = 0.05`, the three-variant scenario reports blast
  radii of 50.1 (constant rate, stop), 12.6 (optimal, same 6.25 days) and
  500 (no stop), to one decimal.
- The two tables above are reproduced by `rollout.py` to one decimal.
- The UI never presents the hazard or prior as measured; each shows
  "illustrative" beside it.

## Effort estimate with reasoning

XL, deep reasoning, about 3 to 4 days and roughly 400k to 700k tokens: the
derivation has to be written out and checked carefully (the convexity
argument, the Lomax marginal, the duration constraint with the admin-hour
floor), the discrete optimiser must be deterministic and provably no worse
than its start, both tables must be re-derived independently, and the
engine coupling must leave every existing trace unchanged. The UI is
modest by comparison.

## Risks

- Independence across nodes is the model's core assumption. A defect that
  needs a specific hardware or site profile is not uniform across the
  fleet; the stage order then matters (canary on a representative mix).
  The spec flags this in the README and leaves a per-class hazard as a
  follow-up rather than pretending to model it.
- Placing the symptom at the median exposure keeps the trace deterministic
  but shows one outcome, not the expectation; the UI shows both, labelled.
- The optimal plan's first stage can be fractional (6.3 stores); the
  discrete plan rounds up and reports the cost of rounding.
- Users may read "12.6 stores" as a promise. The page states the model's
  assumptions under the chart.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py`, `presets.py`,
  `models.py` and the README read on `add-ai-factory-twins` at `8a5be8a`.
  Both tables and the 6.25-day comparison were computed with a short
  script while writing the spec, and the closed form was checked against
  numerical integration.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/rollout.py and RolloutPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
