# Staged rollouts: the derivation behind `backend/app/rollout.py` (DCI-083)

Every hazard and prior in this file is illustrative. Nothing here is a
measured failure rate; the shapes of the results do not depend on the
numbers, the magnitudes do.

## 1. Evidence is exposure

A release is bad with prior probability `p`. If it is bad, each updated node
independently shows its first symptom after an exponential time with rate
`λ` per node-day. With `n(t)` nodes on the release, each contributes a
hazard `λ` while it runs it, so the first symptom anywhere is the first
event of a non-homogeneous Poisson process with intensity `λ n(t)`:

    P(no symptom by t | bad) = exp(−λ ∫₀ᵗ n(s) ds) = exp(−λ E(t)) = S(E(t))

`E(t)` is the exposure in node-days. The evidence depends on `E` alone, not
on how the node-days were spread over nodes or days. After quiet exposure
`E`, Bayes gives `odds(E) = odds₀ · S(E)`, which is `posterior_bad`.

## 2. Blast radius

If the rollout stops on the first symptom at time `τ`, the nodes running
the bad release are `n(τ)` (or `n(τ + d)` with a detection delay `d`). If no
symptom comes before the rollout completes at exposure `E_D`, all `N` nodes
run it. Changing variables from time to exposure (`dE = n dt`) with
`f = −S′`, the density of the exposure at the first symptom:

    B = ∫₀^{E_D} n(E) f(E) dE + N S(E_D),        D = ∫₀^{E_D} dE / n(E)

For a stage plan with cumulative sizes `n₁ < … < n_K` (each stage's nodes
updated at its start) and soaks `T_k`, `E_k = Σ_{j≤k} n_j T_j`, the
symptom lands in stage `k` with probability `S(E_{k−1}) − S(E_k)`:

    B = Σ_k n_k [S(E_{k−1}) − S(E_k)] + N S(E_K)

`blast_radius` is this formula; `blast_radius_path` integrates the general
form in time, `∫ n(t + d) f(E(t)) n(t) dt + N S(E_end)`, with 8-point
Gauss-Legendre on each piece where `n` is linear.

## 3. The optimal shape

Minimise `B` over increasing `n(E)` with `D` fixed. With multiplier `μ` the
Lagrangian density is `L(n, E) = n f(E) + μ / n`. It contains no derivative
of `n`, so the Euler-Lagrange equation is the pointwise condition
`∂L/∂n = f(E) − μ/n² = 0`:

    n*(E) = sqrt(μ / f(E))

Sufficiency: for each `E`, `n ↦ n f + μ/n` is strictly convex on `n > 0`
(second derivative `2μ/n³ > 0`), so the pointwise minimiser minimises the
integral for that `μ`; `μ > 0` is then fixed by the duration constraint,
and since `D(μ)` is monotone in `μ` there is one such `μ`. For the
exponential case `f = λ e^{−λE}`, `n* ∝ e^{λE/2}`, increasing as required,
so the monotonicity constraint is not binding.

With `n*(E) = c e^{λE/2}`, `n*(E_D) = N` and `x = e^{λE_D/2}`:

    D = ∫₀^{E_D} e^{−λE/2} dE / c = (2/(cλ)) (1 − 1/x),   c = N/x
    ⇒ x = 1 + N λ D / 2

    B* = ∫₀^{E_D} c e^{λE/2} λ e^{−λE} dE + N/x² = 2c(1 − 1/x) + N/x²
       = N (2x − 1) / x²  ≈ 4 / (λ D)   for large x

In time, `dE/dt = n = c e^{λE/2}` integrates to `n*(t) = c / (1 − cλt/2)`,
which reaches `N` exactly at `t = D`.

## 4. Not knowing λ

Gamma prior on `λ` with shape `a` and mean `λ̄` (rate `b = a/λ̄`):

    S(E) = ∫ e^{−λE} Gamma(λ; a, b) dλ = (b/(b + E))^a = (1 + E/b)^{−a}
    f(E) = (a/b)(1 + E/b)^{−a−1}

