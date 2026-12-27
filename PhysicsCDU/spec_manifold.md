# PhysicsCDU: the rack manifold as a hydraulic network (DCI-068)

Until December 2026 the twin carried the rack's coolant as one stream: every
tray bank saw the loop flow divided evenly and the same cold-plate
resistance. This document is the network that replaces that assumption when
a scenario asks for it, the argument that it has one answer, the closed forms
that pin the solver, and what moved. Code: `backend/app/manifold.py` (pure),
`backend/app/engine.py` (the per-tick wiring). Tests:
`backend/tests/test_manifold.py`. An independent solver:
`scripts/cdu_manifold_tables.py`.

**Opt-in.** The manifold runs only when a scenario carries a `manifold`
object. Without one nothing in the engine changes, no new field is served,
and every golden digest is the digest from before.

## 1. The network

Banks `i = 0 … N−1` tap a vertical supply header and a vertical return
header at pitch `ℓ`. Flows `Q` in m³/s, pressures in Pa.

- **Branch** `i` (quick-disconnect pair, hoses, cold plates, an optional
  balancing orifice): `Δp_i = (K_b,i + K_o,i)·Q_i·|Q_i|`, with
  `K_b = Δp_b,design / q_d²` and `q_d` = 60 L/min (one 40 kW bank at a 10 K
  rise).
- **Header segment** between adjacent taps carrying `S`:
  `Δp = (f·ℓ/D + K_tee)·ρ/(2A²)·S·|S|`, `A = πD²/4`, Darcy `f` from Blasius
  `0.316·Re^−0.25` at the segment's own Reynolds number (held at its
  `Re = 4000` value below that, so the loss stays continuous and monotone),
  and a run-through tee loss `K_tee`. The engine reads ρ and the viscosity
  from Dow's 30 % propylene-glycol table at the supply temperature.
- **Direct return (U).** Supply in and return out at the bottom. Supply
  segment `j` (inlet to tap 0, then tap `j−1` to tap `j`) carries
  `S_j = Σ_{m≥j} Q_m`; the return mirrors it.
  `p_s,i = p_in − Σ_{j≤i} h(S_j)`, `p_r,i = p_out + Σ_{j≤i} h(S_j)`.
- **Reverse return (Z).** Return out at the top. Return segment `j` (tap
  `j` up to tap `j+1`, the last one to the outlet) carries
  `C_j = Σ_{m≤j} Q_m`; `p_r,i = p_out + Σ_{j≥i} h(C_j)`.
