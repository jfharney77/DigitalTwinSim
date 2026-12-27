# DCI-098 Why the fans hunt: the suite's fan "proportional" controller is a pure integrator, its ringing decays at a rate no gain can change, and a gain-scheduled PI that settles in one swing

- **Category:** Intelligence
- **Tags:** Deep reasoning
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-07

## Summary

Five physics engines on `add-ai-factory-twins` share one fan law,
`rpm = clamp(rpm + fan_kp · err)`, documented as "a proportional fan
controller". It is not proportional: it adds the error to the previous
speed every tick, so it is a pure integral controller. Wrapped around a
first-order thermal mass, it makes a lightly damped second-order loop. In
the R760 thermal twin that loop has a damping ratio of about 0.08 and a
period of about 19 s, which is exactly the "fans are still hunting"
behaviour the twin's own UI text and the Learn course warn readers to wait
out. This item derives the loop from the engine's equations, proves that
its ringing decays at `√(1 − DT/τ)` per tick whatever the gain (so no
choice of `fan_kp` can make it settle faster than about 150 s), shows that
the realistic sensor and fan lags a real iDRAC has would make it unstable,
and replaces it with a gain-scheduled PI controller in a shared
`twinkit/fancontrol.py`. In the R760 twin's own scenarios the PI cuts
speed reversals from 30 to 57 per run to 1 to 5, lowers fan energy by 6 to
11 % in the scenarios that ring, lowers peak CPU temperature by up to
8.1 °C and cuts throttling in
the `350w-problem` scenario from 54 s to 23 s.

## Motivation

The fan loop is the suite's most repeated piece of control logic and the
one the lessons lean on ("fans heat the box they cool", "lose a fan, keep
the clocks"). Today its ringing is part of every trace, and the course has
to tell students to wait four minutes "so the fans have stopped hunting"
before reading a number. A twin that teaches feedback should have a loop
that behaves like a tuned one, and should be able to show why the untuned
one hunts.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- The same update appears in `DellPowerEdgeR760Thermal/backend/app/engine.py`
  (line 380, comment "Fan controller (proportional, spec §5.3)"),
  `PhysicsCompute` (line 491), `PhysicsMX7000` (383), `PhysicsClient` (351,
  with a ceiling instead of 100) and `PhysicsXR` (377).
- R760Thermal constants (`constants.py`, all estimates): `fan_kp` 3.0
  "%rpm per K per tick", `cpu_tau` 20 s, `cpu_target_c` 85, fan floor 15 %
  (30 % with a double-wide GPU), `DT` 1 s. PhysicsCompute uses `fan_kp`
  1.0 with `gpu_tau` 20 s.
- Plant, per tick: `t_cpu += (t_cpu_ss(rpm) − t_cpu) · DT / cpu_tau`, then
  `err = t_cpu − target`, then the fan update. `t_cpu_ss` falls with rpm
  through the mass flow (`ṁ ∝ rpm`) and the heatsink resistance
  (`R · max(1, (120 CFM / cfm)^0.65)`).
- `DellPowerEdgeR760Thermal/frontend/src/App.tsx` line 135: "The fans are
  still hunting for a minute or so after the event". `Learn/course.js`
  line 470: "run to about t+240 s so the boost is over and the fans have
  stopped hunting".

Running the R760 twin's seven guided scenarios and counting reversals of
fan speed (a change of direction larger than 0.05 %):

| Scenario | Reversals | Fan energy (kJ) | Peak CPU (°C) | Throttle (s) |
|---|---|---|---|---|
| idle-to-full | 30 | 9.03 | 92.70 | 0 |
| fan-feedback | 42 | 39.59 | 92.78 | 0 |
| kill-a-fan | 44 | 13.77 | 92.78 | 0 |
| 350w-problem | 0 | 134.05 | 98.10 | 54 |
| recirculation | 57 | 1.86 | 87.19 | 0 |
| psu-sweet-spot | 39 | 1.01 | 87.19 | 0 |
| altitude | 35 | 13.24 | 93.12 | 0 |

In `kill-a-fan` after the fan dies at 180 s, fan speed rings 57.6 → 76.9
→ 60.0 % with a half-period of about 10 s around its final 67.1 %, and
takes until about 330 s to settle.

## The model

### 1. The loop as the engine writes it

Let `x_k = T_k − T*` (error), `v_k = u_k − u₀` (fan speed away from its
settling value), `a = DT/τ`. Linearise the steady state around the
operating point: `T_ss(u) ≈ T* − g · v`, where `g = −∂T_ss/∂u` in K per %
rpm. The engine's order of operations gives

```
x_{k+1} = (1 − a) x_k − a g v_k
v_{k+1} = v_k + K x_{k+1} = K(1 − a) x_k + (1 − a K g) v_k
```

with `K = fan_kp`. The state matrix is

```
A = [[1 − a,        −a g    ],
     [K (1 − a),    1 − aKg ]]
```

`tr A = 2 − a − aKg` and `det A = (1 − a)(1 − aKg) + aKg(1 − a) = 1 − a`.

**The determinant does not depend on the gain.** When the poles are
complex, both have modulus `√det = √(1 − a)`. With `τ = 20 s`, every swing
decays by `√0.95 = 0.9747` per second, a 2 % settling time of
`ln 0.02 / ln 0.9747 = 152 s`, for any `fan_kp` that rings at all. The gain
only sets the frequency, `arg λ`.

The poles turn real only when `tr² ≥ 4 det`, i.e.
`Kg ≤ (2 − a − 2√(1 − a)) / a = 0.0128` at `τ = 20`: a gain about 160 times
smaller than today's, whose loop would then take minutes to respond at
all. The pure integrator cannot be tuned out of the trade.

Continuous-time check: `τ x'' + x' + K g x = 0`, so `ζ ω_n = 1/(2τ)`. The
envelope `e^{−t/2τ}` again does not depend on `K`.

### 2. The numbers at the twin's operating points

`g` was computed by differentiating the engine's own `t_cpu_ss` (the
Balanced build, 2 × 250 W, 22 °C inlet) at the settled speed:

