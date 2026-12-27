# DCI-133 What a clock costs in years: a silicon wear-out ledger for the GPU twin, where electromigration, gate-oxide breakdown and NBTI are summed over the thermal run, a 10 % boost costs 97 % of the chip's life, and clocking memory-bound kernels down buys the same throughput with 34 % more life

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-08

## Summary

DCI-001 gave the GPU twin a die temperature that moves with the clock, the
load and the coolant, and a governor that throttles at the limit. What the
twin cannot say is what a degree or a megahertz costs over the chip's life.
DCI-028 priced the solder joints' thermal cycling; nothing prices the
silicon itself, which wears by three mechanisms with very different
sensitivities:

- **Electromigration (EM)** in the copper interconnect: copper atoms pushed
  by current. Strongly temperature-driven, mildly current-driven.
- **Time-dependent dielectric breakdown (TDDB)** of the gate oxide:
  strongly voltage-driven.
- **Negative bias temperature instability (NBTI)**: a threshold-voltage
  shift that grows with time under bias until the timing guardband is used
  up. Voltage- and temperature-driven, and sub-linear in time.

This item adds `GPU/backend/app/wearout.py`: the three mechanisms as
acceleration factors relative to a reference condition, combined into one
damage rate by Miner's rule, integrated over the thermal run's samples, and
a clock policy that maximises throughput under a lifetime budget. The
headline results, from the script below on the H100-SXM profile's own
thermal constants (every wear constant an estimate):

1. A 10 % clock boost on a compute-bound kernel at 35 °C coolant cuts the
   modelled life from 5.0 years to 0.16 years (−97 %); TDDB's voltage
   term alone multiplies damage 94-fold. A 10 % cut stretches it to 41.7.
2. Coolant temperature matters as much as clock: at the same clock, 25 °C
   coolant gives 11.3 years and 45 °C gives 2.2.
3. Memory-bound kernels gain nothing from clock above their knee (here
   0.4). The optimal policy clocks them to the knee, which costs no
   throughput and removes almost all their wear (life at rate 18.9 years
   at full clock, about 8,000 at the knee). At equal throughput this
   stretches the mix's life from 5.0 to 6.7 years; at equal life it buys
   0.6 % more throughput, and spends it boosting compute kernels when the
   coolant is cold.

## Motivation

- Clocks and temperature are the twin's dials, and "is boost free?" is the
  question every GPU buyer asks. Today the twin answers only in watts and
  throttling seconds; the answer that matters to a fleet owner is in years.
- The three mechanisms disagree on what to fear (heat for EM, voltage for
  TDDB and NBTI), which is a better lesson than any one of them.
- The equal-marginal-wear policy is the lifetime twin of DCI-128's
  equal-marginal-watt policy for Run:ai, and reuses its algorithm.
