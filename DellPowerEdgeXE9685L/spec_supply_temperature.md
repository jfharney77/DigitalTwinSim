# How warm the coolant can be: supply water to GPU die (DCI-383)

The twin's ledger says where each watt goes. This document works out how warm
the coolant supply may be before the GPUs give up clock. A GPU's leakage power
grows with its own temperature, so the die temperature is the fixed point of a
loop, and that loop can lose its fixed point.

`backend/app/supply.py` is the model, `backend/tests/test_supply.py` holds it
to the lemmas below, and `tools/xe9685l_supply_tables.py` recomputes every
table here without importing it and by other methods: the Lambert W function
where the backend runs Newton, bisection where the backend uses a closed form,
and a forward-Euler integration of the heat balance. The test runs the tool
and compares the two; they agree to 10⁻⁶.

With a clean plate on its own feed, **full clocks hold up to 47.0 °C supply,
and above 59.6 °C there is no steady temperature at full clock.** Neither is a
Dell or NVIDIA figure. Two things the sources do not settle move the first
number a long way: whether two plates share a path (45.0 or 39.0 °C), and
whether 1,000 W is a ceiling the GPU enforces (29.2 °C).

## Sourced and estimated

| Input | Value used | Where it comes from |
|---|---|---|
| GPU watts at full clock | 1,000 W | Dell's technical guide (Rev. A03), read through ServnetUK's summary on 2026-12-18: "8 × NVIDIA HGX B200 180 GB 1000 W SXM6". Dell's own guide and spec sheet answer 403 |
| Die temperature the 1,000 W is taken at | 65 °C | **estimate** |
| Leakage share at 65 °C | 12 % (120 W) | **estimate.** NVIDIA publishes none |
| Leakage slope | doubles every 20 K, k = 0.03466 /K | **estimate** |
| Clock exponent α | 2.6 | **estimate** (P ∝ f V², V roughly linear in f) |
| Die limit T_max | 88 °C | **estimate.** NVIDIA's `nvidia-smi` manual: "The T.Limit sensor measures the current margin in degree Celsius to the maximum operating temperature. As such it is not an absolute temperature reading" and "A T.Limit temperature of 0 C or lower indicates that the GPU may optimize its clock based on thermal conditions". NVIDIA's NVSentinel runbook calls the slowdown threshold "a small per-SKU offset (for example, H100 = `-2`)" read from the GPU. So the governor is NVIDIA's; no absolute temperature for the B200 was found |
| Lowest clock | 0.5 | **estimate** |
| Die to plate base, R_jc | 0.020 K/W | **estimate** |
| Plate to fluid, R_conv | 0.012 K/W clean | **estimate.** Fouling multiplies this term only |
| Server flow | 20 L/min | the twin's engine (`FLOW_LPM`, illustrative; Dell publishes no flow) |
| Flow to the eight GPU plates | 16 of the 20 L/min | **estimate.** With it the flow-weighted mix of the branch outlets is the engine's own 6.86 °C rise (tested) |
| Coolant | 1.01956 kg/L, 3.903 kJ/(kg·K) | Dow's table for 30 % propylene glycol by volume at 40 °C, through `twinkit/fluids.py`, as the engine reads it |
| Plate layout | unknown | **not published.** ServnetUK's summary of Dell's sled drawing: "five coolant loops — loops 1, 2, 4 and 5 run through GPU cold plates and loop 3 through the NVLink switch cold plate". Four GPU loops for eight GPUs reads as two plates a loop; whether they are in series on it is not said |
| Die heat capacity | 200 J/K | **estimate**, used only by the Euler check and the time constants |

Two vendor temperatures are drawn on the chart for scale and enter no
calculation: Dell's PowerCool CDU C7000 "supporting warmer facility water
inlet temperatures up to 40 degrees Celsius" (the facility side of a CDU,
written about another rack), and NVIDIA's Rubin-generation coolant "up to 45
degrees Celsius" (a later GPU generation). NVIDIA's page also says coolant
entering at 45 °C "exits at roughly 55 degrees"; this model's plate rise is
7.5 K at 2 L/min and 1,000 W.

## The chain