(a Lomax tail). The same pointwise condition gives
`n*(E) = c (1 + E/b)^{(a+1)/2}`. With `y = 1 + E/b`, `g = (a+1)/2` and
`c = N / y_D^g`:

    D(y_D) = (b/c) ∫₁^{y_D} u^{−g} du      (= (b/c) ln y_D at a = 1)
    B*     = c a ∫₁^{y_D} u^{−g} du + N y_D^{−a}

`D(y_D)` is increasing in `y_D`, so `optimal_continuous` solves it by
bisection. As `a → ∞` the Lomax law tends to the exponential and the
optimum to the known-λ one (pinned in the tests).

## 5. The patch budget

The twin's team patches `admin_capacity_h_day / patch_node_h` nodes a day:
80 for the 500-store NativeEdge fleet (16 h ÷ 0.2 h). Patching all 500 takes
the 6.25-day patch window. A plan that must finish in that window has to
patch at full speed all the way, so **within the window the constant rate is
the only feasible plan and therefore the optimum**: 50.1 nodes expected.
The continuous optimum's 12.6 for the same 6.25 days assumes instant
patching (its last moments update thousands of nodes a day, `dn/dt = λn²/2`),
so it is a bound, not a plan. Staging that respects the budget needs more
days: the optimiser's five-stage plan over 12.5 days gets 10.2.

This corrects the spec's "the order costs nothing in time": it does, and
the twin shows how much.

## 6. Discrete plans

`optimal_stages(N, D, K, risk, rate)` starts from the continuous optimum
sampled at K equally spaced stage starts (rounded up), then runs a fixed
number of coordinate-descent sweeps on the integer stage sizes and a
golden-section search moving soak days between neighbouring stages. A move
is kept only if it lowers `B`, so the result is never worse than the start;
there is no randomness. With a budget each step costs `Δn / rate` days
inside `D`.

## 7. The deterministic trace

The engine places the first symptom at the median exposure `E½` (`S = ½`:
`ln 2 / λ` = 13.9 node-days for a known hazard, `b(2^{1/a} − 1)` under the
prior) and stops there. The trace shows that one outcome; the summary's
`blastRadiusExpected` is the expectation over all of them. The bad change's
outage (240 minutes, an estimate) is scaled by `nodes hit / N`.

## 8. Tables, re-computed by `rollout.py` (N = 500, λ = 0.05)

| Plan | D (days) | Exposure at end | B, λ known | Gamma a = 3 | Gamma a = 1 |
|---|---|---|---|---|---|
| Big bang, no stop | 0 | 0 | 500.0 | 500.0 | 500.0 |
| Canary 10 for 3 d, then all | 3 | 30 | 119.3 | 155.2 | 206.0 |
| Canary 10 for 3 d, 100 for 3 d, then all | 6 | 330 | 30.1 | 38.1 | 68.9 |
| Doubling 1 … 256, one day each, then all | 9 | 511 | 15.1 | 22.2 | 52.4 |
| Optimal continuous, D = 3 | 3 | 146.0 | 25.6 | | |
| Optimal continuous, D = 9 | 9 | 189.3 | 8.8 | | |

| Prior | D | n₀ | Optimal B | Known-λ plan's B in this world |
|---|---|---|---|---|
| a = 3 | 3 | 16.4 | 43.2 | 45.3 |
| a = 3 | 10 | 5.4 | 15.0 | 19.8 |
| a = 1 | 3 | 21.1 | 87.9 | 97.1 |
| a = 1 | 10 | 8.2 | 42.0 | 65.6 |

The 5-stage plan sampled from the D = 9 optimum gives 12.1 (as the spec
found); the optimiser takes it to 9.1. All pinned in `tests/test_rollout.py`,
along with `B* = 25.637` at D = 3 against direct quadrature and
`B* → 4/(λD)` within 1 % at N = 10⁵.

## 9. Assumptions

- Nodes fail independently and identically. A defect that needs a
  particular hardware or site profile is not uniform; the canary should then
  be a representative mix, and a per-class hazard is a follow-up.
- Staged rollout governs the release that carries a `bad-change` event. The
  monthly patch wave's hours and version currency are unchanged.