- No mechanism of silicon wear appears on either branch: `git grep` finds
  no "electromigration", "NBTI", "TDDB" or "Black's" anywhere.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`; `main` has the original GPU
twin without the thermal run.

- `GPU/backend/app/thermal.py`: the two-node network, `heat_watts`
  (`P = idle (1 − leak) + leak·idle·2^((T − t_ref)/doubling) + lane_w·L·u_c·f³
  + byte_w·B·u_m`), backward-Euler `step`, `run()` returning one sample per
  second with `t_die`, `power_w`, `clock` and `throughput`, and
  `steady_die_temp()` by bisection. The `f³` term is the module's stated
  assumption that voltage tracks the clock.
- `GPU/backend/app/profiles.py`: H100-SXM `Power(idle_w=60, lane_w=0.13,
  byte_w=6)`, 132 × 32 = 4,224 lanes, 16 bytes per cycle, `Thermal(liquid,
  r_ds=0.04, r_sa=0.02, t_ambient=35, t_throttle=87)`, leakage half of idle
  at 40 °C doubling every 25 K.
- `GPU/backend/app/models.py`: `Thermal`, `ThermalSample`, `ThermalInfo`;
  no wear field.
- DCI-028 (Implemented, `8a5be8a`) models solder fatigue from thermal
  cycles; it is the package's wear, not the silicon's.

## The physics

All acceleration factors are relative to a reference condition R: clock
f = 1, voltage V = 1 (in the twin's normalised units), die temperature
T_R = the steady temperature of a compute-bound kernel at f = 1 and 35 °C
coolant (77.08 °C on H100-SXM with the duty below). k is Boltzmann's
constant, 8.617 × 10⁻⁵ eV/K; temperatures in kelvin inside exponentials.

**Electromigration (Black's equation).** TTF_EM = A · J⁻ⁿ · exp(E_a/kT). The
current density in a signal or power-grid wire scales with the switching
current, C·V·f, so with V ∝ f in the twin, J ∝ f². Hence

  AF_EM(f, T) = f^(2n) · exp[(E_a/k)(1/T_R − 1/T)], n = 2, E_a = 0.85 eV.

**TDDB (power-law voltage model).** TTF_TDDB = A · V^(−γ) · exp(E_a/kT):

  AF_TDDB(f, T) = V^γ · exp[(E_a/k)(1/T_R − 1/T)], γ = 40, E_a = 0.6 eV.

**NBTI.** ΔV_th = K(T, V) · t^m with K = K₀ V^β exp(−E_a/kT), m = 1/6,
β = 3.5, E_a = 0.12 eV; failure when ΔV_th reaches the guardband.

Every number above is an estimate to be replaced by cited values (JEDEC
JEP122 for the model forms and typical activation energies, plus at least
one published foundry or academic measurement per mechanism). The item's
structure does not depend on them; the sensitivity tables show which
conclusions do.

### Lemma 1: a power-law-in-time mechanism is a Miner sum with exponent 1/m

Under piecewise-constant stress with K_i on interval Δt_i, the
equivalent-time construction (each new interval continues from the
reference-stress time that gives the same ΔV_th) gives, by induction on the
intervals,

  ΔV_th(end) = (Σ_i K_i^(1/m) Δt_i)^m.

Failure at ΔV_crit means Σ_i Δt_i / TTF_i = 1 with TTF_i =
(ΔV_crit/K_i)^(1/m). So NBTI enters Miner's rule like the other two, with
AF_NBTI = (K/K_R)^(1/m): effective activation energy E_a/m = 0.72 eV and
effective voltage exponent β/m = 21. This is why a mechanism that looks
mild in ΔV_th (exponent 3.5) is harsh in lifetime. The lemma assumes no
recovery when stress is removed; NBTI does partly recover, so the model is
conservative, and the spec must say so.

### Lemma 2: the die's temperature is quasi-static on a lifetime scale

The die's thermal time constants are seconds (R_ds·C_d = 2.4 s on
H100-SXM); a mission is years. Using steady T per operating state instead of
the transient adds an error bounded by
max |AF(T(t)) − AF(T_ss)| × (transient length / state length), which is
under 10⁻⁴ for states lasting an hour or more. The ledger may therefore
integrate the twin's per-second samples directly (exact for the run) and
use steady temperatures for planning (exact to that bound).

### Combination

Mechanisms are competing risks. With weights w_m (each mechanism's share of
the reference damage, estimates: EM 0.35, TDDB 0.25, NBTI 0.40) and design
life L_D (estimate 5 years at R continuously),

  d(f, T) = (1/L_D) Σ_m w_m AF_m(f, T),   life at a constant state = 1/d,
  damage over a run = Σ_samples d(f_i, T_i) Δt.

### Theorem: equal marginal wear per unit of throughput

Let the device spend fraction p_s of its time in state s (kernel class ×
coolant bin), with throughput g_s(f) (concave, non-decreasing, from
`kernel_cycles`) and damage rate D_s(f) = d(f, T_ss,s(f)) (increasing).
Maximise Σ p_s g_s(f_s) subject to Σ p_s D_s(f_s) ≤ 1/L_target and
f_floor ≤ f_s ≤ f_max. With multiplier λ, the optimum satisfies, in every
state,

  g_s'(f_s) = λ D_s'(f_s) where interior, and f_s = argmax[g_s − λ D_s]
  in general.

When D_s is convex and g_s concave the stationary point is the unique
optimum. Convexity of D_s in f is not guaranteed analytically (T_ss(f) is
itself an implicit function); the implementation does not rely on it: the
per-state argmax is a global grid search with refinement, and the tests
check convexity numerically on every shipped profile.

**Corollary (the knee).** For a memory-bound kernel with pipelined loads,
g_s(f) = 1 for f ≥ C/L and falls below it. Any f above the knee adds wear
and no throughput, so the optimum is f_s = max(C/L, f_floor) for every
λ > 0. In the worked mix C/L = 0.4.

## Data model

- `WearMechanism(name, ea_ev, volt_exp, freq_exp, weight, source,
  estimated)`; `WEAR: dict[str, WearMechanism]` in `GPU/backend/app/
  wearout.py`, every row with a source string.
- `Workload.wear: bool = False` (and `design_life_years: float = 5.0`).
- `ThermalSample.wear_rate: float | None` (damage per year at that
  sample's state).
- `ThermalInfo.wear: WearInfo | None` with `life_years_at_run_rate`,
  `damage_by_mechanism` (shares summing to 1), `reference_t_die`,
  `life_if_clock` (a small table over f = 0.8, 0.9, 1.0) and
  `life_if_coolant` (25, 35, 45 °C).
- `WearPolicy` for the planner: `states: list[(p, coolant_c, kernel_class)]`,
  `target_years`; result `clocks`, `throughput`, `lambda`.

## The algorithm

1. **Ledger.** For each thermal sample i: V_i = f_i; d_i from the three
   AFs at (f_i, T_die,i); accumulate Σ d_i Δt; report life at the run's
   average rate and each mechanism's share. O(samples).
2. **Planner.** Outer bisection on log λ (45 steps) until
   Σ p_s D_s(f_s(λ)) meets the budget; inner per-state argmax of
   g_s − λD_s on a 41-point grid refined three times; T_ss by bisection
   (60 steps). A flat-clock baseline by bisection on one f for comparison.
3. **Online form (documented, not built in the first pass).** A damage
   bucket per GPU; every hour λ ← λ · exp(η (observed rate − budget rate));
   the clock for the next kernel is looked up from a table keyed by
   (kernel class, coolant bin) at the current λ, then capped by the
   existing thermal governor. This is dual ascent; the spec must state its
   step size and show it settles on a seeded week of mixed load.

## Results (script, H100-SXM thermal constants, illustrative duty)

Kernels: compute-bound (load 40, compute 100 cycles, pipelined) and
memory-bound (load 100, compute 40). Coolant 35 °C unless stated.

| Kernel | Clock f | Die °C | Watts | Life (years) |
|---|---|---|---|---|
| compute | 0.8 | 58.5 | 392 | 163 |
| compute | 0.9 | 66.7 | 528 | 41.7 |
| compute | 1.0 | 77.1 | 701 | 5.0 (reference) |
| compute | 1.05 | 83.4 | 806 | 1.02 |
| compute | 1.1 | 90.5 | 925 | 0.16 |
| memory | 1.0 | 58.8 | 396 | 18.9 |
| memory | 0.4 (knee) | 46.8 | 197 | about 8,000 |

Acceleration factors behind the compute rows: at f = 1.1, EM 4.1, TDDB 94,
NBTI 17.8; at f = 0.9, EM 0.28, TDDB 0.008, NBTI 0.053. Note that f = 1.1
puts the die above the profile's 87 °C throttle, so the existing governor
would not hold it there; the row prices what the governor prevents.

Coolant at f = 1.0, compute: 25 °C → 11.3 years, 35 °C → 5.0, 45 °C → 2.2
(E_a,EM 0.85; with 0.7 or 1.0 eV the 25 °C figure moves to 10.7 or 11.8 and
the 45 °C figure to 2.4 or 2.1).

TDDB voltage exponent sensitivity (life at f = 0.9 / 1.05 / 1.1): γ = 20:
37.2 / 1.50 / 0.41; γ = 30: 40.4 / 1.27 / 0.28; γ = 40: 41.7 / 1.02 /
0.16; γ = 50: 42.2 / 0.77 / 0.07. The conclusion "boost is ruinous" holds
across the range; its size does not.

Policy, a mix of 60 % compute and 40 % memory-bound time, coolant 25 °C
for 40 % of the time, 35 °C for 40 %, 45 °C for 20 %, target 5 years:

- flat clock: f = 1.0114 everywhere, throughput 1.0069;
- equal marginal wear: compute kernels at 1.0373 (25 °C), 1.0177 (35 °C),
  0.9954 (45 °C); memory kernels at the 0.4 knee in every bin; throughput
  1.0127 (+0.58 %);
- at the flat policy's throughput (1.0069), the optimal policy reaches 6.70
  years instead of 5.0 (+34 %).

Target 7 years: flat 0.9994, throughput 0.9997; optimal 1.0060 (+0.63 %).

## Proposed design

`wearout.py` is pure (no IO, AST-checked like `thermal.py`), imports
`thermal.heat_watts` and `steady_die_temp`, and is reached only when
`Workload.wear` is true, so every existing golden digest is unchanged. The
Counters panel gains one line ("life at this run's rate: 5.0 years, EM
35 %, TDDB 25 %, NBTI 40 %") and the thermal strip a faint wear-rate trace
on a log axis. A new spec, `GPU/spec_33_silicon_wear.md`, carries the
lemmas, the theorem and the tables.

## Implementation steps

1. Read JEDEC JEP122 for the three model forms and its typical activation
   energies; find one published measurement each for Cu EM E_a and n, a
   thin-oxide TDDB voltage exponent and NBTI's time exponent; replace the
   estimates or cite them as ranges.
2. Write `GPU/spec_33_silicon_wear.md` with Lemma 1's induction, Lemma 2's
   bound, the theorem and the corollary, and re-compute every table with a
   seeded `tools/gpu_wear_tables.py` written independently of
   `wearout.py`.
3. Write `wearout.py` (mechanisms, AFs, ledger, planner) with closed-form
   tests: AF = 1 at R; Lemma 1's composition against a direct
   ΔV_th simulation; the knee corollary; the 5.0-year reference.
4. Add the model fields behind `wear = False`; wire the Counters line and
   the strip trace.
5. Pin the result tables as tests; run every GPU test and golden digest.

## Acceptance criteria

- With `wear` off, every GPU digest and test is unchanged.
- At the reference state the ledger reports 5.0 years and shares equal to
  the weights.
- Lemma 1 holds numerically: a three-interval NBTI simulation matches the
  Miner sum to 10⁻⁹ relative.
- The planner reproduces the pinned policy table (clocks to 10⁻³,
  throughput to 10⁻⁴) and puts every memory-bound state at its knee.
- Every wear constant shows as an estimate in the UI until cited.

## Effort estimate

XL, deep reasoning (roughly 400k to 700k tokens). The code is a few hundred
lines; the work is in getting three reliability models right, proving the
NBTI composition and the knee result, checking convexity numerically on
every profile, re-deriving every table independently, and finding real
sources for constants that vary widely across processes.

## Risks

- The constants vary by process node and foundry and are rarely
  published for a specific GPU. The twin must present lifetimes as
  relative ("a 10 % boost costs this fraction of life under these
  assumptions"), never as a prediction for a real H100.
- The twin's V ∝ f is crude; real V/f curves are flat at low clocks
  (a voltage floor), which would make the cheap end cheaper than modelled.
  If the profile gains a voltage floor, the knee result still holds and
  the tables move.
- NBTI recovery and EM's Blech short-length immunity are ignored, both in
  the conservative direction. Say so on the page.
- A reader may read "0.16 years" as "GPUs die in two months when
  boosted". The page must say the governor prevents that state and that
  real parts ship with guardbands sized for their boost tables.

## Status history

- 2026-12-08: Proposed (16:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing wearout.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