For one plate with inlet T_in, flow V̇ and capacity rate C = V̇/60 · ρ · c_p:

    T_j = T_in + R_eff · P,   R_eff = R_jc + R_conv + 1 / (2 C).

The last term puts the plate at the mean of its inlet and outlet fluid
temperatures. At 2 L/min C = 132.64 W/K and R_eff = 0.03577 K/W.

    P(T, f) = P_d0 f^α + L(T),   L(T) = L_ref e^{k (T − T_ref)},

with P_d0 = 880 W and L_ref = 120 W at T_ref = 65 °C. The die temperature at
clock f is a root of

    g(T) = T_in + R_eff (P_d0 f^α + L(T)) − T.

The ledger's 1,000 W is this model's draw at a 65 °C die, which is a supply of
65 − 0.03577 × 1,000 = **29.2 °C**. Warmer water means more watts than the
ledger carries: 1,070 W at 40 °C and 1,121 W at 45 °C.

## Lemma 1: when a steady temperature exists

g″ = R_eff k² L(T) > 0, so g is strictly convex. g′ = R_eff k L(T) − 1 rises
from −1 to +∞ and is zero at exactly one temperature T*, where

    L* = L(T*) = 1 / (R_eff k),   T* = T_ref + ln(L* / L_ref) / k.

g → +∞ in both directions, so g has two roots, one or none as its minimum
g(T*) is negative, zero or positive. g(T*) = T_in + R_eff P_d0 f^α + 1/k − T*,
so **a steady temperature exists if and only if**

    T_in ≤ T_run(f) = T* − R_eff (P_d0 f^α + L*).

Clean plate, full clock: L* = 806.7 W, T* = 119.98 °C, T_run = 59.65 °C.

*The same thing with the Lambert W function.* Put a = T_in + R_eff P_d0 f^α,
c = R_eff L_ref e^{k(a − T_ref)} and u = T − a. Then u = c e^{ku}, so
−ku e^{−ku} = −kc and u = −W(−kc)/k. Real W needs −kc ≥ −1/e, which is the
condition above. The principal branch gives the lower root and W₋₁ the upper.
The tool computes the roots this way.

*The solver.* The backend runs Newton on g from T₀ = T_in. Let T₁ be the lower
root. g(T_in) = R_eff P > 0 and T_in < T₁ ≤ T*, so g′(T_in) < 0. For any T
below T₁ with g(T) > 0 and g′(T) < 0, convexity gives
0 = g(T₁) ≥ g(T) + g′(T)(T₁ − T), so the Newton step T − g/g′ lands at or
below T₁, and above T. The iterates rise and are bounded by T₁, so they
converge to it, and no step can pass T*. At the tangency itself the root is
double and convergence is linear, and one more nanokelvin of inlet leaves no
root: `test_a_fixed_point_exists_exactly_up_to_the_runaway_inlet` checks
10⁻⁹ K either side of the threshold for seven foulings and three clocks.

## Lemma 2: which root, and how far leakage multiplies a watt

With heat capacity C_th, C_th dT/dt = P(T, f) − (T − T_in)/R_eff = g(T)/R_eff.
g is positive below the lower root T₁, negative between the roots and positive
above the upper root T₂. So every start below T₂ ends at T₁, and every start
above T₂ runs away: **the lower root is the stable one.** Near T₁ the rate is
−(1 − G)/(R_eff C_th), with the loop gain

    G = R_eff k L(T₁) < 1.

Differentiating T = T_in + R_eff (P(T) + q) for an extra heat q:

    dT/dq = R_eff / (1 − G),   dT/dT_in = 1 / (1 − G).

Leakage multiplies every heat step, and every kelvin of supply, by 1/(1 − G).

| Die | Loop gain G | An extra watt counts |
|---|---|---|
| 65 °C | 0.149 | 1.18 times |
| 75 °C | 0.210 | 1.27 times |
| 85 °C | 0.298 | 1.42 times |
| 88 °C | 0.330 | 1.49 times |

The time constant R_eff C_th/(1 − G) grows without limit as the supply nears
T_run. Forward Euler from the inlet temperature (0.05 s steps, 200 J/K):

