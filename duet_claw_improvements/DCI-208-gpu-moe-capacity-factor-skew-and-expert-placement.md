# DCI-208 Mixture-of-experts in the GPU twin: random routing drops only 0.58 % of tokens at capacity factor 1.0, router skew drops 21 % and needs a capacity factor of 3.74 to get under 1 %, while dropless experts placed by longest-first put the busiest GPU only 3.7 % over the mean (2.4 times over it if hot experts sit together), and one expert per GPU needs five copies of the hottest

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-11

## Summary

The GPU twin already runs a transformer block (`llm.py`), fused
attention, speculative decoding and a two-die pipeline (`pipeline.py`).
It has no mixture-of-experts (MoE) layer, the layer that decides most of
the cost of today's large models. An MoE layer sends each token to k of E
expert networks, chosen by a router, and the experts are spread over
GPUs. Three choices decide its step time: the **capacity factor** (how
many token slots each expert reserves, as a multiple of its fair share),
whether overflow tokens are **dropped or padded**, and **which GPU holds
which expert**. This item adds an MoE layer on the twin's two dies, with a
scale table for a 64-expert, top-8 layer on 8 GPUs, and proves the three
results below.

1. Randomness is not why tokens are dropped. With a fair router, each
   expert's load has a spread of about √μ, so at μ = 4,096 tokens per
   expert a capacity factor of 1.0 drops 0.58 % and 1.25 drops none.
2. Router skew is why. If the hottest expert gets 4.38 times its fair
   share, a capacity factor of 1.0 drops 20.8 %, and getting under 1 %
   needs 3.74, which pads every expert to 3.74 times the work.
3. Dropless experts cost the busiest GPU's load, and placement decides it.
   At the same skew, putting experts on GPUs in index order (hot ones
   together) makes the busiest GPU 2.40 times the mean; round-robin 1.31;
   longest-processing-time-first (LPT) 1.037. So dropless with LPT is
   3.6 times cheaper than padding to 1 % drops. With one expert per GPU no
   placement helps: the hottest needs five replicas.

## Model

Tokens per step T (in the expert-parallel group), experts E, top-k
routing, G GPUs with E/G experts each, hidden size h. The router gives
token t a set of k distinct experts. Let q_e be the probability that a
token picks expert e; Σ_e q_e = k and q_e ≤ 1. The scale case uses a
Zipf-shaped router, q_e ∝ (rank)^(−s), with s = 0 a fair router; s is a
labelled knob, not a measured router. Expert e's load is X_e. Its fair
share is μ = Tk/E. Capacity C = ⌈cf · μ⌉.

- **Padded (capacity) mode:** every expert processes exactly C slots;
  tokens past C are dropped (passed through the residual). Expert compute
  per GPU ∝ (E/G)·C, so cost ∝ cf. Dropped fraction
  D(cf) = Σ_e E[(X_e − C)⁺] / (Tk).
- **Dropless mode:** every routed token is processed; GPU g's compute
  ∝ L_g = Σ_{e on g} X_e, and the layer waits for max_g L_g.
- **All-to-all:** dispatch and combine move 2 · (T/G) · k · h · (1 − 1/G)
  bytes per GPU per layer (0.82 GB at T = 32,768, k = 8, G = 8 and an
  illustrative 7,168-wide bf16 hidden). Unchanged by placement in
  expectation; reported, not optimised, here.

## Results to prove (in `GPU/spec_moe.md`)

**Lemma 1 (marginals are exact).** If tokens are routed independently
with the same q, then X_e ~ Binomial(T, q_e) exactly, whatever the
correlation between a token's k picks. Proof: X_e is a sum of T
independent indicators, each 1 with probability q_e. Corollary: D(cf)
depends only on the marginals, so it can be computed without simulating
joint top-k picks.

**Lemma 2 (expected overflow).** For X with mean m and spread σ under the
normal approximation, E[(X − C)⁺] = σ[φ(z) − z(1 − Φ(z))], z = (C − m)/σ.
The tests also compute the exact binomial sum by log-gamma terms and a
seeded Monte Carlo (seed 208); the three agree to 0.01 percentage points
on the table below.

**Theorem 1 (skew dominates noise).** By Jensen, E[(X_e − C)⁺] ≥
(E X_e − C)⁺ = (T q_e − C)⁺, so D(cf) ≥ Σ_e (T q_e − C)⁺/(Tk), the
deterministic overflow. And E[(X_e − C)⁺] − (T q_e − C)⁺ ≤ σ_e φ(0) =
σ_e/√(2π). Hence the random part of the drop is at most
Σ_e σ_e /(√(2π) Tk) ≤ √(E/(2πTk)) (Cauchy–Schwarz with Σ q_e = k),
0.62 % at the scale case, independent of skew. Zero systematic drop needs
cf ≥ E · max q_e / k.

**Theorem 2 (padded against dropless).** The padded layer's expert cost
is cf · Tk/G per GPU; the dropless layer's expected cost is
max_g Σ_{e on g} T q_e plus a noise term of order √(Tk/G). For a drop
target ε the padded cost ratio is cf_ε / (max_g load / mean), with cf_ε
found by bisection on D.

**Theorem 3 (placement).** Placing experts to minimise max_g L_g (expected
loads) is makespan scheduling on G identical machines. LPT (hottest
expert to the least-loaded GPU) is within (4/3 − 1/(3G)) of optimal, and
optimal ≥ max(mean, max_e T q_e). Since q_e ≤ 1, a single expert's load
never exceeds the mean when k/G ≥ 1, so with E = 64, k = 8, G = 8 LPT
gets close to the mean at any skew. When k/G < 1 (one expert per GPU,
G = 64), the hottest expert alone is E · max q_e / k times the mean and
no placement helps; the remedy is r = ⌈G · max q_e / k⌉ replicas of it,
each taking 1/r of its tokens.

