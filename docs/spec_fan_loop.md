# The fan loop: why the default controller hunts, and the PI that replaces it (DCI-098)

Five physics engines share one fan law, `u ← clamp(u + kp · e)`, where `u`
is fan speed in % rpm and `e` is die temperature minus target in K. It was
documented as proportional. It adds the error to the last speed every tick,
so it is an **integral** controller. This page derives what that does to the
loop, and records the PI controller in `twinkit/fancontrol.py` that is now
offered beside it. Every number here is checked by a test:
`twinkit/tests/test_fancontrol.py` for the algebra and
`DellPowerEdgeR760Thermal/backend/tests/test_fan_loop.py` for the engine.

Nothing here describes Dell's iDRAC firmware. Its fan tables, PID settings,
per-sensor offsets and slew limits are not published. The PI is a better
controller for the twin's plant, and that is all it claims to be.

## 1. The loop as the engines write it

Each tick (`DT` = 1 s) the engines do, in this order:

    T ← T + (T_ss(u) − T) · DT/τ        the die's first-order thermal mass
    e ← T − T*
    u ← clamp(u + kp · e)               the fan law

Linearise about the settled point: `x = T − T*`, `v = u − u₀`,
`T_ss(u) ≈ T* − g · v` with `g = −∂T_ss/∂u` (K per % rpm, positive when
more fan cools the die), and `a = DT/τ`:

    x' = (1 − a) x − a g v
    v' = v + K x' = K (1 − a) x + (1 − a K g) v

    A = [[1 − a,       −a g    ],
         [K (1 − a),   1 − a K g]]

    tr A  = 2 − a − a K g
    det A = (1 − a)(1 − a K g) + a g K (1 − a) = 1 − a

**The determinant does not contain the gain.** When the two poles are
complex they are conjugates, so each has modulus `√det A = √(1 − DT/τ)`.
With τ = 20 s that is 0.9747 per second, and the 2 % envelope takes
`ln 0.02 / ln 0.9747 = 152.5 s` for every `kp` that rings at all. The gain
moves only the angle of the poles, that is, the period.

The poles are real only when `tr² ≥ 4 det`, which solves to

    K g ≤ (2 − a − 2√(1 − a)) / a  = 0.0128  at τ = 20 s

about 190 times below today's `kp · g` of 2.4 at the R760's operating point.
A loop that slow would take minutes to answer a load step at all.

Continuous check: `τ x'' + x' + K g x = 0`, so `2 ζ ω_n = 1/τ` and the
envelope is `e^(−t/2τ)` whatever `K` is. The discrete and continuous
answers agree to within a percent at the R760's numbers.

`loop_poles`, `ring` and `real_pole_gain_bound` in `twinkit/fancontrol.py`
compute these; `test_determinant_does_not_depend_on_the_gain` checks the
identity on 500 random `(K, g, τ)`.

## 2. The R760 twin's own numbers

`g` is taken by central difference (δ = 0.5 points) of the engine's own
steady-state function `die_steady` (Balanced build, HPC, 22 °C inlet):

| Point | g (K per %) | Predicted period | ζ | Measured period |
|---|---|---|---|---|
| 6 fans, 56 % | 0.80 | 17.8 s | 0.072 | |
| 5 fans, 67.1 % (`kill-a-fan` after 180 s) | 0.672 | 19.5 s | 0.079 | 19.46 s |

The measured period is the mean spacing of the fan-speed crossings of its
final value between the fan failure and the predicted 2 % envelope. With
`fan_kp` set to 1.5, 6 and 12 the predicted periods are 27.7, 13.7 and 9.6
s, the measured ones 27.9, 13.7 and 9.6 s, and the fans stop moving at
264 to 275 s every time (`test_no_gain_settles_the_integral_loop_sooner`).

`g` is far from constant: on the Balanced build at 6 fans it is 8.2 at the
15 % floor, 1.7 at 36 %, 0.77 at 57 %, 0.45 at 79 % and 0.07 at 100 % (the
heatsink stops improving above its 120 CFM reference). Loop gain varies
more than a hundredfold across the speed range.

## 3. Margins, and what real lags would do

Continuous open loop with an illustrative 2 s sensor lag and 3 s fan
spin-up (neither is a published iDRAC figure):

    integral:  L(s) = (kp/DT) g / (s (τ s + 1)) · 1/((2s + 1)(3s + 1))
    PI:        L(s) = Kc (1 + 1/(Ti s)) g / (τ s + 1) · lags

| g | Lags | Integral (kp 3): crossover, PM, GM | PI (Kc 2.5, Ti 20 s) |
|---|---|---|---|
| 0.805 | none | 0.346 rad/s, 8.2° | 0.101 rad/s, 90° |
| 0.805 | 2 s + 3 s | 0.281 rad/s, −59.5°, −20.6 dB | 0.095 rad/s, 63.3°, 18.4 dB |
| 0.672 | none | 0.316 rad/s, 9.0° | 0.084 rad/s, 90° |
| 0.672 | 2 s + 3 s | 0.262 rad/s, −55.1°, −19.0 dB | 0.081 rad/s, 67.2°, 19.9 dB |
| 3.308 | 2 s + 3 s | | 0.278 rad/s, 21.1°, 6.1 dB |