| Supply | Euler ends at | Fixed point | Time constant |
|---|---|---|---|
| 30 °C | 65.9065 °C | 65.9065 °C | 8.5 s |
| 45 °C | 85.0880 °C | 85.0880 °C | 10.2 s |
| 55 °C | 101.8946 °C | 101.8946 °C | 15.4 s |
| 59.15 °C | 114.4351 °C | 114.4351 °C | 40.9 s |
| 60.15 °C | past 400 °C after 230 s | none | |
| 65 °C | past 400 °C after 61 s | none | |

At 45 °C supply the upper root is 144.89 °C. Started 0.01 K above it the
integration runs away; started 0.01 K below it returns to 85.088 °C.

## Lemma 3: the governor meets its limit first

The governor picks the highest clock in [f_min, 1] whose stable die
temperature is at or under T_max. Raising f raises g everywhere, so T₁ rises
with f. Suppose T_max ≤ T*. Then

    T₁(f) ≤ T_max  ⇔  g(T_max; f) ≤ 0.

(If g(T_max) ≤ 0, g has a root in (T_in, T_max], and a root at or below T* is
the lower one. Conversely g ≤ 0 on [T₁, T₂] and T₁ ≤ T_max ≤ T* ≤ T₂.) So the
clock has a closed form:

    P_d0 f^α ≤ (T_max − T_in)/R_eff − L(T_max),
    f* = min{1, [((T_max − T_in)/R_eff − L(T_max)) / P_d0]^{1/α}},

and full clock holds up to

    T_full = T_max − R_eff (P_d0 + L(T_max)).

h(T) = T − R_eff (P_d0 + L(T)) has h′ = 1 − G > 0 below T*, so
T_full = h(T_max) < h(T*) = T_run: **the governor always runs out of full
clock before the loop runs out of fixed points**, here by 12.6 K. Runaway
shows as lost clock. The threshold still matters for a governor that is stuck
or slower than the loop.

If fouling were heavy enough to put T* below T_max, the same formulas hold
with T* in place of T_max, because L* = 1/(R_eff k). Up to four times the
clean convection resistance, in every layout, T* stays above 88 °C (tested).

Below f_min the die cannot be held: the supply at which that happens is
T_max − R_eff (P_d0 f_min^α + L(T_max)) = 73.3 °C clean. A real GPU would shut
down; the model reports the die over its limit.

| Supply | Die | GPU watts | Clock | Die, leakage ignored |
|---|---|---|---|---|
| 25 °C | 60.10 °C | 981 | 1.000 | 60.77 °C |
| 30 °C | 65.91 °C | 1,004 | 1.000 | 65.77 °C |
| 40 °C | 78.28 °C | 1,070 | 1.000 | 75.77 °C |
| 45 °C | 85.09 °C | 1,121 | 1.000 | 80.77 °C |
| 50 °C | 88.00 °C | 1,062 | 0.962 | |
| 55 °C | 88.00 °C | 923 | 0.893 | |
| 60 °C | 88.00 °C | 783 | 0.815 | |
| 65 °C | 88.00 °C | 643 | 0.722 | |

A model that holds the GPU at 1,000 W reads the die 2.5 K cool at 40 °C and
4.3 K cool at 45 °C, and would put the full-clock limit at 52.2 °C.

## Lemma 4: a cap on watts is a limit on die temperature

At any steady state T = T_in + R_eff P. So P ≤ P_cap if and only if
T ≤ T_in + R_eff P_cap: a power cap is a second die-temperature limit, one
that moves with the inlet. The governor's ceiling is

    T_c = min(T_max, T*, T_in + R_eff P_cap),

and Lemma 3 holds with T_c for T_max. Under a binding cap the die sits exactly
where a constant-power model says it does. Full clock needs
L(T) ≤ P_cap − P_d0, so with a 1,000 W cap it needs a die at or under 65 °C:

| Supply | Die | GPU watts | Clock, 1,000 W cap | Clock, no cap |
|---|---|---|---|---|
| 25 °C | 60.10 °C | 981 | 1.000 | 1.000 |
| 30 °C | 65.77 °C | 1,000 | 0.999 | 1.000 |
| 40 °C | 75.77 °C | 1,000 | 0.976 | 1.000 |
| 45 °C | 80.77 °C | 1,000 | 0.961 | 1.000 |
| 50 °C | 85.77 °C | 1,000 | 0.942 | 0.962 |
| 55 °C | 88.00 °C | 923 | 0.893 | 0.893 |

