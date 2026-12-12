# Where recirculation comes from: a contained-aisle balance (DCI-078)

The fixed-mode twin takes recirculation as a dial. Aisle mode
(`Environment.recirculation_mode = "aisle"`) derives it from a pressure and
flow balance of one contained cold aisle. The balance is `twinkit/aisle.py`;
how the R760 engine uses it is in `MODEL.md`. This file holds the derivation
and the proofs. It is a lumped single-pressure model of an aisle, not CFD.

## 1. Geometry and unknowns

One contained cold aisle feeds a row of identical servers. All flows are
volumetric, in m³/s, at air density ρ and specific heat c_p.

- `Q_c`: supply air the cooling units push into the aisle. Given.
- `Q_s`: air the servers pull through themselves. Unknown.
- `Q_l`: net flow through the containment's gaps, positive outward (bypass)
  and negative inward (recirculation). Unknown.
- `p`: aisle static pressure relative to the hot side, Pa. Unknown.

Mass balance: `Q_c = Q_s + Q_l`.

## 2. The three flow laws

**Server fans against the aisle.** The row's fans act as one fan at speed ω,
with ω = 1 the speed that moves `Q_nom` at `p = 0`. By the fan laws the
shut-off pressure is `a ω²`. The servers' internal resistance plus the fan's
own droop is `b Q²`. A positive aisle pressure helps push air through the
servers, so

    a ω² + p = b Q_s²,   b = a / Q_nom²
    Q_s(p, ω) = Q_nom · √(ω² + p/a)   for p ≥ −a ω²,   0 below (stalled).

**Leakage.** The gaps (door seals, missing blanking panels, cable cut-outs,
the gap over the racks) are one equivalent orifice of area `A` and discharge
coefficient `C_d`:

    Q_l(p) = sign(p) · C_d A √(2|p|/ρ).

**Supply.** `Q_c` is a flow source, the way a cooling unit under supply-flow
control behaves. A later step could put the cooling units on their own fan
curve.

## 3. The aisle pressure exists and is unique

Let `f(p) = Q_s(p, ω) + Q_l(p) − Q_c` on `D = [−a ω², ∞)`.

*Claim.* For `Q_c > 0`, `ω ≥ 0`, `A ≥ 0`, `a, Q_nom, ρ, C_d > 0`, `f` has
exactly one root in `D`.

*Proof.* `Q_s` is continuous and nondecreasing on `D` (a square root of an
increasing affine function, and strictly increasing on the interior). `Q_l`
is continuous and nondecreasing on ℝ, strictly increasing when `A > 0`. So
`f` is continuous. When `A > 0`, `Q_l` is strictly increasing; when `A = 0`,
`Q_s` is strictly increasing on the interior of `D` and `f(−a ω²) = −Q_c < 0`,
so `f` is strictly increasing wherever it can be zero. In both cases `f` is
strictly increasing on the set where it is not below zero, so it has at most
one root.

At the stall point, `Q_s = 0` and `Q_l(−a ω²) ≤ 0`, so
`f(−a ω²) ≤ −Q_c < 0`. At `p_hi = b Q_c²`, `Q_s = Q_nom √(ω² + Q_c²/Q_nom²) ≥ Q_c`
and `Q_l ≥ 0`, so `f(p_hi) ≥ 0`. By the intermediate value theorem a root
lies in `[−a ω², b Q_c²]`. ∎

*Solving it.* `Q_l` has an infinite slope at `p = 0`, so a bisection on `p`
to 10⁻⁹ Pa still leaves a flow residual near 10⁻⁷ m³/s when the root is
there. The solver bisects instead on the signed root pressure
`u = sign(p) √(|p|/a)`, in which `p = a u|u|`,

    Q_l = C_d A √(2a/ρ) · u          (linear in u)
    Q_s = Q_nom √(ω² + u|u|),

on `[−ω, Q_c/Q_nom]`, until the midpoint can no longer move. The map from `u`
to `p` is strictly increasing, so the root in `u` is the root in `p`. Every
square root is of a dimensionless number or of `a/ρ` (m²/s²), so the code runs
unchanged on the units algebra's quantities. The test draws 10,000 random
parameter sets and finds the residual `|f(p)|` below 10⁻⁹ m³/s in every one.

## 4. Inlet and exhaust temperatures

Let `P` be the row's heat carried by the server air (W) and `T_s` the supply
temperature.

- **`p ≥ 0`.** No hot air enters. The inlet is `T_s`. `Q_l ≥ 0` is bypass air,
  cold air the cooling units paid for that returns to them unused.