| Point | g (K/%) | Discrete period | ζ | Continuous period |
|---|---|---|---|---|
| 6 fans, 56.0 % | 0.805 | 17.8 s | 0.073 | 18.1 s |
| 5 fans, 67.1 % | 0.672 | 19.5 s | 0.079 | 19.8 s |

The 19.5 s prediction matches the ringing measured in `kill-a-fan` after
180 s (half-period about 10 s). The measured half-cycle decay (9.8 K-rpm
overshoot to 7.1) is 0.72 against the linear model's
`0.9747^9.75 = 0.78`; the gap is the nonlinearity of `g`, which the model
holds constant.

`g` is not constant across the range: at 6 fans, 25 % → 3.31, 40 % → 1.45,
56 % → 0.81, 70 % → 0.55, 85 % → 0.39, 100 % → 0.067 (the heatsink stops
improving above its 120 CFM reference). Loop gain varies fifty-fold with
operating point.

### 3. Margins, and what real lags do

Frequency-domain check of today's loop, `L(s) = K g / (s (τ s + 1))`, and
with a 2 s sensor lag and a 3 s fan spin-up lag (illustrative; a real
iDRAC reads filtered sensors and its fans take seconds to change speed):

| g | Lags | Today: crossover, phase margin, gain margin | PI (Kc 2.5, Ti 20 s) |
|---|---|---|---|
| 0.805 | none | 0.346 rad/s, 8.2° | 0.101 rad/s, 90° |
| 0.805 | 2 s + 3 s | 0.282 rad/s, −59.5°, −20.6 dB (unstable) | 0.095 rad/s, 63.3°, 18.4 dB |
| 0.672 | none | 0.316 rad/s, 9.0° | 0.084 rad/s, 90° |
| 0.672 | 2 s + 3 s | 0.263 rad/s, −55.2°, −19.0 dB (unstable) | 0.081 rad/s, 67.2°, 19.9 dB |
| 3.308 (25 %) | 2 s + 3 s | (4.1° without lags) | 0.278 rad/s, 21.1°, 6.1 dB |
| 1.448 (40 %) | 2 s + 3 s | (6.1° without lags) | 0.156 rad/s, 47.5°, 13.3 dB |
| 0.390 (85 %) | 2 s + 3 s | (11.8° without lags) | 0.048 rad/s, 76.3°, 24.7 dB |