With the cap, full clock ends at 29.2 °C, and the loss is gentle: 2.4 % at
40 °C. Above 52.2 °C the die limit takes over and the two curves are one.
Whether Dell's 1,000 W is a figure at some operating point or a ceiling the
GPU holds is not in the sources read, so the panel shows both and the default
is the catalog item's (no cap).

## Fouling

Fouling multiplies R_conv and nothing else.

| Plate | R_eff, K/W | L* | T* | Runaway supply | Full-clock limit |
|---|---|---|---|---|---|
| clean | 0.03577 | 806.7 W | 119.98 °C | 59.65 °C | 47.00 °C |
| × 1.5 | 0.04177 | 690.8 W | 115.50 °C | 49.89 °C | 40.12 °C |
| × 2 | 0.04777 | 604.0 W | 111.63 °C | 40.74 °C | 33.24 °C |
| × 3 | 0.05977 | 482.8 W | 105.17 °C | 23.71 °C | 19.49 °C |

At twice the clean resistance a 35 °C supply costs clock (0.984) and 40 °C
costs 0.935.

## Plates in series

On a shared path each plate's inlet is the last one's outlet,
T_in + P/C, and each GPU is governed on its own inlet. The limits are found
by bisection on the supply; every plate's watts rise with its inlet, so the
last plate's inlet rises with the supply and the bisection is sound.

| Layout | Path flow | R_eff | Full-clock limit | Runaway supply |
|---|---|---|---|---|
| each plate on its own feed | 2 L/min | 0.03577 | 47.00 °C | 59.65 °C |
| two on a path, same total flow | 4 L/min | 0.03388 | 45.02 °C | 57.88 °C |
| two on a path, half the total flow | 2 L/min | 0.03577 | 38.99 °C | 50.57 °C |

At the same 16 L/min the second GPU's inlet is 4 K warmer but each plate has
twice the flow, which takes 0.0019 K/W off R_eff: the pair gives up 2.0 K of
supply. Holding the path at one plate's flow, which halves the flow to the
GPUs, gives up 8.0 K: at 30 °C supply the second inlet is 37.57 °C (full
clock), at 40 °C it is 48.07 °C and the second GPU runs at 0.987.

## Sensitivities

One change at a time from the clean plate on its own feed.

| Change | Full-clock limit | Runaway supply | Clock at 55 °C |
|---|---|---|---|
| as stated | 47.0 °C | 59.6 °C | 0.893 |
| leakage 8 % | 48.7 | 69.9 | 0.922 |
| leakage 16 % | 45.3 | 52.8 | 0.860 |
| leakage 20 % | 43.5 | 47.8 | 0.821 |
| doubles every 15 K | 44.1 | 46.9 | 0.849 |
| doubles every 25 K | 48.4 | 74.2 | 0.914 |
| doubles every 30 K | 49.2 | 90.3 | 0.925 |
| die limit 83 °C | 43.5 | 59.6 | 0.840 |
| die limit 93 °C | 50.2 | 59.6 | 0.938 |
| R_jc 0.015 K/W | 52.7 | 68.4 | 0.967 |
| R_jc 0.025 K/W | 41.3 | 51.5 | 0.831 |
| 1.5 L/min a plate | 45.6 | 57.5 | 0.877 |
| 3 L/min a plate | 48.4 | 61.8 | 0.911 |
| α = 2.2 | 47.0 | 59.6 | 0.875 |
| α = 3.0 | 47.0 | 59.6 | 0.907 |
| plate base at one temperature | 46.5 | 59.0 | 0.888 |

The full-clock limit moves about 11 K across the R_jc range and under 6 K
across the leakage ranges. The runaway supply is far more sensitive to the
leakage law (46.9 to 90.3 °C) than the limit is: the limit depends on the
leakage at 88 °C, the runaway supply on where the gain reaches one.

What the model leaves out:

- **Leakage at reduced voltage.** A governor that lowers the clock lowers the
  voltage, and leakage falls with voltage. The model keeps L a function of
  temperature only, so throttled clocks here are on the low side.