## Worked tables (E = 64, k = 8, G = 8, T = 32,768; μ = 4,096)

Dropped tokens, padded mode (closed form; seeded Monte Carlo matches to
0.01 points):

| Router skew s | Hottest expert ÷ fair share | cf 1.0 | cf 1.25 | cf 1.5 | cf 2.0 | cf for < 1 % drops |
|---|---|---|---|---|---|---|
| 0 (fair) | 1.00 | 0.58 % | 0.00 % | 0.00 % | 0.00 % | 1.0 |
| 0.25 | 2.17 | 9.53 % | 4.11 % | 1.83 % | 0.26 % | 1.67 |
| 0.5 | 4.38 | 20.80 % | 14.99 % | 11.19 % | 6.57 % | 3.74 |
| 0.7 | 7.23 | 30.91 % | 25.49 % | 21.49 % | 15.89 % | 6.59 |

The deterministic-overflow bound of Theorem 1 matches each skewed cell to
within 0.02 points (for example 20.80 % at s = 0.5, cf 1.0): with skew,
the noise adds nothing visible.

Dropless mode, busiest GPU ÷ mean, by placement:

| s | Index order (hot together) | Round-robin | LPT | Padded cost at 1 % ÷ dropless LPT | G = 64: hottest ÷ mean, replicas |
|---|---|---|---|---|---|
| 0 | 1.000 | 1.000 | 1.000 | 0.99 | 1.00, 1 |
| 0.25 | 1.578 | 1.103 | 1.048 | 1.60 | 2.17, 3 |
| 0.5 | 2.395 | 1.305 | 1.037 | 3.61 | 4.38, 5 |
| 0.7 | 3.213 | 1.574 | 1.037 | 6.35 | 7.23, 8 |

With a fair router the busiest GPU in dropless mode is 0.8 % over the
mean from randomness alone (Monte Carlo, seed 208, 500 trials).

## The twin's drawn case

On the twin's two dies (as in `pipeline.py`): N tokens (the matrix rows,
2 to 8), E = 4 experts (two per die), k = 1 or 2, a seeded router matrix.
Each step: the gate matmul (N × d × E) via `engine.simulate`, a dispatch
`exchange` to the other die, each expert's matmul at its own M (its token
count, or C when padded), a combine `exchange`. A skew slider changes the
router; a mode toggle switches padded and dropless; a placement toggle
moves experts between dies. The scale table above rides in the summary,
like `attention.scale_row`.

## Motivation

Every NVL72, XE9712 and GB300 twin in the repo trains or serves models
whose biggest layers are MoE, and DCI-012 (sync training pace) and DCI-048
(ECMP balls in bins) teach the pieces this layer combines: the slowest
worker sets the step, and random placement is not balanced placement. A
reader leaves knowing why "capacity factor 1.25" is a common default
(randomness alone needs little more than 1) and why it does not save a
skewed router.

## Current state

- `GPU/backend/app/pipeline.py`: two dies, `exchange` states, event list
  schedule (`makespan`), timeline in the summary.
- `GPU/backend/app/llm.py`, `attention.py`: per-op `simulate` reuse,
  `scale_row` pattern for a real-size table beside a drawn toy.
- No MoE, router, capacity or expert-placement code anywhere in the repo.

## Implementation steps

1. Write `GPU/spec_moe.md` with Lemmas 1 and 2 and Theorems 1 to 3 proved,
   and an independent `tools/gpu_moe_tables.py` (exact binomial sums,
   closed form and seeded Monte Carlo, seed 208) that prints both tables.
2. Write `GPU/backend/app/moe.py`: `router_q(E, k, s)`,
   `expected_drop(q, T, cf)`, `cf_for_drop(q, T, eps)`,
   `place(q, G, how)`, `replicas(q, k, G)`, `scale_rows()`; pin both
   tables in tests.
3. Add `simulate_moe(profile, workload, moe)` reusing `engine.simulate`
   for each matmul and `pipeline`'s exchange states; invariants: every
   routed token is processed or counted dropped, never both;
   `macDone` monotonic; drops 0 in dropless mode.
4. Frontend: an `MoePanel` with the skew, mode and placement controls and
   a per-expert load bar against its capacity line; die strip coloured by
   load.
5. Golden digests for every existing preset unchanged.

## Acceptance criteria

- Both tables reproduced by `moe.py` and by the independent script.
- Theorem 1's bound checked by test on every skewed row.
- LPT's ratio never exceeds (4/3 − 1/(3G)) times the lower bound in a
  randomised test over 200 seeded routers.
- Existing traces and digests unchanged; the MoE trace is opt-in.

## Effort estimate with reasoning

XL, deep reasoning: three proofs with bounds that must be checked
numerically, an exact binomial evaluator, a scheduling algorithm with its
guarantee tested, a two-die trace and a panel. About 4 days, and long
verification passes (~400k to 700k tokens) to keep the tables and proofs
consistent.

## Risks

- The Zipf router is a teaching knob. Real routers trained with a balance
  loss sit near s = 0 on average but skew per batch; the panel says so.
- The all-to-all term uses an illustrative hidden size; it is reported,
  not used to rank options.
- Real systems also limit per-GPU memory for replicas; the replica count
  is a lower bound, not a plan.

## Status history

- 2026-12-11: Proposed (04:00 ET slot). `pipeline.py`, `llm.py` and the
  GPU twin's module list read on `add-ai-factory-twins` 5a22ed8; tables
  from a deterministic scratch script (closed form, Monte Carlo seed 208).
  No MoE item exists in the catalog or the repo.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
