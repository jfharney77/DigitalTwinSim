# The power swing on the 800 V bus (DCI-043)

The model behind `GET /api/swing` and the "Power swing" page. Code:
`backend/app/swing.py` (pure physics), `backend/app/swing_presets.py`
(constants, presets, sizing), tests in `backend/tests/test_swing.py`. The
power-path trace is not touched: this is a separate route, and the trace's
digest test still pins it.

## Whose numbers are whose

| Basis | Numbers |
|---|---|
| NVIDIA's | The load swings from about 30% (idle) to 100% of rack power. Storage works in three timescales: below about 100 ms, about 100 ms to 10 s, and longer. Both are from NVIDIA's October 2025 white paper as this twin's `VERIFICATION.md` records it (read 2026-11-25). The paper calls the middle band "a mix of solutions"; NVIDIA's October 13, 2025 post names supercapacitors. The 1,200 J per power supply is the figure this twin's catalog gives for NVIDIA's first 800 V power rack; it was not re-read for this page (the white-paper PDF's text could not be extracted on this machine). |
| The twin's, computed | Every watt, joule, farad and volt the page shows. |
| Illustrative | The step period (2 s) and compute share (75%); the checkpoint shape (60 s on, 20 s off); the three time constants (16 ms, 1.6 s, 30 s); the bus window (plus or minus 5%); the ten-year life; every cycle-life coefficient. The three-layer split is the twin's reading of NVIDIA's timescales, not NVIDIA's design. |

The two load levels are the engine's own constants, `RATED_BUSBAR_WATTS`
(1 MW) and `IDLE_BUSBAR_WATTS` (300 kW, NVIDIA's 30%).

## 1. The load

A periodic, piecewise-constant power `p(t)`. The rectangular wave is the
two-segment case: `P_hi` for `D·T`, then `P_lo` for `(1−D)·T`, with
`ΔP = P_hi − P_lo` and mean `P̄ = P_lo + D·ΔP`.

Fourier amplitudes of the rectangle: `A_n = (2ΔP / nπ)·|sin(nπD)|` at
`f_n = n/T`. At `T = 2 s`, `D = 0.75`: 315.1 kW at 0.5 Hz, 222.8 kW at 1 Hz,
105.0 kW at 1.5 Hz, 0 at 2 Hz. For any piecewise-constant period
`harmonics_of` does the Fourier integral segment by segment; a test checks it
against the closed form.

## 2. Full smoothing

If the grid draws exactly `P̄`, storage holds the running integral of
`p − P̄`. For the rectangle that rises by `(1−D)·ΔP·D·T` during the high part
and falls back during the low part:

    ΔE_full = ΔP · D · (1 − D) · T          (at most ΔP·T/4, at D = 1/2)

2 s step: 700 kW × 0.75 × 0.25 × 2 s = 262.5 kJ (72.9 Wh). 80 s checkpoint
cycle: 10.5 MJ. For any piecewise-constant period the extremes of the running
integral are at segment edges (`_full_swing`).

## 3. One store behind one filter: the τ identity

The grid follows the load through a first-order low-pass filter,
`τ·dy/dt = p − y`. Storage supplies `p − y`, so its energy obeys

    dE/dt = y − p = −τ · dy/dt   ⇒   E(t) = E₀ − τ·(y(t) − y(0))

and therefore, for any waveform at all,

    storage energy swing = τ × (peak-to-peak of the grid's power)

For the rectangle in periodic steady state, the filter output rises toward
`P_hi` for `D·T` and decays toward `P_lo` for `(1−D)·T`. Writing
`a = e^(−DT/τ)`, `b = e^(−(1−D)T/τ)` and solving `y_lo → y_hi → y_lo` for the
fixed point gives

    ΔP_grid = ΔP · (1 − a)(1 − b) / (1 − ab)

(`grid_pp_w`, evaluated with `expm1` so a long τ keeps its digits). Limits,
both tested: for `τ ≫ T`, expanding to first order gives
`ΔP_grid → ΔP·D(1−D)T/τ` and the storage swing tends to `ΔE_full`; for
`τ ≪ min(D, 1−D)·T`, `a, b → 0`, so `ΔP_grid → ΔP` and the swing tends to
`ΔP·τ`.

At `T = 2 s`, `D = 0.75`:

| τ | grid peak-to-peak | storage swing |
|---|---|---|
| 0.1 s | 695.3 kW | 69.5 kJ |
| 1 s | 247.5 kW | 247.5 kJ |
| 5 s | 52.4 kW | 261.8 kJ |
| 30 s | 8.7 kW | 262.5 kJ |

The design rule: pick the ripple the site accepts, solve for τ
(`tau_for_grid_pp`, bisection on log τ, since the ripple falls monotonically
with τ), and the store must swing τ times that ripple.

## 4. Three layers as three filters

Three filters on the same load, `τ₁ < τ₂ < τ_g`, outputs `y₁, y₂, y_g`:

    capacitor      supplies p  − y₁
    supercapacitor supplies y₁ − y₂
    battery        supplies y₂ − y_g
    grid           supplies y_g

The four add to `p` at every instant (tested at every sample). Because
`∫(p − yᵢ)dt = τᵢ·yᵢ + const` for each filter, each layer's stored energy is
a combination of outputs:

    E_cap      = const − τ₁·y₁
    E_supercap = const − (τ₂·y₂ − τ₁·y₁)
    E_battery  = const − (τ_g·y_g − τ₂·y₂)

and the three together are `const − τ_g·y_g`: all the storage taken as one
obeys the τ identity with the grid's τ. The layers' separate swings add to
at least that, because the layers pass energy between themselves.

**Exact steady state, no integration.** On a constant segment every filter
output is `p + c·e^(−t/τ)`. One period maps the starting value affinely,
`y → A·y + B`, so the periodic start is `B/(1 − A)` (`filter_start`). Inside a
segment a layer's energy changes at the rate `yᵢ₋₁ − yᵢ` (or `p − y₁`), a
difference of two exponentials, which changes sign at most once; the extreme
is where `c₁e^(−t/τ₁) = c₂e^(−t/τ₂)`, solved in closed form (`_crossing`).
So every extreme of every layer's energy and power is at a segment edge or at
one computed interior point, and `steady_state` is exact to rounding.

**The independent check.** `simulate` is forward Euler from the mean, brought
to its periodic steady state (it extrapolates the per-period affine map from
two periods, then steps until two periods agree to 1e-9), with energies
integrated from the powers rather than taken from the identity. It shares no
algebra with the exact solver. Tests: every preset and 100 random
piecewise-constant loads agree to 0.5%; 100 random rectangles agree with the
closed forms; the τ identity holds in simulation for 40 random loads; energy
over a period closes to 1e-6 of the swing.

Default time constants (illustrative): `τ₁ = 16 ms` is NVIDIA's 100 ms edge
read as a 10 Hz corner (1/(2π·10 Hz) = 15.9 ms); `τ₂ = 1.6 s` is the 10 s
edge read as 0.1 Hz; `τ_g = 30 s` is a choice that hides a 2 s step and not
an 80 s checkpoint cycle.

| preset | grid pp | capacitor | supercapacitor | battery |
|---|---|---|---|---|
| 2 s step, 75% compute | 8.7 kW | 11.2 kJ, peak 700 kW | 248 kJ, peak 563 kW | 38 kJ, peak 84 kW |
| 80 s: 60 s train, 20 s checkpoint | 317 kW | 11.2 kJ, peak 700 kW | 1.11 MJ, peak 662 kW | 8.54 MJ, peak 520 kW |

The spec's draft table read 10.5 kJ and 656 kW for the capacitor (and less
for the checkpoint preset). Those came from a 1 ms Euler run, which is coarse
for a 16 ms time constant. With `τ₁` far shorter than either segment the fast
filter settles completely, so the exact values are `ΔP·τ₁ = 11.2 kJ` and a
peak of `ΔP = 700 kW` (tested by hand). The other entries agree with the
draft.

The checkpoint preset is why the battery layer exists: at `τ_g = 30 s` the
grid still swings 317 kW, because an 80 s period is beyond what 30 s of
smoothing can hide.

## 5. What each layer must be

**Capacitors on the bus.** Usable energy between two voltages is
`E = ½C(V_max² − V_min²)`. At 800 V ± 5% (760 to 840 V) that is 64,000 J per
farad, so 11.2 kJ needs 0.175 F. The bus voltage is
`V(t) = √(V_min² + 2E(t)/C)`, which a test keeps inside the window and shows
touching both ends. Supply counts divide the swing by NVIDIA's 1,200 J two
ways: as usable energy (10 supplies per megawatt), or as the energy stored at
`V_max` of which only `1 − (V_min/V_max)² = 18.1%` is usable inside the
window (52). They are counts needed, not counts NVIDIA states.

**Supercapacitors and batteries.** Rated energy is the larger of two
requirements:

- energy: `swing / usable share`. For a supercapacitor the usable share is
  derived: discharging to half voltage releases `1 − ½² = 75%`. For a battery
  it is an illustrative 80% depth limit.
- life: Miner's rule with `N(d) = N_ref·d^(−k)`. The layer's energy over one
  period is rainflow-counted (ASTM E1049, the sequence rotated to start at its
  highest point so every cycle closes), giving cycles of range `rᵢ`, count
  `nᵢ`. One life is used in `Y` years when
  `Y · periods_per_year · Σ nᵢ (rᵢ/E)^k / N_ref = 1`, so
  `E = (Y · periods_per_year · Σ nᵢ rᵢ^k / N_ref)^(1/k)`. For one identical
  cycle per period this reduces to `swing / d*` with
  `d* = (N_ref / cycles)^(1/k)` (tested).

At `T = 2 s` a layer cycles 43,200 times a day, 158 million times in ten
years. With the illustrative battery law `N_ref = 5,000`, `k = 2`:
`d* ≈ 0.56%` and the 38 kJ battery band needs 6.78 MJ (1.9 kWh) of rated
battery. With `k = 1.5`, 38.1 MJ. The exponent moves the answer more than the
headline cycle count, which is why both are shown and neither is pinned as a
datasheet value. The page also prints the implied C-rate (peak power over
rated energy): 44.6C for that battery, far above what cells tolerate, so in
practice power, not energy or life, would set its size. The model says so
and does not size for it.

## What the model does not capture

- Real training power is not a clean rectangle: ramps, skew between GPUs and
  power-capping firmware. The exact solver accepts any piecewise-constant
  load, so ramps can be approximated with steps.
- The filters are ideal. A real layer is a converter with losses, a current
  limit and its own control loop; no loss is counted.
- The bus voltage is the capacitor layer's alone, as if every other layer
  were an ideal current source. A droop-controlled bus with the same
  effective time constant gives the same answer (tested), but a real bus
  controller is not modelled.
- Storage sized for ride-through of a fault or a rectifier trip (the power
  path's failure scenario) is a different requirement and is not computed
  here.
- Cycle life is one power law of depth. Temperature, calendar ageing, state
  of charge and the supercapacitor's voltage stress are left out.
- The grid's time constant stands in for whatever ramp-rate or oscillation
  limit a site agrees with its utility; no utility requirement is modelled.