- **R_conv against flow.** A plate's convection resistance falls as flow
  rises. The model holds it fixed, so the flow rows above and the
  same-total-flow series row understate what flow does.
- **The plate's fluid term.** 1/(2C) is right for a plate that heats the fluid
  evenly along its length. A plate base at one temperature gives
  1/(C (1 − e^{−NTU})) with NTU = 1/(R_conv C) in place of R_conv + 1/(2C):
  0.01617 against 0.01577 K/W, which is the last row of the table.
- **Coolant properties with temperature.** They are read at the engine's
  40 °C row. Dow's ρ·c_p is 3,950 to 3,989 kJ/(m³·K) from 10 to 90 °C, which
  moves R_eff by less than 0.1 % and the die by under 0.05 K.
- **One limit, one sensor.** Real governors use several sensors with offsets,
  and may cap power as well (Lemma 4).

## Where this differs from the catalog item

The item's tables came from a scratch script. Each difference below is pinned
in `test_supply.py`.

| Item | Catalog item | Here | Why |
|---|---|---|---|
| Coolant | 1.02 kg/L, 3.80 kJ/(kg·K) | 1.01956 kg/L, 3.903 kJ/(kg·K) | the engine reads Dow's table (DCI-125) |
| R_eff, clean | 0.0359 K/W | 0.03577 K/W | follows from the coolant |
| Full-clock limit | 46.9 °C | 47.0 °C | the same |
| Runaway supply, full clock | 59.5 °C | 59.6 °C (59.65) | the same |
| L*, T*, clean | 804 W, 119.9 °C | 806.7 W, 119.98 °C | the same |
| Die at 25 / 30 / 40 / 45 °C | 60.2 / 66.0 / 78.4 / 85.2 | 60.1 / 65.9 / 78.3 / 85.1 | the same |
| Clock at 50 / 55 / 60 / 65 °C | 0.961 / 0.892 / 0.813 / 0.720 | 0.962 / 0.893 / 0.815 / 0.722 | the same |
| Leakage-blind error at 45 °C | 4.3 K | 4.3 K (4.32) | unchanged |
| Leakage-blind limit | 52.1 °C | 52.2 °C | the coolant |
| Loop gain at 65 / 85 / 88 °C | 0.149 / 0.300 / 0.331 | 0.149 / 0.298 / 0.330 | the same; 1.49 times at 88 °C either way |
| Fouling × 2: limit, runaway | 33.1 / 40.6 °C | 33.2 / 40.7 °C | the same |
| Fouling × 1.5 and × 3 | 40.0 / 49.7 and 19.4 / 23.6 | 40.1 / 49.9 and 19.5 / 23.7 | the same |
| Clock at × 2, 35 and 40 °C | 0.983, 0.934 | 0.984, 0.935 | the same |
| Series, second inlet at 30 / 40 °C | 37.8 / 48.3 °C, clock 0.983 | 37.57 / 48.07 °C, clock 0.987 | the coolant |
| Series headroom lost | about 8 K | 8.0 K at half the total flow, 2.0 K at the same total flow | the item's series case keeps 2 L/min on a path of two plates, which halves the GPUs' flow; both are served |
| Governor | bisection on the clock, 60 iterations | closed form (Lemma 3); the tool bisects | the lemma gives it exactly |
| Fixed point | Newton with a bisection fallback | Newton from the inlet, which cannot overshoot (Lemma 1) | no fallback is needed |
| Lemma 3's condition | T_s < T_max − R_eff L(T_max) | T_s ≤ T_max − R_eff (P_d0 f_min^α + L(T_max)) | the governor has a lowest clock; 73.3 °C clean |
| Power cap | a risk, not modelled | Lemma 4 and a toggle | it moves the full-clock limit from 47.0 to 29.2 °C |
| Lowest clock | not given | 0.5 (estimate) | the governor needs a floor |
| Spec location | `docs/spec_supply_temperature.md` in the component | `spec_supply_temperature.md` in the component | where the other components keep theirs |
| Tool output | committed | recomputed by the test on every run | nothing to drift |
| Sensitivity on the panel | L_ref and k | those, and the die limit, R_jc, flow and the plate form | R_jc moves the limit more than either |
