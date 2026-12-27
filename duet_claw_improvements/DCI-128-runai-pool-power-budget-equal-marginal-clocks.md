# DCI-128 A power budget for Run:ai's pool: one clock per gang, equal throughput per marginal watt, and why the scheduler should slow its borrowers a little rather than evict them

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-08

## Summary

NvidiaRunAI's lesson is that a quota is a guarantee, not a fence: GPUs
nobody uses are lent out, and taken back when their owner asks. The twin
assumes the room can always power every allocated GPU at full clock. Rooms
cannot: a facility cap, a warm afternoon or a lost feed (DCI-084, DCI-108,
DCI-113) lowers the watts the pool may draw, and then the scheduler has a
second resource to divide.

This item works out how to divide it and gives the twin a `power-cap`
step. The answer has three parts, each proved below and checked by script
on the twin's own 11:00 allocation (all 32 GPUs busy, 7 workloads):

1. **One clock per gang.** In a synchronous gang the slowest GPU sets the
   step, so any uneven split of a gang's watts is dominated by the even one.
2. **Equal marginal throughput per watt across gangs.** Throughput as a
   function of a gang's power is concave, so the optimum is unique and is
   found by one bisection on a price λ (tokens per extra watt): every gang
   not at a bound runs where its marginal throughput per watt equals λ.
3. **Slow, don't evict.** Because throughput is concave in power and the
   idle floor is paid either way, evicting a borrower to save watts is far
   worse than slowing everyone: at 70 % of full power the optimum keeps
   89.1 % of throughput; evicting the 8-GPU sweep and powering its GPUs
   down keeps 72.6 %.

The policy that sounds fair, "borrowers slow first, guaranteed work keeps
full clock", is the worst of the four the item compares; it loses up to 2.6
points against the optimum. Guarantees are better kept as weights: with
borrowed work weighted ½, in-quota training keeps 0.87 of clock or more at
70 % power and the pool still beats borrowers-first by 1.7 points.

## Motivation

- Run:ai and its open-source KAI Scheduler divide GPUs; power is the
  constraint operators actually hit in an AI factory, and the suite already
  models it at facility scale (PhysicsAIFactory, DCI-084) but nowhere at
  workload scale.
- The twin's idea extends cleanly: a guarantee in GPUs becomes a weight on
  marginal watts, not a fence of watts.
