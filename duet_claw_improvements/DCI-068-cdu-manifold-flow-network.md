# DCI-068 Flow through the rack manifold in PhysicsCDU: pump curves meet a network of cold plates, and the bank at the far end gets less

- **Category:** Intelligence
- **Tag:** **Deep reasoning**
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens: the derivations
  below must be re-checked, the solver proved convergent on every preset,
  the constants sourced, and the CDU lessons re-derived on the new model)
- **Added:** 2026-12-06

## Summary

PhysicsCDU treats the rack's coolant as one stream: every tray bank sees the
same flow and the same cold-plate resistance, and parallel pumps add flow by
a fitted power law, `Q(k) = Q₁·k^0.65`. Real loops are networks. Coolant
leaves the CDU into a supply manifold, splits into the banks through
quick-disconnects and cold plates, and recombines in a return manifold. How
evenly it splits depends on one ratio, the manifold's friction against the
branches', and on the plumbing pattern: **direct return** (supply and return
at the same end) starves the far bank; **reverse return** (supply in at the
bottom, return out at the top) halves the shortfall and moves it to the
middle. A partly-clogged cold plate loses flow as the square root of its
resistance rise while its neighbours gain. Balancing orifices can equalise
the split, and they cost pump head that the model can price. This item
replaces the one-stream assumption with a solved hydraulic network and a
pump-curve intersection, derives the `k^0.65` rule from pump physics (and
shows where it breaks), and makes "which bank is hottest, and why" an output.

## Motivation

The CDU twin's flagship lessons are about loop flow: a lost pump, a fouled
exchanger, a starved facility branch. All of them are told with a flow
number that is the same everywhere in the rack. Three things a liquid-cooling
engineer worries about first are therefore invisible: maldistribution across
the manifold, the single bank behind a half-mated quick-disconnect or a
fouled plate, and the trade between low-pressure-drop cold plates (cheap pump
power) and even flow (needs branch resistance to dominate). These are the
problems the IRC's per-bank telemetry exists to catch, and they decide which
bank throttles first. The model below is small (a few unknowns per bank),
deterministic, and has closed-form limits that tests can pin.

## Current state

- `PhysicsCDU/backend/app/engine.py` (`add-ai-factory-twins`, `8a5be8a`):
  `MAX_BANKS = 6`; `pump_flow_lpm(pumps_alive, setpoint)` returns one loop
  flow from `Q_max(k) = pump_single_flow_lpm · k^pump_parallel_exponent`
  (0.65, flagged as an estimate in `constants.py`); `chip_resistance(flow)`
  computes one cold-plate resistance from the loop flow, used for every bank
  (line ~345). Per-bank heat comes from `bank_heat_kw(util, cap)`.
- `PhysicsCDU/backend/app/hx.py` (DCI-018, built): effectiveness-NTU
  exchanger with flow-dependent conductance and fouling.
- `PhysicsCDU/README.md` lists pump hydraulics as "parallel pumps add flow
  like k^0.65; power goes with speed³". No manifold, branch or valve model
  exists on either branch (searched: manifold, maldistribution, Hardy Cross,
  reverse return, balancing valve).

## Proposed design

### 1. The network

Banks `i = 0 … N−1` tap a vertical supply header and a vertical return header
at pitch `ℓ`. Flows are volumetric `Q` (m³/s); pressures `p` (Pa).

- **Branch** `i` (quick-disconnect pair, hoses, cold plates, optional
  balancing orifice): `Δp_i = (K_b,i + K_o,i)·Q_i²`. `K_b` is set from a
  design pressure drop at design flow, `K_b = Δp_b,design / q_d²`.
- **Header segment** between adjacent taps carrying flow `S`:
  `Δp = k_h·S²` with `k_h = (f·ℓ/D + K_tee) · ρ / (2A²)`, `A = πD²/4`,
  Darcy friction `f` from Blasius `0.316·Re^−0.25` (turbulent, smooth) or
  Swamee–Jain for rough pipe, evaluated at the segment's own Reynolds number
  in the full solver (`Re = vD/ν`), and a run-through tee loss `K_tee`.
- **Direct return (U):** supply enters at the bottom, return leaves at the
  bottom. Supply segment `j` carries `S_j = Σ_{i≥j} Q_i`; so does return
  segment `j`, flowing back down.
  `p_s,i = p_in − Σ_{j≤i} k_h S_j²`, `p_r,i = p_out + Σ_{j≤i} k_h S_j²`.