- **`p < 0`.** `Q_r = −Q_l > 0` of exhaust enters. The servers' intake is `Q_c`
  at `T_s` plus `Q_r` at the exhaust temperature `T_out`. With `r = Q_r/Q_s`
  and `T_out = T_in + P/(ρ c_p Q_s)`:

      T_in = (1 − r) T_s + r T_out
      ⇒ (1 − r)(T_in − T_s) = r · P/(ρ c_p Q_s).

  Mass balance gives `1 − r = Q_c/Q_s`, so

      ΔT_in = T_in − T_s = (P/ρ c_p) · (1/Q_c − 1/Q_s)
      T_out = T_s + P/(ρ c_p Q_c).

  *Energy check.* The cooling units take back `Q_c` at `T_out` and remove
  `ρ c_p Q_c (T_out − T_s) = P`. The exhaust temperature depends only on the
  supply; the servers' flow only moves heat around the loop.

`recirc_pct = 100 · r` is the figure the fixed-mode dial stands for.

## 5. The fan loop

### 5.1 The row model with a static controller (`twinkit.aisle`)

Server firmware raises fan speed as inlet temperature rises. With a
nondecreasing, bounded controller map `ω = c(T_in)`, the operating points
are the fixed points of `Φ(ω) = c(T_in(ω))` on `[ω_min, ω_max]`.

*Monotonicity.* At the root of §3, implicit differentiation of
`f(p(ω), ω) = 0` gives `dp/dω = −(∂f/∂ω)/(∂f/∂p)`. Both partials are
positive in the interior (`∂Q_s/∂ω = Q_nom ω / √(ω² + p/a) > 0`), so
`dp/dω < 0`. Then `Q_s = Q_c − Q_l(p)` is nondecreasing in ω, because `Q_l`
is nondecreasing in `p` and `p` falls. For `p < 0`, `ΔT_in` is increasing in
`Q_s`; for `p ≥ 0` it is 0. Where `p` crosses 0 both branches give `T_s`.
So `T_in(ω)` is continuous and nondecreasing, and `Φ` is a continuous,
nondecreasing map of the complete lattice `[ω_min, ω_max]` into itself.

*Least operating point.* By Tarski's fixed-point theorem `Φ` has a least and
a greatest fixed point. From `ω₀ = ω_min`, `ω₁ = Φ(ω₀) ≥ ω₀`, and by
induction with monotonicity `ω_{k+1} = Φ(ω_k) ≥ ω_k`. The sequence is
nondecreasing and bounded by `ω_max`, so it converges; by continuity its
limit `ω*` satisfies `Φ(ω*) = ω*`. Any fixed point `ω'` has `ω' ≥ ω₀`, so
`ω' = Φ(ω') ≥ Φ(ω_k) = ω_{k+1}` for all k, so `ω' ≥ ω*`: the limit is the
least fixed point. `least_operating_point` runs this iteration (stop at
|Δω| < 10⁻⁶, cap 200). `operating_points` scans a 0.0005 grid for sign
changes of `Φ(ω) − ω` and refines each by bisection.

*Why the loop hurts.* In the starved branch `dΔT_in/dQ_s = P/(ρ c_p Q_s²) > 0`:
every extra cubic metre the fans pull is exhaust. Fan power goes with ω³.
`T_in < T_s + P/(ρ c_p Q_c)` for every finite `Q_s`, so the loop cannot run
away in temperature; it runs away in watts, up to `ω_max`.

### 5.2 The R760 engine's controller

The R760's controller does not read the inlet. It adds `k_p × (T_die − T_target)`
to the fan speed every second, clamped to `[floor, 100%]`: an integrating
controller on die temperature. Its resting points for fixed settings are
therefore not the fixed points of a map `c(T_in)` but the speeds where the
steady error `g(ω) = T_die,ss(ω) − T_target` is zero, plus the clamps. A
resting point is stable when a small push decays: an interior zero where `g`
falls through zero as ω rises, the floor when `g(floor) ≤ 0`, and 100% when
`g(100%) > 0`. `engine.aisle_stable_speeds` evaluates `g` with the engine's
own zone equations, every watt released, the aisle solved at each speed, on a
0.25% rpm grid. `g` need not be monotone: more flow cools the heatsink until
its resistance stops improving at the reference airflow
(`heatsink_ref_cfm`), while in a starved aisle more flow always warms the
inlet. When there are two stable resting points the trace reports
`aisle_bistable`. It appears for 9 of 1,440 settings scanned (four presets,
five workloads, six supply ratios, six leak areas, two supply temperatures),
all with the second point pinned at 100%; it does not appear in the
`starved-aisle` guided scenario.