- The lessons are counter-intuitive and checkable: equal clocks are close
  to optimal (within 0.3 points here), borrowers-first is not, and eviction
  is a disaster that its accounting (the twin's `lostGpuMinutes`) does not
  even count.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaRunAI/backend/app/engine.py`: 4 nodes × 8 GPUs; projects Vision
  (quota 12), NLP (12), Robotics (8); `_DEMAND` lists eight workloads with
  category, GPUs, start, work minutes and checkpoint interval;
  `CATEGORY_PRIORITY` train 40, build 125, deploy 150, non-preemptible from
  100. No power, clock or watt appears anywhere in the twin.
- Running at step 4 (`borrow`, 11:00), by script: `v-serve` 4 (deploy),
  `n-notebooks` 2 (build), `r-sim` 4, `v-train` 8, `v-sweep` 8,
  `r-policy` 4, `r-explore` 2; 32 of 32 GPUs. `v-sweep` and `r-explore`
  run over quota.
- `PhysicsCompute/backend/app/pace.py`: `clock_fraction(clamp, alpha) =
  clamp ** (1/alpha)`, `step_time(phi, mem_bound) = (1 − mem_bound)/phi +
  mem_bound`; `constants.py` `dvfs_exponent` 2.5 (estimate). DCI-084
  proposes moving both into `twinkit/dvfs.py`; this item builds on that
  move and does not duplicate it.
- `PhysicsAIFactory` uses `gpu_idle_fraction` 0.12 (estimate). DCI-012's
  pace model gives the gang's step as the slowest GPU's.

## The physics

Per GPU of gang j, at clock fraction φ (1 = full):

- **Power:** `p_j(φ) = Pmax · (ι + (1 − ι) · u_j · φ^α)`, with the idle
  fraction ι = 0.12 and DVFS exponent α = 2.5 from the suite, Pmax = 700 W
  (an estimate for an 8-GPU node of the XE9680 class), and duty u_j the
  share of time the GPU computes (notebooks are mostly idle).
- **Rate:** `r_j(φ) = 1 / ((1 − m_j)/φ + m_j)`, the inverse of
  PhysicsCompute's step time; m_j is the memory-bound share that a lower
  clock does not stretch.
- **Gang:** n_j GPUs, total power `P_j = n_j · p_j(φ_j)`, useful work
  `n_j · u_j · r_j(φ_j)` GPU-equivalents.

### Lemma 1: one clock per gang

A synchronous gang with clocks φ_1 … φ_k advances at `r(min φ_i)` (DCI-012,
ignoring jitter). Power is increasing in each φ_i. Lowering every φ_i to
`min φ_i` keeps the rate and does not raise power, strictly lowering it if
any φ_i was higher. So an optimal allocation gives each gang one clock. In
watts: a per-GPU power limit set unevenly inside a gang buys idle wait at
the barrier, which still draws ι·Pmax.

### Lemma 2: throughput is concave in power

`r(φ) = φ / ((1 − m) + m φ)` has `r'' = −2 m (1 − m) / ((1 − m) + m φ)^3 ≤ 0`,
so r is concave and increasing in φ. Inverting the power law,
`φ(P) = ((P/(n Pmax) − ι) / ((1 − ι) u))^(1/α)` is concave and increasing
in P because 1/α < 1. A concave increasing function of a concave function is
concave, so each gang's throughput `T_j(P_j)` is concave on its feasible
interval. Checked numerically for all seven gangs on 201-point grids
(slopes non-increasing).

### Theorem: equal marginal throughput per watt

Maximise `Σ w_j T_j(P_j)` subject to `Σ P_j ≤ B` and
`P_j(φ_min) ≤ P_j ≤ P_j(1)` (fixed gangs pinned at their bound). The
objective is a sum of concave functions under one linear constraint and box
bounds, so the KKT conditions are necessary and sufficient: there is a
price λ ≥ 0 such that each gang strictly inside its box has

```
g_j(φ_j) = w_j · r_j'(φ_j) / (dp_j/dφ)
         = w_j (1 − m_j) / [ Pmax (1 − ι) u_j α φ_j^(α−1) ((1 − m_j) + m_j φ_j)^2 ] = λ,
```

gangs at full clock have `g_j(1) ≥ λ`, and gangs at the floor have
`g_j(φ_min) ≤ λ`. Note that n_j cancels: the condition is per GPU. Each g_j
is strictly decreasing in φ (both factors of the denominator increase), so
`φ_j(λ)` is well defined and non-increasing, total power `Σ P_j(φ_j(λ))` is
non-increasing in λ, and one bisection on λ finds the unique optimum
(strict concavity in φ gives uniqueness of the clocks).

What the condition says: a gang deserves a watt in proportion to how much
of its step the clock still controls (1 − m), and inversely to how many
watts the next bit of clock costs (u φ^(α−1)). Memory-bound work slows
first; mostly-idle work (notebooks, u 0.25) is cheap to leave at full clock.

### Lemma 3: slowing beats evicting

Evicting gang k frees `n_k Pmax (1 − ι) u_k φ_k^α` watts (and ι·Pmax per GPU
more only if the GPUs are powered down) and loses all of `T_k`. By
concavity, spreading a power cut over every gang costs less throughput than
taking it from one, unless the floor φ_min binds everywhere. The eviction
also costs the work since its last checkpoint, which the twin already
counts as `lostGpuMinutes`.

## Data model

```
WorkloadPower:   id, gpus, mem_bound (est.), duty (est.), weight,
                 pinned: bool (deploy: full clock),
                 phi_min (0.5, est.), quota_status: in | over
PoolPowerResult: budget_w, lambda, per workload {phi, cap_w_per_gpu,
                 rate, marginal}, throughput_fraction, policy
```

Constants, all estimates with a stated reason in `constants.py`:
`PMAX_W = 700`, `IDLE_FRACTION = 0.12` (shared with PhysicsAIFactory),
`DVFS_ALPHA = 2.5` (from `twinkit/dvfs.py`), `PHI_MIN = 0.5`, and per
workload `m` and `u`:

| Workload | m | u | Why (estimate) |
|---|---|---|---|
| v-serve (deploy) | 0.60 | 0.70 | decode is memory-bound; pinned at full clock for its latency |
| n-notebooks | 0.40 | 0.25 | interactive, mostly idle |
| r-sim | 0.20 | 0.95 | simulation plus RL, compute-heavy |
| v-train | 0.25 | 0.95 | large-batch vision training |
| v-sweep | 0.50 | 0.90 | small models, input-bound |
| r-policy | 0.35 | 0.95 | policy training |
| r-explore | 0.45 | 0.90 | small model, environment-bound |

## The algorithm

```
solve(workloads, B):
  fixed = Σ P(pinned at 1)
  if Σ P(all at 1) ≤ B: return all at 1
  if fixed + Σ P(free at φ_min) > B: infeasible -> report the shortfall
  bisect λ on a log scale (200 steps):
     for each free gang: φ_j = clamp(g_j^{-1}(λ), φ_min, 1)   (inner bisection, 80 steps)
     if Σ P > B: raise λ else lower λ
  return the feasible side
```

Deterministic, no randomness, O(J · 200 · 80). Real GPUs take a per-GPU
power limit, not a clock; the output is `cap_w_per_gpu = p_j(φ_j)`, which
the firmware turns into a clock. With caps in 1 W steps the rounding loss
is below one watt per GPU.

## Results (script, the 11:00 allocation)

Full power 19.63 kW, of which the idle floor is 2.69 kW and the pinned
service 2.06 kW. Throughput as a share of full-clock throughput (27.5
GPU-equivalents):

| Budget | Equal clocks | Same watt cap | Borrowers first | Equal marginal |
|---|---|---|---|---|
| 90 % (17.67 kW) | 96.80 % | | 97.10 % | **97.14 %** |
| 80 % (15.70 kW) | 93.16 % | 93.04 % (506 W) | 91.98 % | **93.43 %** |
| 70 % (13.74 kW) | 88.94 % | 88.79 % (431 W) | 86.52 % | **89.11 %** |
| 60 % (11.78 kW) | 83.91 % | 83.70 % (355 W) | 82.27 % | **83.92 %** |

The optimum at 70 % (λ = 0.703 GPU-equivalents per kW per GPU):

| Workload | Clock | Cap per GPU | Rate |
|---|---|---|---|
| v-serve | 1.000 (pinned) | 515 W | 1.000 |
| n-notebooks | 1.000 (g(1) = 1.56 > λ) | 238 W | 1.000 |
| r-sim | 0.875 | 503 W | 0.897 |
| v-train | 0.852 | 476 W | 0.885 |
| r-policy | 0.808 | 427 W | 0.866 |
| r-explore | 0.783 | 385 W | 0.868 |
| v-sweep | 0.760 | 363 W | 0.864 |

Weighted (borrowed work w = ½), measured in raw throughput: 92.57 % at
80 %, 88.17 % at 70 %, 83.00 % at 60 %, with in-quota training clocks of at
least 0.945, 0.866 and 0.789. Eviction of `v-sweep` instead of slowing: at
70 %, 71.30 % (GPUs idle) or 72.56 % (powered down) against 89.11 %; at
60 %, 67.14 % or 68.66 % against 83.92 %.

Two honest readings: equal clocks are close to optimal for this mix (the
memory-bound shares span only 0.2 to 0.5), so the value of the optimiser
is small and the value of *not* doing borrowers-first or eviction is
large; and every m and u is an estimate, so the twin must show the table
as illustrative.

## Proposed design

1. **`NvidiaRunAI/backend/app/power.py`** (pure): the model, `solve()` for
   the four policies, and `explain(result)` listing each gang's marginal.
2. **Engine:** a `power-cap` step after `borrow` with budget 70 % of full,
   new state fields `budgetW`, `poolW`, `clockByWorkload`, `capWByGpu`,
   `throughputFraction`, `powerPolicy`; counterfactuals `borrowersFirst`
   and `evictToFit` carried like `static` and `noreclaim`. Hero counter
   `wattsWastedAtBarriers` exists to be 0 (Lemma 1).
3. **`NvidiaRunAI/spec_power.md`:** the derivation above, the proofs, the
   tables re-computed by `tools/runai_power_tables.py`.
4. **Frontend:** each GPU tile gets a clock bar; the counters show λ as
   "throughput per extra kW".

## Implementation steps

1. Land DCI-084's `twinkit/dvfs.py` (or write it here if DCI-084 has not
   landed) with `clock_fraction` and `step_time` and their tests.
2. Write `spec_power.md` with the three lemmas, the theorem and both
   tables re-computed by an independent script.
3. Write `power.py` with tests: KKT residual below 1e-9 for interior gangs;
   power within 1 W of B; the four-policy table pinned to two decimals;
   Lemma 1 as a property test (random uneven gang clocks never beat even
   ones); Lemma 3 at 70 % and 60 %.
4. Add the step and counterfactuals to the engine with the twin's
   invariants (no GPU over its cap, pool power ≤ budget, pinned service at
   full clock), regenerate the golden digest with a note.
5. Draw clock bars and the λ counter; add tour copy saying which numbers
   are estimates.

## Acceptance criteria

- The four-policy table and the 70 % optimum reproduce to two decimals.
- Equal marginal is never below any other policy at any budget from 50 %
  to 100 % in 1 % steps (property test).
- `wattsWastedAtBarriers` is 0 on every step; positive in a test-only
  uneven-cap counterfactual.
- Engine stays pure; no timer, no randomness.

## Effort estimate

XL, **Deep reasoning** (~400k to 700k tokens): the proofs must be written
and checked carefully (concavity under the clamp, the pinned and floor
cases, uniqueness), every table re-derived independently, and the
interaction with reclaim (does reclaim change λ, and should a borrower be
evicted when λ exceeds its whole-gang average?) worked out before code.
Code itself is about a day.

## Risks

- The model has no per-workload measurements; m and u are estimates. The
  ranking is robust to them, the percentages are not.
- Real power capping has a response time (tens of milliseconds) and
  firmware boost behaviour; the twin treats caps as instantaneous.
- Inference latency targets are a constraint, not a weight; pinning the
  service at full clock is a simplification (with it unpinned the optimum
  slows it to 0.81 at 70 % and gains 0.8 points: 89.88 % against 89.11 %).
- The DVFS exponent is one number for all work; memory-bound kernels may
  draw differently.

## Status history

- 2026-12-08: Proposed (12:00 ET slot). Engine read on `8a5be8a`; tables
  from a script on the step-4 allocation (scripts in /tmp, not kept).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing power.py, power_day.py, PowerPanel.tsx and tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
