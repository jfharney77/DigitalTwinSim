# spec_33 — What a clock costs in years: silicon wear-out (DCI-133)

Status: built 2026-12-10. Code: `backend/app/wearout.py` (pure; builds on
`thermal.py`'s heat model), `Workload.wear` → `Summary.thermal.wear`,
`POST /api/wear/plan`, the wear lines on the thermal strip (deep link
`#wear`). Tests: `backend/tests/test_wearout.py`. Independent
re-computation: `scripts/gpu_wear_tables.py` (bisection steady states, a
0.0001-step scan of the planner, linear-scale multiplier; about 6 s).

Lifetimes are relative: "a 10 % boost costs this share of life under these
assumptions", never a prediction for a real H100. Every wear constant is an
estimate inside a cited range or wholly an estimate (section 6).

## 1. The mechanisms

Acceleration factors against a reference state R: clock f = 1, voltage V = 1
(normalised; the twin takes V = f, as `thermal.py`'s f³ already does), and
T_R the steady die temperature of a compute-bound kernel at f = 1 at the
profile's own inlet (77.08 °C on H100-SXM at 35 °C). k = 8.617 × 10⁻⁵ eV/K,
temperatures in kelvin inside exponentials.

```
EM    AF = f^(2n) exp[(Ea/k)(1/T_R − 1/T)]        n = 2, Ea = 0.85 eV   (J ~ C V f, V ~ f)
TDDB  AF = V^γ    exp[(Ea/k)(1/T_R − 1/T)]        γ = 40, Ea = 0.6 eV
NBTI  ΔVth = K t^m, K = K0 V^β exp(−Ea/kT)        m = 1/6, β = 3.5, Ea = 0.12 eV
```

Combined by Miner's rule with weights w (each mechanism's share of the
reference damage: EM 0.35, TDDB 0.25, NBTI 0.40) and a design life L_D
(5 years at R):

```
d(f, T) = (1/L_D) Σ_m w_m AF_m(f, T)     per year; life at a constant state = 1/d
```

## 2. Lemma 1: a power law in time is a Miner sum with exponent 1/m

Piecewise-constant stress, K_i on Δt_i. The equivalent-time construction:
interval i starts from the time t_i* at stress K_i that gives the shift
already reached, `K_i t_i*^m = ΔV_{i−1}`, and ends at `ΔV_i = K_i (t_i* + Δt_i)^m`.
Claim: `ΔV_i = (Σ_{j≤i} K_j^(1/m) Δt_j)^m`. True for i = 1 (t_1* = 0).
If true for i − 1, then `t_i* = (ΔV_{i−1}/K_i)^(1/m) = K_i^(−1/m) Σ_{j<i} K_j^(1/m) Δt_j`,
so `ΔV_i = K_i (K_i^(−1/m) Σ_{j<i} K_j^(1/m) Δt_j + Δt_i)^m = (Σ_{j≤i} K_j^(1/m) Δt_j)^m`. ∎

Failure at ΔV_crit means `Σ K_i^(1/m) Δt_i = ΔV_crit^(1/m)`, i.e.
`Σ Δt_i / TTF_i = 1` with `TTF_i = (ΔV_crit/K_i)^(1/m)`. NBTI enters Miner's
rule like the others with `AF = (K/K_R)^(1/m)`: effective activation energy
Ea/m = 0.72 eV and voltage exponent β/m = 21. A shift that looks mild (V^3.5)
is harsh in lifetime. The lemma assumes no recovery; NBTI recovers partly
when stress is removed, so the model is conservative.
`test_lemma_1_nbti_composition_is_a_miner_sum` checks three-interval
compositions against the direct construction to 10⁻⁹.

## 3. Lemma 2: the die is quasi-static on a lifetime scale

The die's time constants are seconds (R_ds C_d = 2.4 s on H100); a mission is
years. Using the steady temperature per operating state instead of the
transient errs by at most `max|AF(T(t)) − AF(T_ss)| × (transient / state
length)`, under 10⁻⁴ for states of an hour or more. So the ledger integrates
the thermal run's per-second samples (exact for the run) and the planner uses
steady temperatures (exact to that bound).

## 4. The theorem: equal marginal wear per unit of throughput

The device spends share p_s of its time in state s (kernel × coolant), with
throughput g_s(f) = cycles(1)/cycles(f) (concave, non-decreasing) and damage
rate D_s(f) = d(f, T_ss,s(f)). Maximise `Σ p_s g_s(f_s)` subject to
`Σ p_s D_s(f_s) ≤ 1/L_target`, `f_floor ≤ f_s ≤ f_max`. The Lagrangian
separates by state, so for the multiplier λ each state runs at
`f_s = argmax [g_s − λ D_s]`; where interior, `g_s'(f_s) = λ D_s'(f_s)`: every
state pays the same wear per unit of throughput at the margin
(`test_equal_marginal_wear_holds_between_interior_states`: the three compute
states' g'/D' agree within 2 % and equal λ). If every D_s is convex and every
g_s concave the stationary point is the unique optimum.

**Convexity, checked rather than assumed.** On an 81-point grid on every
profile, D_s is convex for the compute-bound kernel. For the memory-bound
kernel it is not, at one point: the knee, where the lanes go from waiting on
loads to busy all the time and the heat's slope in f drops
(`nonconvexAt` in the planner's answer; `test_convexity_checked_on_every_profile`).
The planner does not rely on convexity: its per-state argmax is a global
41-point grid refined three times.

**Corollary (the knee).** A pipelined memory-bound kernel has `g_s(f) = 1`
for `f ≥ C/L` and less below. Any clock above the knee adds wear and no
throughput, so `f_s = max(C/L, f_floor)` for every λ > 0. Here C/L = 0.4.

## 5. Results (H100-SXM thermal constants, reproduced)

Kernels: compute-bound (load 40, compute 100 cycles, pipelined, no prologue)
and memory-bound (load 100, compute 40). Coolant 35 °C unless stated.

| Kernel | f | Die °C | Watts | Life (years) |
|---|---|---|---|---|
| compute | 0.8 | 58.5 | 392 | 163 |
| compute | 0.9 | 66.7 | 528 | 41.7 |
| compute | 1.0 | 77.1 | 701 | 5.0 (reference) |
| compute | 1.05 | 83.35 | 806 | 1.02 |
| compute | 1.1 | 90.5 | 925 | 0.156 |
| memory | 1.0 | 58.8 | 396 | 18.9 |
| memory | 0.4 (knee) | 46.8 | 197 | 7,989 |

At f = 1.1 the AFs are EM 4.1, TDDB 94, NBTI 17.8: a 10 % boost costs 97 % of
the modelled life, and the oxide's voltage term is most of it. That row
puts the die above H100's 87 °C limit, so the governor would not hold it
there: it prices what the governor prevents. Coolant at f = 1: 25 °C →
11.25 years, 35 → 5.0, 45 → 2.22.

Planner, 60 % compute and 40 % memory-bound time, coolant 25 °C for 40 % of
the time, 35 °C for 40 %, 45 °C for 20 %, target 5 years, f_max 1.1:

- flat clock 1.0114 everywhere, throughput 1.0069;
- equal marginal wear: compute at 1.0373 (25 °C), 1.0177 (35 °C), 0.9954
  (45 °C), memory at the 0.4 knee in every bin, throughput 1.0127 (+0.58 %);
- at the flat policy's throughput, 6.70 years instead of 5.0 (+34 %).

Target 7 years: flat 0.9994 (throughput 0.9997); equal marginal wear +0.63 %.
`gpu_wear_tables.py` prints every row above; its planner gives 1.0126 and
6.70 on its 0.0001-step scan.

## 6. Constants and sources (read 2026-12-10)

| Constant | Value | Status |
|---|---|---|
| Black's form, n | 2 | Wikipedia, Electromigration: "usually set to 2 according to Black"; Babu et al. (arXiv:2503.21165, 2025, §III-E): n 1–2 for Cu |
| EM Ea | 0.85 eV | inside 0.8–1.2 eV for Cu (Babu et al. §III-E) |
| TDDB model | V^γ power law | named among four models (Babu et al. §III-D) |
| TDDB γ, Ea | 40, 0.6 eV | estimates: no exponent was read from a source (one paper reporting 40–45 was behind a captcha and not read) |
| NBTI form, m | ΔVth = A t^n, n = 1/6 | Wikipedia, Negative-bias temperature instability (the power-law form; recovery partial); Babu et al. §III-B: n = 0.17 |
| NBTI β, Ea | 3.5, 0.12 eV | estimates |
| weights, L_D | 0.35/0.25/0.40, 5 years | estimates |

JEDEC JEP122 was not read (JEDEC asks for an account to download). Every
mechanism row carries `estimated: true` and the UI labels each "(estimate)".

## 7. Implementation notes (deviations from DCI-133)

- **ThermalSample gained no field.** The per-sample damage rates ride in
  `WearInfo.sampleRates`, aligned with `samples`, and `ThermalInfo.wear`
  leaves the wire when off, so every earlier thermal answer keeps its bytes.
- **The Counters line lives on the thermal strip**, beside the run it
  prices, with the faint log-scale wear trace drawn across the strip's plot.
- **`life_if_coolant` steps the run's own inlet by −10, 0, +10 K** (25, 35,
  45 °C on H100) so air-cooled profiles get the same three rows.
- **T_R uses the profile's own nominal inlet.** On H100 that is 35 °C, the
  spec's reference.
- **Convexity fails at the memory-bound knee** (section 4); the spec
  expected the numerical check to pass everywhere. The planner's answer
  lists the failing clocks rather than a single boolean.
- **The planner has no UI** beyond its route (`POST /api/wear/plan`, the
  spec's mix by default). The online dual-ascent form (spec section
  "online form") is documented in DCI-133 and not built, as the spec said.
