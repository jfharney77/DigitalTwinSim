# A power budget for NvidiaRunAI's pool (DCI-128)

The twin assumes the room can power every allocated GPU at full clock. A
facility cap, a warm afternoon or a lost feed lowers the watts the pool may
draw, and the scheduler then has a second resource to divide. This file
derives how to divide it. Code: `backend/app/power.py` (the model and
`solve`), `backend/app/power_day.py` (the day under a cap), `backend/app/dvfs.py`
(a copy of PhysicsAIFactory's DVFS helpers), `GET /api/power`. Tests:
`backend/tests/test_power.py`.

Every input is an estimate: peak power 700 W per GPU, idle draw 12 % of peak
and DVFS exponent 2.5 (both PhysicsAIFactory's), a clock floor of 0.5, and
each workload's memory-bound share `m` and duty `u`. The ranking of the
policies is what the model is for; the percentages are illustrative.

## The model

Per GPU of gang `j` at clock fraction `φ`:

- power `p_j(φ) = Pmax (ι + (1 − ι) u_j φ^α)`;
- step rate `r_j(φ) = 1 / ((1 − m_j)/φ + m_j)` (the inverse of
  `dvfs.step_time`: the memory-bound share does not stretch);
- useful work `n_j u_j r_j(φ)` GPU-equivalents.

| Workload | m | u | Why (estimate) |
|---|---|---|---|
| v-serve (deploy) | 0.60 | 0.70 | decode is memory-bound; pinned at full clock for its latency |
| n-notebooks | 0.40 | 0.25 | interactive, mostly idle |
| r-sim | 0.20 | 0.95 | simulation plus RL, compute-heavy |
| v-train | 0.25 | 0.95 | large-batch vision training |
| v-sweep | 0.50 | 0.90 | small models, input-bound |
| r-policy | 0.35 | 0.95 | policy training |
| r-explore | 0.45 | 0.90 | small model, environment-bound |
| n-finetune | 0.30 | 0.95 | language-model fine-tuning (not in the item; the twin's estimate) |

At 11:00 (step 4, all 32 GPUs busy, 7 workloads) full power is 19.63 kW, of
which the idle floor is 2.69 kW and the pinned service 2.06 kW; full-clock
work is 27.5 GPU-equivalents.

## Lemma 1: one clock per gang

A synchronous gang with clocks `φ_1 … φ_k` advances at `r(min φ_i)`.
Power is increasing in each `φ_i`. Lowering every `φ_i` to `min φ_i` keeps
the rate and does not raise power, strictly lowering it if any was higher.
So an optimal allocation gives each gang one clock; a per-GPU limit set
unevenly inside a gang buys waiting at the barrier.
`watts_wasted_at_barriers` measures the excess and is 0 on every step under
every policy; it is positive for an uneven split (a test), and a 500-draw
property test checks that random uneven clocks never beat the even ones.

## Lemma 2: work is concave in power

`r(φ) = φ / ((1 − m) + m φ)` has `r'' = −2 m (1 − m) / ((1 − m) + m φ)^3 ≤ 0`,
so it is concave and increasing. Inverting the power law,
`φ(P) = ((P/(n Pmax) − ι) / ((1 − ι) u))^{1/α}` is concave and increasing
because `1/α < 1`. A concave increasing function of a concave function is
concave, so each gang's work `T_j(P_j)` is concave on `[P_j(φ_min), P_j(1)]`.
Checked on 201-point grids for every gang (slopes never increase).

## Theorem: equal marginal work per watt

Maximise `Σ w_j T_j(P_j)` subject to `Σ P_j ≤ B` and the box bounds (the
pinned service fixed at full). A sum of concave functions under one linear
constraint and box bounds: the KKT conditions are necessary and sufficient.
There is a price `λ ≥ 0` such that every gang strictly inside its box has

    g_j(φ) = w_j · d(u_j r_j)/dφ / p_j'(φ)
           = w_j (1 − m_j) / [ Pmax (1 − ι) α φ^{α−1} ((1 − m_j) + m_j φ)^2 ] = λ,

gangs at full clock have `g_j(1) ≥ λ`, and gangs at the floor
`g_j(φ_min) ≤ λ`. The GPU count `n_j` cancels, and **so does the duty
`u_j`**: a GPU that computes a quarter of the time gains a quarter of the
work from a faster clock and pays a quarter of the watts for it. Each `g_j`
strictly decreases in `φ`, so `φ_j(λ)` is well defined and non-increasing,
total power is non-increasing in `λ`, and one bisection on `log λ` (200
steps, each with an 80-step inner bisection per gang) finds the unique
optimum. The KKT residual for interior gangs is below `1e-9` relative, and
the pool's power lands within 1 W below the budget.

**A correction to the item.** DCI-128 as proposed wrote
`g_j = w_j (1 − m_j) / [Pmax (1 − ι) u_j α φ^{α−1} (…)^2]`, with `u_j` in the
denominator. That is the marginal of `n r`, not of the `n u r` the item
maximises and measures. Its consequence is that mostly-idle work looks cheap
to keep at full clock (notebooks at `g(1) = 1.56` per kW against `λ = 0.703`),
and the "optimum" it finds is not one: equal clocks beat it below about 56 %
of full power (`test_the_items_marginal_is_not_the_optimum` runs the item's
price through the same bisection and reproduces its 89.11 %). With the duty
cancelled, notebooks slow like everything else, and the property the item
asked for holds: equal marginal is never below any other policy at any
budget from 50 % to 100 % in 1 % steps.

## Lemma 3: slowing beats evicting

Evicting gang `k` frees `n_k Pmax (1 − ι) u_k φ_k^α` watts (and `ι Pmax` per
GPU more only if its GPUs are powered down) and loses all of `T_k`. By
concavity, spreading a cut over every gang costs less work than taking it
from one, unless the floor binds everywhere. Eviction also costs the work
since the last checkpoint, which the twin's `lostGpuMinutes` already counts
and which the figures below leave out.

## Results at 11:00

Work as a share of full-clock work:

| Budget | Equal clocks | Same watt cap | Borrowers first | Equal marginal |
|---|---|---|---|---|
| 90 % (17.67 kW) | 96.80 % | 96.69 % (582 W) | 97.10 % | **97.15 %** |
| 80 % (15.70 kW) | 93.16 % | 93.04 % (506 W) | 91.98 % | **93.47 %** |
| 70 % (13.74 kW) | 88.94 % | 88.79 % (431 W) | 86.52 % | **89.19 %** |
| 60 % (11.78 kW) | 83.91 % | 83.70 % (355 W) | 82.27 % | **84.09 %** |

The first three columns are the item's to two decimals; the item left the
same-cap cell at 90 % blank. The last column moves by 0.01 to 0.17 points
with the corrected price (the item: 97.14, 93.43, 89.11, 83.92).

The optimum at 70 % (`λ = 0.650` GPU-equivalents per extra kW per GPU; the
item: 0.703):

| Workload | Clock | Cap per GPU | Rate |
|---|---|---|---|
| v-serve | 1.000 (pinned) | 515 W | 1.000 |
| r-sim | 0.887 | 518 W | 0.908 |
| v-train | 0.864 | 490 W | 0.894 |
| r-policy | 0.818 | 438 W | 0.874 |
| n-notebooks | 0.796 | 171 W | 0.867 |
| r-explore | 0.774 | 376 W | 0.861 |
| v-sweep | 0.751 | 355 W | 0.858 |

What the condition says: a gang deserves a watt in proportion to how much of
its step the clock still controls, `1 − m`. Memory-bound work slows first;
compute-bound training keeps the most clock.

**Guarantees as weights.** With borrowed work weighted ½: 92.52 % at 80 %,
88.09 % at 70 %, 83.00 % at 60 %, with in-quota training clocks of at least
0.961, 0.873 and 0.798 (the item: 92.57, 88.17, 83.00 and 0.945, 0.866,
0.789). It still beats borrowers-first by 1.57 points at 70 %.
"Borrowers slow first, guaranteed work keeps full clock" is the worst of the
four at every budget below 90 %.

**Evicting the sweep instead.** At 70 %: 71.33 % with its GPUs idle, 72.57 %
powered down, against 89.19 % slowing everyone; at 60 %: 67.21 % or 68.71 %
against 84.09 %.

## The day under a cap

`GET /api/power?budget_pct=&policy=` applies one facility cap to the whole
day: a share of the pool's full-clock draw at 11:00 (13.74 kW at 70 %).
Before 10:00 it does not bind. At 70 % the price is 0.533 per kW at 10:00,
0.650 at 11:00 and 14:10, 0.698 at 14:11, 0.638 at 18:00 and 0.604 at 20:00.

**Does reclaim change `λ`?** Yes, and the direction follows `m`. The reclaim
at 14:11 swaps the sweep (`m` 0.50) for NLP's fine-tune (`m` 0.30): the
pool's work becomes less memory-bound, every watt buys more, and the price
rises from 0.650 to 0.698. **Should a borrower be evicted when `λ` exceeds
its whole-gang average work per watt?** No: by Lemma 3 evicting is never
better than slowing while the floor does not bind, and the evict row above
says by how much. Eviction to fit a power cap is a last resort for a budget
below the floor of every gang (`feasible: false` in the response, which no
budget from 50 % to 100 % reaches on this day).

## What the twin does not claim

- Real power capping has a response time (tens of milliseconds) and
  firmware boost behaviour; the twin treats a cap as instantaneous, and the
  firmware turns the per-GPU limit into a clock.
- The service is pinned at full clock because its latency is a constraint,
  not a weight. Unpinned, the optimum would slow it too.
- One DVFS exponent for all work; memory-bound kernels may draw differently.
- Run:ai and KAI Scheduler divide GPUs. Nothing here says either divides
  watts; this is what a scheduler that did should do under this model.