Today's loop survives only because the twin has no lags; with them it
would oscillate until it hits the speed limits. A fixed PI is robust in
the middle of the range but thin at low speed, where `g` is large; hence
the scheduling below.

### 4. The controller

PI in velocity form, which cannot wind up because the clamp acts on the
output each tick:

```
u_k = clamp(u_{k−1} + Kc (e_k − e_{k−1}) + Kc (DT / Ti) e_k, floor, ceil)
```

Choose `Ti = τ`, cancelling the thermal pole, so `L(s) = Kc g / (τ s)` and
the closed loop is first order with time constant `τ_cl = τ / (Kc g)`.
Schedule the gain on the plant the twin already knows:

```
Kc(u) = clamp(Λ / ĝ(u), Kc_min, Kc_max),   Λ = 2  (τ_cl = 10 s)
ĝ(u)  = −(T_ss(u + δ) − T_ss(u − δ)) / 2δ,  δ = 0.5 %
```

computed from the engine's own steady-state function at the current speed.
With `Kc g = 2` everywhere, the loop has the same crossover (0.1 rad/s) and
about 62° of phase margin with the illustrative lags at every speed.
Where several temperatures compete (CPU, GPU, a drive, as in DCI-097),
keep today's rule of acting on the largest error; the scheduled gain uses
the `ĝ` of whichever part owns that error.

The energy cost of ringing follows from the fan law: for
`u = m + a sin θ`, the mean of `u³` is `m³ + 1.5 m a²`, so a swing of a
around m costs `1.5 (a/m)²` extra fan power while it lasts (3.3 % for the
`kill-a-fan` ring of 10 points around 67 %).

### 5. Evidence from the twin itself

The PI (fixed `Kc` 2.5 and 1.5, `Ti` 20 s, no scheduling, no lags) was
dropped into a copy of the R760 engine in place of the one-line update,
and every guided scenario was run:

| Scenario | Reversals, today → PI 2.5 | Fan kJ | Peak CPU °C | Throttle s |
|---|---|---|---|---|
| idle-to-full | 30 → 1 | 9.03 → 8.13 | 92.70 → 85.00 | 0 → 0 |
| fan-feedback | 42 → 2 | 39.59 → 37.31 | 92.78 → 90.19 | 0 → 0 |
| kill-a-fan | 44 → 2 | 13.77 → 12.77 | 92.78 → 87.15 | 0 → 0 |
| 350w-problem | 0 → 0 | 134.05 → 133.55 | 98.10 → 98.14 | 54 → 23 |
| recirculation | 57 → 5 | 1.86 → 1.66 | 87.19 → 87.87 | 0 → 0 |
| psu-sweet-spot | 39 → 1 | 1.01 → 1.02 | 87.19 → 85.00 | 0 → 0 |
| altitude | 35 → 1 | 13.24 → 12.40 | 93.12 → 85.00 | 0 → 0 |

With `Kc` 1.5 the reversals are the same and fan energy falls slightly
further (for example `kill-a-fan` 12.51 kJ), at a peak CPU 0.7 °C higher.
`recirculation` peaks 0.7 °C higher under the PI because the PI does not
overshoot on fan speed; its death spiral still ends in shutdown.

## Proposed design

1. **`twinkit/fancontrol.py`** (pure): `FanLoop` dataclass (`mode`
   `"integral"` or `"pi"`, `kc_min`, `kc_max`, `lam`, `ti_s`), state
   `e_prev`, and `step(u_prev, err, g_hat, floor, ceil) -> u`. Plus
   `loop_poles(K, g, tau, dt)` and `margins(...)` helpers used by tests and
   by an Explain entry.