- **Reverse return (Z):** return leaves at the top. Return segment above tap
  `j` carries `C_j = Σ_{k≤j} Q_k`;
  `p_r,i = p_out + Σ_{j≥i} k_h C_j²`.
- **Branch equations:** `p_s,i − p_r,i = (K_b,i + K_o,i)·Q_i·|Q_i|` for every
  `i`, plus one closure:
  - flow control: `Σ Q_i = Q_set` (the CDU's normal mode), or
  - differential-pressure control: `p_in − p_out = Δp_set`, or
  - pump curve: `p_in − p_out = H_pumps(Σ Q_i) − k_feed (Σ Q_i)²`.

Unknowns `Q_0 … Q_{N−1}` and `Δ = p_in − p_out`: `N + 1` equations. Solve by
Newton–Raphson with an analytic Jacobian (the residuals are sums of
quadratics in cumulative flows, so the Jacobian is lower/upper triangular
plus the branch diagonal plus the closure row). Start from the equal split.
For `N ≤ 64` this is microseconds per tick.

**Convergence.** With all `K > 0` and a monotone closure, the system is the
stationarity condition of the strictly convex "content" function
`G(Q) = Σ_i (K_i/3)|Q_i|³ + Σ_segments (k_h/3)|S|³ − Δ·Σ Q_i` restricted to
the closure, so the solution is unique and damped Newton (backtracking on
`‖F‖`) converges globally. The spec requires writing this argument out
(Maxwell/Millar content for networks of monotone resistances) and a property
test over random `K`, `k_h`, `N`.

### 2. Closed forms the tests pin

Let `q = Q_set/N` and define the **header-to-branch ratio**

    ε = (one header's total loss at equal split) / (branch loss)
      = k_h · q² · Σ_{m=1}^{N} m²  /  (K_b · q²)
      = k_h · N(N+1)(2N+1)/6 / K_b.

Linearise about the equal split: `Q_i ≈ q·(1 + (Δp_i − mean Δp)/(2K_b q²))`.

- **U, continuum limit.** Cumulative supply loss to height `x ∈ [0,1]` is
  `N³k_h q²·(1 − (1−x)³)/3`, the same on the return. Available drive is
  `Δ − 2N³k_h q²(1 − (1−x)³)/3`; its mean over `x` is `Δ − 2N³k_h q²/4`,
  its minimum (far end) `Δ − 2N³k_h q²/3`. Far-bank deficit
  `1 − Q_min/q ≈ (2N³k_h q²)(1/3 − 1/4)/(2K_b q²) = ε/4`.
- **Z, continuum limit.** Supply loss `a(x) = (1 − (1−x)³)/3`, return loss
  to the top `b(x) = (1 − x³)/3` (both × `N³k_h q²`). `a + b` is largest at
  `x = ½` (7/12) and averages ½, so the worst bank is in the **middle** and
  `1 − Q_min/q ≈ ε·(3/2)·(7/12 − 1/2) = ε/8`.
- **Discrete coefficients** (exact sums, used in tests): for `N = 6`,
  U 0.1923 and Z 0.0879; for `N = 18`, U 0.2297 and Z 0.1138 (approaching
  ¼ and ⅛).
- **One fouled branch.** If branch `c`'s resistance rises by `m×` under flow
  control and `ε → 0`, all branches share one `Δ`, so
  the others get `Q_o/q = N/(N − 1 + 1/√m)` and the fouled branch
  `Q_c/q = (Q_o/q)/√m`. For `N = 6, m = 4`: others `1.091`, `Q_c/q = 0.545`,
  which the full solver reproduces (table below: 1.091 and 0.544).
- **Balancing orifices.** At the equal split the header flows are known, so
  the drive available at each tap, `A_i`, is known in closed form. Setting
  `K_o,i = (Δ* + A_i − K_b q²)/q²` with `Δ* = K_b q² − min_i A_i` equalises
  every branch exactly; the far bank gets no orifice, and the pump must
  supply `Δ*`, which exceeds the unbalanced `Δ` by about the U-type spread.
- **Parallel pumps from curves.** Identical pumps `H = H₀ − a(Q/k)²` on a
  closed-loop system curve `H = bQ²` (no static head) meet at
  `Q(k) = √(H₀/(b + a/k²))`, so `Q(k)/Q(1) = √((1 + r)/(1 + r/k²))` with
  `r = a/b`. The twin's `k^0.65` matches this at `k = 2` exactly when
  `r = 3.80` (`2^0.65 = 1.569`). The same pump gives `Q(3)/Q(1) = 1.837`
  where the power law says `2.042`: the fitted rule over-promises an 11 %
  flow gain from a third pump. Pump speed `s` enters by affinity,
  `H₀ → s²H₀`, and shaft power `∝ s³` at fixed system curve, which keeps the
  README's speed-cubed claim.

### 3. Worked tables (computed while writing this spec)

Coolant PG25, `ρ = 1030 kg/m³`, `c_p = 3900 J/(kg·K)`, `ν = 2.0×10⁻⁶ m²/s`
(illustrative; replace with the twin's constants), design rise 10 K, flow
control at the design total, `K_tee = 0.3`, Blasius friction at mid-header
flow.

**CDU scale:** `N = 6` banks of 40 kW (the twin's `bank_heat_kw` at full
load), 59.7 L/min each, 358 L/min total, taps 0.30 m apart.

| Branch Δp at design | Header D | ε | U: Q_min/q, far-bank rise | Z: Q_min/q | Hydraulic power (U) |
|---|---|---|---|---|---|
| 20 kPa | 50 mm | 0.263 | 0.953, 10.49 K | 0.977 | 169 W |
| 20 kPa | 65 mm | 0.087 | 0.984, 10.17 K | 0.992 | 136 W |
| 20 kPa | 80 mm | 0.036 | 0.993, 10.07 K | 0.997 | 126 W |
| 50 kPa | 50 mm | 0.105 | 0.980, 10.20 K | 0.991 | 349 W |
| 50 kPa | 65 mm | 0.035 | 0.993, 10.07 K | 0.997 | 315 W |
| 50 kPa | 80 mm | 0.015 | 0.997, 10.03 K | 0.999 | 306 W |

Fouled bank 2 (of 6) under flow control, 65 mm header, reverse return,
50 kPa branches: resistance ×4 gives `Q₂/q = 0.544` (others 1.091, total
Δp 62 kPa, bank 2's coolant rise 18.4 K); ×9 (a half-mated quick-disconnect)
gives 0.374 and 26.7 K.

**Tray scale:** `N = 18` trays of 6 kW, 8.96 L/min each, 161 L/min total,
2U pitch, 50 kPa branches.

| Header D | U: Q_min/q (far tray) | Z: Q_min/q (middle) | Total Δp (U) |
|---|---|---|---|
| 50 mm | 0.990 | 0.995 | 53.4 kPa |
| 40 mm | 0.976 | 0.988 | 58.3 kPa |
| 32 mm | 0.942 | 0.969 | 70.6 kPa |
| 25 mm | 0.859 | 0.917 | 104.5 kPa |

Low-pressure-drop plates (10 kPa) on a 32 mm header: U 0.778, Z 0.856,
hydraulic power 77 W versus 190 W at 50 kPa: the pump saving is bought with
a 22 % flow shortfall at the far tray. Balancing a U-type 32 mm header with
orifices raises the required Δp from 70.6 to 77.6 kPa (+10 % pump power)
for a perfectly even split; the largest orifice is 0.47 × the branch
resistance, at the bottom tray.

Linear-theory check: for `ε = 0.055` (N = 18, 100 kPa, 40 mm) the solver's
U deficit is `0.225 ε` and Z `0.113 ε`, against discrete coefficients
0.230 and 0.114. Deficits grow slower than linearly at large `ε`
(at `ε = 3.85`, U deficit 0.426 = 0.111 ε).

### 4. Data model

```python
class Manifold(CamelModel):
    layout: Literal["direct", "reverse"] = "reverse"
    header_d_mm: float            # sourced or estimated, flagged
    tap_pitch_m: float
    k_tee: float                  # estimated
class Branch(CamelModel):
    design_dp_kpa: float          # QD + plate at design flow (estimate, flagged)
    fouling_factor: float = 1.0   # multiplies K_b; events can raise it
    orifice_k: float = 0.0        # balancing, computed or user-set
class PumpCurve(CamelModel):
    shutoff_head_kpa: float       # H0 at full speed
    droop_kpa_per_lpm2: float     # a
    closure: Literal["flow", "dp", "curve"] = "flow"
```

`SimState` gains `bank_flow_lpm: list[float]`, `bank_supply_c` and
`bank_outlet_c: list[float]`, `manifold_dp_kpa`, `worst_bank: int`,
`flow_spread_pct = 100·(max − min)/mean`. `chip_resistance` is evaluated per
bank from that bank's flow, so the hottest silicon is an output of the
split.

### 5. Algorithm per tick

1. Build `K_b,i` from design Δp × fouling; build `k_h` from the header.
2. Solve the network (Newton, analytic Jacobian, backtracking), warm-started
   from the previous tick's flows. Fail loudly (a validation error) if
   `‖F‖` does not fall below 1 Pa in 50 iterations.
3. Per bank: outlet temperature `T_s + P_i/(ρ c_p Q_i)`, silicon rise from
   `chip_resistance(Q_i)`, trip logic unchanged but per bank.
4. Return temperature into the exchanger is the flow-weighted mix
   `Σ Q_i T_out,i / Σ Q_i` (conserves energy; asserted every tick).
5. Pump electrical power: `Δ·Q / η_pump(speed)` with `η` estimated and
   flagged; the old speed-cubed form remains a test for the closed-loop case.

## Implementation steps

1. Write `PhysicsCDU/spec_manifold.md`: the network equations, the content-
   function uniqueness argument, the U/Z linear coefficients (continuum and
   discrete), the fouled-branch and orifice closed forms, the pump-curve
   derivation, and both tables above re-computed by an independent script.
2. Source or flag every constant: PG25 properties at the loop temperature,
   a representative quick-disconnect and cold-plate pressure drop (vendor
   datasheets), header diameters typical of rack manifolds, a pump curve for
   the CDU class. Mark each `estimated=True` with its source line.
3. Write `PhysicsCDU/backend/app/manifold.py` (pure): `solve_network()`,
   `orifices_for_equal_split()`, `parallel_pump_flow()`, with tests for the
   four closed forms, flow conservation, energy conservation of the mix, the
   uniqueness property test, and the two tables to 0.5 %.
4. Wire it into `engine.py` behind `manifold.enabled` (default off), so
   default traces and golden digests are unchanged until John chooses.
5. Add a lab or tour stop: "the bank behind the half-mated quick-disconnect"
   and "why reverse return".
6. Draw per-bank flow on `LoopView` (arrow widths per branch) when enabled.

## Acceptance criteria

- The solver reproduces both worked tables to 0.5 % and the closed forms in
  their stated limits (`ε ≤ 0.06` for the linear coefficients to 10 %).
- `Σ Q_i` equals the closure flow to 10⁻⁹ relative; the mixed return
  temperature conserves energy every tick.
- With all branches equal and `ε → 0`, every bank gets the same flow and the
  model reduces to today's one-stream engine (pinned by a test that compares
  traces with `manifold.enabled` and a zero-friction header).
- With the manifold off, every existing digest is unchanged.
- The page says which numbers are sourced, which are the twin's estimates,
  and that `k^0.65` is reproduced at two pumps and departs at three.

## Effort estimate with reasoning

**XL, Deep reasoning.** The arithmetic is small, but it must be right in
four places at once: the network formulation and its uniqueness, the
closed-form limits that pin the solver, the coupling into the CDU's
per-tick thermal and trip logic without breaking its existing lessons, and
sourcing realistic pressure drops. Re-deriving each lesson (pump loss,
fouling, starved facility branch) on a model where banks now differ is the
long part: expect several verify-and-revise passes (~400k to 700k tokens).

## Risks

- Real rack manifolds have momentum (pressure recovery in the supply header)
  that can reverse which end starves; the friction-only model is the
  textbook first cut and must say so. A momentum term `±ρ(v²_out − v²_in)/2`
  per tee is a documented extension.
- Quick-disconnect and plate pressure drops vary widely by vendor; the
  lessons rest on the ratio `ε`, so the page shows `ε` beside every claim.
- Turning the manifold on changes which bank trips first in the cascade
  lesson; that is a decision for John before it becomes the default.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py` and the README read on
  `add-ai-factory-twins` at `8a5be8a`. Both tables, the discrete
  coefficients, the fouled-bank cases and the pump-curve ratios were
  computed with an independent Newton solver while writing the spec
  (not committed; the spec requires re-computing them).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/manifold.py, twinkit/fluids.py and ManifoldPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