- **Branch equations** `p_s,i − p_r,i = K_i·Q_i·|Q_i|` for every `i`, plus one
  closure: flow control `Σ Q_i = Q_set` (the CDU's normal mode, and the
  engine's default); differential pressure `Δ = Δp_set`; or pump curves
  `Δ = s²H₀ − a(ΣQ/k)² − k_feed(ΣQ)²`.

Unknowns `Q_0 … Q_{N−1}` and `Δ = p_in − p_out`: `N + 1` equations, solved by
Newton–Raphson with an analytic Jacobian. With `A_i` the drive tap `i` loses
to the headers (supply loss to it plus return loss from it),

    ∂A_i/∂Q_m = Σ_{j ≤ min(i,m)} h'(S_j)  × 2                    (U)
              = Σ_{j ≤ min(i,m)} h'(S_j) + Σ_{j ≥ max(i,m)} h'(C_j)  (Z)

and the branch diagonal adds `2K_i|Q_i|`. The step is damped by
backtracking on the largest residual (the closure row scaled to pascals), and
the solve fails loudly (`ManifoldError`, a validation error on the page) if
that residual is not under 1 Pa after 50 iterations. It starts from the
equal split, or from the previous tick's flows.

## 2. One answer, and why Newton finds it

Write `H(S) = ∫₀^S h(σ) dσ` for a segment and `K_i|Q_i|³/3` for a branch.
Every `h` here is continuous and strictly increasing in `S` (Blasius makes the
friction part go as `|S|^1.75`, the tee as `S|S|`), so each `H` is convex and
each branch term strictly convex. The "content" of the network (Maxwell's
and Millar's name for it, for networks of monotone resistances)

    G(Q) = Σ_i K_i|Q_i|³/3 + Σ_segments H(S_seg(Q))

is therefore strictly convex on `Q`, because the segment flows are linear in
`Q` and a strictly convex term in every coordinate dominates. Under the flow
closure the solution minimises `G` on the plane `Σ Q_i = Q_set`; its
Lagrange condition is

    K_i Q_i|Q_i| + Σ_{segments on i's path} h(S) = λ    for every i,

which is the branch equation with `λ = Δ`, because a segment lies on branch
`i`'s path exactly when its flow includes `Q_i`. A strictly convex function
has one minimiser on a plane, so the split is unique. Under the
differential-pressure closure the same holds for `G(Q) − Δ·ΣQ` with no
constraint, and under the pump closure for `G(Q) + P(ΣQ)` with
`P' = −H_pumps + k_feed·Q|Q|` increasing (pump curves fall with flow). Newton
on the gradient of a strictly convex smooth function with a backtracking
line search converges from any start; `test_random_networks_converge_to_one_answer`
draws 40 random networks (N 1 to 24, D 10 to 90 mm, K over three decades,
either layout, either friction rule) and checks that the equal start and a
lopsided start reach the same flows, that the flow closure holds to 10⁻⁹,
and that the differential-pressure closure at the answer's Δ gives the
flows back.

## 3. Closed forms the tests pin

Let `q = Q_set/N` and the header-to-branch ratio

    ε = k_h · Σ_{m=1}^{N} m² / K_b = k_h · N(N+1)(2N+1)/6 / K_b,

one header's total loss at the equal split over a branch's. Linearised about
the equal split under flow control, `Q_i/q ≈ 1 − (A_i − Ā)/(2K_b q²)`.

- **Discrete coefficients**, exact sums of `A_i/(k_h q²)`: for `N = 6`,
  U `0.1923` (the top tap), Z `0.0879` (taps 3 and 4, the middle); for
  `N = 18`, U `0.2297`, Z `0.1138`. Continuum limits `ε/4` (U) and `ε/8` (Z),
  reached to 10⁻³ at `N = 2000`. All four reproduce the spec.
- **Linear range.** For `ε ≤ 0.06` the solver's deficit is the coefficient
  × ε to within 10 % (tested at N = 6 and 18, both layouts); the spec's row
  `ε = 0.055` gives `0.225 ε` and `0.113 ε`. Beyond it deficits grow slower
  than linearly: at `ε ≈ 8` the U deficit is `0.61`, about `0.07 ε`.
- **One fouled branch, `ε → 0`.** All branches share one Δ, so the others
  carry `N/(N − 1 + 1/√m)` of the mean and the fouled one `1/√m` of that.
  `N = 6, m = 4`: 1.091 and 0.545. The solver with a frictionless header
  reproduces both to 10⁻⁹.
- **Balancing orifices.** At the equal split the drives `A_i` are known, so
  `Δ* = max_i (A_i + K_b,i q²)` and `K_o,i = (Δ* − A_i)/q² − K_b,i` give every
  branch exactly `q`; the tap with the least slack (the far one in U) gets
  none. *The spec printed `K_o,i = (Δ* + A_i − K_b q²)/q²` with
  `Δ* = K_b q² − min_i A_i`: its signs are reversed, and with them the far
  bank would get the largest orifice. The tests use the derivation above,
  which reproduces the spec's own numbers (70.6 → 77.6 kPa; largest orifice
  0.47 × the branch resistance, at the bottom tray).*
- **Parallel pumps from curves.** Identical pumps `H = H₀ − a(Q/k)²` on a
  closed loop `H = bQ²` meet at `Q(k) = √(H₀/(b + a/k²))`, so
  `Q(k)/Q(1) = √((1 + r)/(1 + r/k²))`, `r = a/b`. The twin's fitted
  `k^0.65` equals this at `k = 2` when `r = 3.80`; then `Q(3)/Q(1) = 1.837`
  where the power law says `2.042`: the fitted rule over-promises a third
  pump by about 11 %. Speed enters by affinity (`H₀ → s²H₀`), and shaft
  power at a fixed system curve goes as `s³`, which keeps the README's
  speed-cubed claim. With the twin's own network (Blasius headers, not
  exactly quadratic) two pumps come within 1 % of `2^0.65`.

## 4. The worked tables, recomputed

Spec fluid: ρ 1030 kg/m³, c_p 3900 J/(kg·K), ν 2.0×10⁻⁶ m²/s, 10 K design
rise, flow control, `K_tee = 0.3`, Blasius evaluated once at the
mid-header flow (half the total). Both solvers, Newton
(`manifold.solve`) and bisection-around-fixed-point
(`scripts/cdu_manifold_tables.py`), agree to 10⁻⁶ and reproduce every figure
the spec printed to its last digit.

**CDU scale**: N = 6 banks of 40 kW, 59.7 L/min each, taps 0.30 m apart.

| Branch Δp | Header D | ε | U: Q_min/q, far-bank rise | Z: Q_min/q | Hydraulic power (U) |
|---|---|---|---|---|---|
| 20 kPa | 50 mm | 0.263 | 0.953, 10.49 K | 0.977 | 169 W |
| 20 kPa | 65 mm | 0.087 | 0.984, 10.17 K | 0.992 | 136 W |
| 20 kPa | 80 mm | 0.036 | 0.993, 10.07 K | 0.997 | 126 W |
| 50 kPa | 50 mm | 0.105 | 0.980, 10.20 K | 0.991 | 349 W |
| 50 kPa | 65 mm | 0.035 | 0.993, 10.07 K | 0.997 | 315 W |
| 50 kPa | 80 mm | 0.015 | 0.997, 10.03 K | 0.999 | 306 W |

Fouled bank 3 of 6 (index 2), reverse return, 65 mm, 50 kPa: ×4 gives
`Q/q = 0.544` (others 1.091 on average, 62.2 kPa, that bank's rise 18.4 K);
×9, a half-mated quick-disconnect, 0.374 and 26.7 K.

**Tray scale**: N = 18 trays of 6 kW, 8.96 L/min each, 2U pitch, 50 kPa.

| Header D | U: Q_min/q | Z: Q_min/q | Total Δp (U) |
|---|---|---|---|
| 50 mm | 0.990 | 0.995 | 53.4 kPa |
| 40 mm | 0.976 | 0.988 | 58.3 kPa |
| 32 mm | 0.942 | 0.969 | 70.6 kPa |
| 25 mm | 0.859 | 0.917 | 104.5 kPa |

Low-pressure-drop plates (10 kPa) on 32 mm: U 0.778, Z 0.856, 77 W against
190 W at 50 kPa.

## 5. In the engine

Per tick, when the scenario carries a manifold:

1. `K_b,i` from the branch design drop × the bank's fouling factor
   (`set-branch-fouling`, index = bank, value = multiplier) plus its orifice;
   the headers from the scenario's diameter, pitch and `K_tee` and the
   coolant at the supply temperature.
2. The total flow: the CDU's flow law (`closure: "flow"`, the default, so
   the total is exactly today's) or speed-controlled pumps on their curves
   (`closure: "curve"`: the setpoint if the full-speed curve reaches it,
   else the intersection). The curve is calibrated once on the default
   manifold with six clean banks at 32 °C: one pump alone gives
   `pump_single_flow_lpm` (210 L/min) and `r = 3.80`.
3. The split, warm-started from the previous tick. A tripped bank stays in
   the network (its quick-disconnects are still mated) with no heat.
4. Per bank: outlet `T_s + q_bank/(c_s·share)`, silicon
   `T_s + q_bank/(2c_s·share) + q_bank·R_th(share·Q·N)`, each lagged with the
   chip time constant. The IRC follows the hottest bank; each bank's trip
   timer follows its own silicon.
5. The mixed return `Σ Q_i T_out,i / Σ Q_i` equals `T_s + Q_IT/c_s`, which
   the exchanger already uses; `test_the_mixed_return_conserves_energy_every_tick`
   and the property tests check it on every tick.

New fields (served only with a manifold): `bankFlowLpm`, `bankOutletC`,
`bankChipC`, `manifoldDpKpa`, `manifoldHydraulicW` (Δ × Q), `manifoldEpsilon`,
`worstBank` (least flow), `hottestBank`, `flowSpreadPct`. `pumpPowerKw` keeps
its speed-cubed form.

**The reduction, and where it stops.** With equal branches and a
frictionless header (`headerScale: 0`), every guided scenario that has no
trip reproduces the one-stream trace field for field
(`test_a_frictionless_header_reduces_to_the_one_stream_engine`). After a bank
trips they differ, and the network is the more accurate of the two: the
tripped bank's branch still takes `1/N` of the flow, so each surviving bank
carries less than `Q/N_online` and its own coolant rise is larger than the
mixed loop rise the one-stream model puts under every chip. In
`warm-water-panic` the cascade therefore runs differently with the manifold
on. Which model the cascade lesson should be told on is a decision for the
owner; the default is unchanged.

## 6. What it shows on the twin's own rack

Estimated constants (`/api/manifold`, each with its source): 47 mm headers
(OCP's ORv3 blind-mate manifold drawing gives a 50.8 mm tube width; the wall
is assumed), 50 kPa per branch at 60 L/min (inside OCP's 48 to 117 kPa
QD-to-QD figures and consistent with Stäubli's UQD08 Cv of 3.65), 0.30 m tap
pitch, `K_tee` 0.3, 60 kPa inside the CDU.

- **Maldistribution is small on these estimates.** Six banks at 340 L/min,
  ε ≈ 0.14: direct return spreads the flow 7.8 % and the top bank runs
  0.9 K warmer than the bottom one; reverse return spreads it 2.6 %.
- **The half-mated quick-disconnect** (guided `half-mated-qd`): ×9 on bank
  3 on 40 °C water. Its flow falls from 57 to 21 L/min, the others rise
  about 12 %, its silicon climbs to the 85 °C target, and because the IRC
  caps every bank alike the whole rack is held at 93.8 % (225 against
  240 kW) for one coupling.
- **Why reverse return** (guided `why-reverse-return`): 10 kPa plates on
  32 mm headers make ε ≈ 3.5. Direct return gives the bottom bank 98 L/min
  and the top 36 (silicon 52.3 against 64.1 °C, spread 110 %); reverse
  return moves the starved banks to the middle at 61.05 °C and halves the
  spread for 6 kPa more.

## 7. What it leaves out

- Friction only. Real supply headers recover pressure as the flow slows
  past each tee, which can reverse which end starves; a momentum term
  `±ρ(v²_out − v²_in)/2` per tee is the documented extension.
- Quick-disconnect and plate drops vary widely by vendor and none is
  published for the C7000 or PowerRack; the lessons rest on ε, which the
  page shows beside every reading.
- Gravity (the loop is closed, so static head cancels), compressibility,
  transients in the split (it is solved quasi-statically each second), and
  heat picked up in the headers.