2. **R760Thermal first.** Extract `t_cpu_ss` and `t_gpu_ss` into a pure
   function of rpm so `ĝ` can be taken by central difference; add constant
   `fan_controller` (default `"integral"`, today's trace) and the PI
   constants, labelled as estimates.
3. **A guided scenario, "why the fans hunt".** Kill a fan at 180 s under
   both controllers and show the two speed traces, the predicted 19.5 s
   period, the 152 s envelope and the fan energy each spends.
4. **Then the other four engines**, each behind the same constant, each
   with its own `τ` and its own `ĝ`.
5. **Flip the default** to `"pi"` in one commit per twin once John agrees,
   regenerating golden digests and lab answers and rewording the "still
   hunting" UI line and the course's t+240 s advice.

## Implementation steps

1. Write `docs/spec_fan_loop.md`: the derivation of `det A = 1 − a`, the
   real-pole bound, the continuous check, the margin table and the
   scheduling rule, each re-derived independently.
2. `twinkit/fancontrol.py` with tests: the determinant identity for
   random `K, g, τ`; the measured ring period in `kill-a-fan` within 10 %
   of `loop_poles`; PI step response first order within 5 % of
   `τ / (Kc g)` on the linearised plant.
3. Refactor R760Thermal's steady-state functions out of the tick loop with
   the trace byte-identical (golden digests unchanged).
4. Wire `fan_controller = "pi"` and pin the evidence table above for the
   PI rows.
5. Add optional `sensor_lag_s` and `fan_lag_s` (default 0) so the margins
   table can be shown live; test that with 2 s and 3 s the integral mode
   rings without decaying while the PI settles.
6. The guided scenario, Explain entry and README section.
7. Repeat steps 3 and 4 for PhysicsCompute, PhysicsMX7000, PhysicsClient
   and PhysicsXR.

## Acceptance criteria

- The docs derive, and a test checks, that the integral loop's pole
  modulus is `√(1 − DT/τ)` independent of `fan_kp`.
- The R760 `kill-a-fan` ring period is predicted within 10 % from the
  engine's own `ĝ`.
- Under `"pi"`, every R760 guided scenario has at most 5 speed reversals,
  no scenario's fan energy rises by more than 1 %, and the `350w-problem`
  throttle time is at most 25 s.
- With 2 s sensor and 3 s fan lags enabled, the PI stays stable with at
  least 45° of phase margin at every speed from the floor to 100 %.
- With `fan_controller = "integral"` every existing trace and golden
  digest is unchanged.

## Effort estimate with reasoning

XL, **Deep reasoning**, about 400k to 700k tokens: the derivation must be
re-done and checked independently, the steady-state extraction must be
proved trace-neutral in five engines, the scheduling has to be verified
across each engine's whole operating range, and every flip of the default
re-grades labs and re-pins digests. The code itself is short; the
verification is not.

## Risks

- Real iDRAC fan control uses fan tables, PID with per-sensor offsets and
  slew limits that Dell does not publish. The PI is a better controller
  for the twin's plant, not a claim about Dell's firmware; say so in the
  README.
- `ĝ` from the engine's own model is perfect knowledge a real controller
  does not have. Offer a fixed-gain PI (`Kc` 1.5) as the "realistic"
  setting if the scheduled one reads as too clever.
- Several lessons were tuned on today's traces (for example the
  `350w-problem` "pins fans and throttles only when warm"). Re-run every
  lab before the default flips.
- The lag values are illustrative; any statement about real hardware needs
  a cited fan spin-up time and sensor update rate.

## Status history

- 2026-12-07: Proposed. The five engines' fan updates, R760Thermal's
  `engine.py`, `constants.py`, `App.tsx` and `Learn/course.js` read on
  `add-ai-factory-twins` at `8a5be8a`. The baseline table comes from
  running the R760 twin's seven guided scenarios; `g`, the poles and the
  margins were computed with short scripts from the engine's own
  steady-state formula; the PI rows come from a patched copy of the engine
  run on the same scenarios. Nothing in the repo was changed.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/fancontrol.py, app/fanloop.py, FanLoopPanel.tsx and fanLoop.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