Today's loop is stable only because the twin has no lags. Turn them on in
the R760 build panel and the integral law swings between its limits; the
350 W problem shuts down on overtemperature
(`test_with_lags_the_350w_build_shuts_down_under_the_integral_law_only`).
A fixed-gain PI is robust mid-range but thin where `g` is large (21° at
g = 3.3), which is why the gain is scheduled.

## 4. The controller

Velocity form, which cannot wind up because the clamp acts on the output
every tick:

    u_k = clamp(u_{k−1} + Kc (e_k − e_{k−1}) + Kc (DT/Ti) e_k, floor, ceil)

With `Ti = τ` the PI's zero cancels the thermal pole, `L(s) = Kc g / (τ s)`,
and the closed loop is first order with `τ_cl = τ / (Kc g)`. On the
engines' Euler plant the error falls by `DT/τ_cl` per tick to within 5 %
(`test_pi_step_response_is_first_order_with_tau_over_kc_g`).

The gain is scheduled so that `Kc g = λ = 2` (τ_cl = 10 s):

    Kc = clamp(λ / ĝ, 0.2, 40)  % rpm per K
    ĝ  = −(T_ss(u* + δ) − T_ss(u* − δ)) / 2δ,   δ = 0.5 points

**Deviation from the spec: ĝ is read at `u*`, not at the current speed.**
`u*` is the speed at which this tick's steady die temperature equals the
target (bisection; the floor or 100 % when the target lies outside). At an
equilibrium `u* = u`, so every margin above is unchanged. During a large
load step they differ: the plant is convex in speed, the slope at the 15 %
floor is ten times the slope where the loop will settle, and a gain read at
the current speed makes the move timid. Read at the current speed, as the
spec has it, the scheduled PI throttles the 350 W problem for 79 s (against
54 s today) and lets `idle-to-full` peak at 98.9 °C. Read at `u*` it
throttles for 18 s. Scheduling on where the loop is going is scheduling on
the load, a slow exogenous variable, which is the textbook advice for gain
scheduling anyway.

With the illustrative lags, `Kc g = λ` gives 63.5° of phase margin at every
equilibrium speed. Where the clamps bind (`Kc` at 0.2 on the Max CPU build
at the floor, at 40 near 100 %) the margin is 59.6° at worst across all four
preset builds, 5 or 6 fans, CPU- or GPU-owned error
(`test_scheduled_pi_keeps_45_degrees_with_lags_at_every_speed`).

Where CPU and GPU errors compete, the controller acts on the larger error,
as before, and uses the `ĝ` and the τ of the part that owns it.

`"pi-fixed"` is the same law with `Kc` = 1.5 and no plant model, the
setting a real controller could have without knowing the engine's
equations.

## 5. Evidence from the R760 twin

All nine guided scenarios plus the new `fans-hunt`, no lags:

| Scenario | Reversals: integral → PI | Fan kJ | Peak CPU °C | Throttle s |
|---|---|---|---|---|
| idle-to-full | 30 → 1 | 9.03 → 8.20 | 92.70 → 85.00 | 0 → 0 |
| fan-feedback | 42 → 2 | 39.59 → 38.03 | 92.78 → 88.20 | 0 → 0 |
| kill-a-fan | 44 → 2 | 13.77 → 12.86 | 92.78 → 86.94 | 0 → 0 |
| 350w-problem | 0 → 2 | 134.05 → 134.83 | 98.10 → 98.22 | 54 → 18 |
| recirculation | 57 → 5 | 1.86 → 1.65 | 87.19 → 87.60 | 0 → 0 |
| starved-aisle | 41 → 3 | 44.89 → 42.55 | 92.81 → 92.81 | 0 → 0 |
| psu-sweet-spot | 39 → 1 | 1.01 → 1.01 | 87.19 → 85.00 | 0 → 0 |
| hot-spare | 63 → 1 | 8.25 → 7.48 | 90.31 → 88.58 | 0 → 0 |
| altitude | 35 → 1 | 13.24 → 12.51 | 93.12 → 85.00 | 0 → 0 |

A reversal is a change of fan-speed direction larger than 0.05 points.
`350w-problem` spends 0.6 % more fan energy under the PI: it reaches 100 %
sooner, which is what cuts its throttling from 54 s to 18 s. The spec's
acceptance list (at most 5 reversals, at most 1 % more fan energy, at most
25 s of throttling in `350w-problem`) is met in every row
(`test_scheduled_pi_meets_the_acceptance_list`).

## 6. Status of the default

The default is still `"integral"`, so every trace, lab grade, course quote
and golden digest of a `/api/simulate` answer is byte-identical. Switching
the default is an owner's decision; see the DCI-098 row of the
implementation record for what would move.