## 6. The worked table, recomputed

The spec's table, with its illustrative constants: a row of 100 kW,
`T_s` = 22 °C, ρ = 1.18 kg/m³, c_p = 1006 J/(kg·K), design rise 15 K
(`Q_nom` = 5.616 m³/s), `a` = 100 Pa (`b` = 3.171 Pa·s²/m⁶), `C_d` = 0.61,
controller `c(T) = clamp(1 + 0.08 · max(0, T − 25 °C), 0.6, 1.8)`.

It was recomputed by the script below, written for this check: it bisects on
the server flow `Q_s` rather than on the pressure, and shares no code with
`twinkit/aisle.py`. `twinkit/aisle.py` then reproduced it to the printed
precision (`twinkit/tests/test_aisle.py`).

| Leak area A | Supply Q_c (m³/s) | ω | p (Pa) | Q_s | Q_l | r | T_in (°C) | fan power vs ω = 1 |
|---|---|---|---|---|---|---|---|---|
| 0.25 m² | 6.0 | 1.000 | +2.50 | 5.69 | +0.31 | 0 % | 22.0 | 1.00 |
| 0.25 m² | 5.2 | 1.000 | −2.85 | 5.54 | −0.34 | 6.1 % | 23.0 | 1.00 |
| 0.25 m² | 4.4 | 1.000 | −15.16 | 5.17 | −0.77 | 14.9 % | 24.9 | 1.00 |
| 0.5 m² | 4.8 | 1.000 | −3.31 | 5.52 | −0.72 | 13.1 % | 24.3 | 1.00 |
| 0.5 m² | 4.4 | **1.226** | **−23.50** | 6.33 | −1.93 | 30.4 % | 27.8 | **1.84** |
| 1.0 m² | 4.8 | 1.000 | −0.99 | 5.59 | −0.79 | 14.1 % | 24.5 | 1.00 |
| 1.0 m² | 4.4 | 1.395 | **−15.43** | 7.52 | −3.12 | 41.5 % | 29.9 | 2.72 |

Bold cells differ from the spec's printed table in the last digit: the spec
printed ω 1.227, p −23.53 Pa and 1.85 on the fifth row and p −15.44 Pa on the
last. Two independent solutions agree on the values above (unrounded:
ω 1.22615, p −23.5027 Pa; p −15.4345 Pa). With `b` rounded to 3.171 the fifth
row's pressure moves only to −23.49, so the spec's rounding of `b` does not
explain it either. Every row has exactly one fixed point on the grid.

The spec's two side readings hold: at ω = 1 the leaky row (1.0 m², 4.4 m³/s)
sits at 20.8 % recirculation and 26.0 °C, and the closed form on the last
row is 84.24 K·m³/s × (1/4.4 − 1/7.52) = 7.94 K.

```python
import math
rho, cp, P, Ts, rise, a, Cd = 1.18, 1006.0, 100e3, 22.0, 15.0, 100.0, 0.61
Qn = P / (rho * cp * rise); b = a / Qn**2
def state(A, Qc, w):
    def g(Qs):                      # mass balance written in Q_s
        p = b * Qs * Qs - a * w * w
        return Qs + math.copysign(Cd * A * math.sqrt(2 * abs(p) / rho), p) - Qc
    lo, hi = 0.0, 100.0
    for _ in range(300):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if g(m) > 0 else (m, hi)
    Qs = (lo + hi) / 2; p = b * Qs * Qs - a * w * w; Ql = Qc - Qs
    Tin = Ts + P / (rho * cp) * (1 / Qc - 1 / Qs) if Ql < 0 else Ts
    return p, Qs, Ql, Tin
ctrl = lambda T: min(1.8, max(0.6, 1 + 0.08 * max(0, T - 25)))
for A, Qc in [(0.25, 6.0), (0.25, 5.2), (0.25, 4.4), (0.5, 4.8),
              (0.5, 4.4), (1.0, 4.8), (1.0, 4.4)]:
    w = 0.6
    for _ in range(500):
        w = ctrl(state(A, Qc, w)[3])
    print(A, Qc, w, *state(A, Qc, w), w**3)
```

## 7. What it does not model

Vertical stratification (top-of-rack servers recirculate more), uneven racks,
the cooling units' own fan curves and their static-pressure limit (a flow
source can hold any pressure; a real unit under supply-pressure control would
not push 40 Pa into a sealed, oversupplied aisle), raised-floor tile
distribution, open aisles with no containment, hot-aisle containment, PSU
airflow (outside the server's front-to-back path, as in the rest of the
engine), and the delay of air crossing the aisle. Each is a follow-up, not a
silent omission.
