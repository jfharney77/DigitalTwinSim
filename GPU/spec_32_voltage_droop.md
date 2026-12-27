# spec_32 — Voltage droop: the edge where the lanes wake (DCI-118)

Status: built 2026-12-10. Code: `backend/app/pdn.py` (pure), the ladders in
`backend/app/profiles.py` (`PDN`, `PDN_SOURCES`), `POST /api/pdn`,
`GET /api/pdn/ladders`, `Workload.pdn` → `Summary.pdn`, the droop strip
(`frontend/src/components/DroopStrip.tsx`, deep link `#droop`). Tests:
`backend/tests/test_pdn.py`. Independent re-computation:
`scripts/gpu_pdn_tables.py` (hand-written equations, fourth-order
Runge-Kutta, whole-run bisection; about 45 s).

Every ladder constant and every rail voltage is illustrative. The
conclusions (step against ramp, ramp against guardband, the stretcher's
trap) are the twin's reasoning on those constants, not facts about a part.

## 1. The circuit

A ladder of LC stages, regulator first, die last. Stage k: series inductance
`L_k` with resistance `R_k` into a node whose capacitor `C_k` has series
resistance `r_k`. The die draws `u(t)` from the last node. With inductor
currents `i_k` and capacitor voltages `c_k` (deviations from the operating
point):

```
v_k = c_k + r_k (i_k − out_k)          out_k = i_{k+1}, or u at the die
L_k di_k/dt = v_{k−1} − R_k i_k − v_k  (v_{−1} = 0: the regulator's set point)
C_k dc_k/dt = i_k − out_k
```

Linear and time-invariant. At rest after a step of ΔI the capacitors carry
nothing, so `v_die = −(ΣR_k) ΔI`: the load line, which regulators set on
purpose (adaptive voltage positioning). The dynamic budget is what the band
leaves:

```
ΔV_dyn = ε V − R_tot ΔI     (H100: 40 mV − 27.46 mV = 12.54 mV at ΔI = 686.4 A)
```

The three droops come from the three stages: the die capacitance against
the package inductance rings fastest (the first droop, 50–150 MHz in Das,
"Power Delivery Networks 101", Arm Research 2018), the package and board
next (1–10 MHz), the regulator stage last. Source:
https://developer.arm.com/community/arm-research/b/articles/posts/power-delivery-networks-101

## 2. One stage, a step

Lossless (`r = R = 0`), a step ΔI at t = 0: `L di/dt = −v`, `C dv/dt = i − ΔI`
gives `v'' + ω² v = 0` with `v(0) = 0`, `v'(0) = −ΔI/C`, so
`v(t) = −ΔI Z sin ωt`, `Z = √(L/C)`, `ω = 1/√(LC)`. Peak `ΔI Z` at a quarter
period. With damping ζ = r/(2Z), the first peak is close to
`ΔI Z exp(−ζ (π/2)/√(1 − ζ²))`: 337.6 mV for the H100 die stage alone
(ζ = 0.158; DCI-118 wrote 336 with ζ rounded to 0.16), against 342.9 mV from
the full ladder. `test_damped_single_stage_estimate_is_close_to_the_ladder`.

## 3. One stage, a ramp: |v| ≤ min(ΔI Z, 2 L ΔI / t_r)

Current rising linearly from 0 to ΔI over `t_r` is the step response
integrated: `u(t) = (ΔI/t_r) ∫₀^t H(t − τ) dτ` on the ramp. By superposition
(lossless stage):

```
t ≤ t_r:  v(t) = −(ΔI Z/(ω t_r)) (1 − cos ωt)
t > t_r:  v(t) = −(ΔI Z/(ω t_r)) (cos ω(t − t_r) − cos ωt)
```

The first is at most `2 ΔI Z/(ω t_r)`. The second is
`(2 ΔI Z/(ω t_r)) sin(ω t_r/2) sin(ω t − ω t_r/2)`, amplitude
`ΔI Z |sin(ω t_r/2)|/(ω t_r/2)`, which is at most `ΔI Z` (|sin x| ≤ x) and at
most `2 ΔI Z/(ω t_r)` (|sin| ≤ 1). Since `Z/ω = √(L/C) √(LC) = L`:

```
|v| ≤ min(ΔI Z, 2 L ΔI / t_r)
```

The capacitance drops out: a slow ramp is limited by the inductance alone,
`L di/dt` with a factor of 2 for the undamped ring. Inverted, the shortest
safe ramp for one stage on its own is `t_r ≥ 2 L_k ΔI / ΔV_dyn`: 109 ns
(die), 328 ns (board), 2,189 ns (regulator) on the H100 ladder.
`test_ramp_on_a_lossless_stage_obeys_the_two_l_over_t_bound` checks both the
bound and the exact peak (the larger of the two closed forms) on a grid of
L, C and t_r.

These are single-stage, undamped bounds. The coupled, damped ladder needs
184 ns: more than the die stage's bound, far less than the regulator's. The
twin shows the bisected answer, never a bound as the answer.

## 4. How the twin integrates

Exactly. The ladder plus two bookkeeping states — `z` with `z' = v_die` (the
running integral S of the response) and the input `u` with `u' = 0` — is an
autonomous linear system `y' = A y`, advanced by `y ← exp(A h) y` on a grid
of 0.05 ns to 300 ns, 0.5 ns to 6 µs, 10 ns to 120 µs and 250 ns to 600 µs.
`exp` is a pure-Python 8 × 8 matrix exponential: Parlett–Reinsch balancing by
powers of two (the ladder mixes 1/L ≈ 10¹² with 1/C ≈ 10²; without it the
squarings lost six digits), then scaling and squaring of a 24-term Taylor
series. Tested against a rotation, a Jordan block and a damped oscillator at
the die stage's scale.

Linearity does the rest. One unit-step response per ladder serves every
edge of every trace (scale by ΔI), and any linear ramp is
`v(t) = (S(t) − S(t − t_r))/t_r`, with S between grid points by cubic
Hermite (S' = v is known exactly at every grid point), evaluated on the grid
and on the grid shifted by t_r (where the ramp's end rings). The shortest
safe ramp is a bisection to 0.01 ns.

## 5. The H100 table (reproduced)

ΔI = 549.12 W / 0.80 V = 686.4 A.

| Ramp | Peak sag | Beyond load line | Sum-of-bounds check |
|---|---|---|---|
| step | 370.3 mV | 342.9 mV | 461.6 mV |
| 10 ns | 120.6 | 93.2 | 164.7 |
| 30 ns | 56.8 | 29.3 | 73.2 |
| 100 ns | 45.2 | 17.8 | 65.1 |
| 184.07 ns | 40.0 | 12.54 (the budget) | 49.8 |
| 300 ns | 35.8 | 8.3 | 49.2 |
| 1 µs | 33.9 | 6.4 | 49.2 |
| 3 µs | 31.1 | 3.7 | 36.6 |
| 10 µs | 28.5 | 1.0 | 30.2 |

`gpu_pdn_tables.py` (Runge-Kutta, no superposition) prints the same rows to
0.1 mV and 184.4 ns (its bisection stops at 0.5 ns). The coupled sag sits
below the check column on every row (`R_tot ΔI + max_k min(ΔI Z_k,
2 L_k ΔI/t_r)`), which is consistent, not a proof. The twin's own teaching
edge (96 W at N = 8, 120 A) sags 59.9 mV beyond the load line as a step.

## 6. Prices

Dynamic power goes with V², so holding the rail g higher at all times costs
`(1 + g/V)² − 1` of the dynamic power. A linear ramp brings the lanes up
evenly and loses `t_r/2` of full-die time per edge.

| Policy | Guardband | Dynamic power | Work at 1,000 full-die edges/s |
|---|---|---|---|
| step | 330.3 mV (41 % of V) | +99.6 % | 0 |
| 30 ns ramp + guardband | 16.8 mV | +4.2 % | 0.0015 % |
| 184 ns ramp | 0 | 0 | 0.0092 % |
| 300 ns ramp | 0 | 0 | 0.015 % |

The full-die step cannot be guardbanded on this ladder; a ramp of a few
hundred nanoseconds costs under 0.05 % of throughput. Shi and Li (Synopsys,
SOCC 2007) describe the same trade in power-gating wake-up: switch cells in
a daisy chain turn on gradually; too short a delay and the rush current is
large, too long and wake-up is slow.
https://www.synopsys.com/apps/docs/pdfs/sps/programmable_wakeup_soc07.pdf

## 7. The stretcher's trap, re-derived

A droop detector decides once per clock period (0.5 ns, illustrative) and,
when the die voltage is more than 20 mV below the demanded load line, halves
the clock and with it the current the die draws until the next decision.
Between decisions the current is constant, so each period is advanced
exactly by `exp(A · 0.5 ns)`: the switching rule acts on the true voltage at
its decision instants. That is the event-driven integration DCI-118 asked
for; there is no integration grid left to blame.

- **Naive release** (full clock the first period the voltage is back above
  the trip point): the step's sag falls from 342.9 to 156.6 mV beyond the
  load line, and then it never settles. The reason is exact and short: a
  restore is a new edge of ΔI/2, and the die capacitor's ESR passes a
  current step straight to the die node, so the voltage falls
  `r_die ΔI/2 = 0.2 mΩ × 343 A = 68.6 mV` within the period, more than the
  20 mV trip margin. The detector trips again at the next decision, every
  time: 39,996 trips in 40 µs, the clock alternating and averaging 75 %. 
  **Deviation from DCI-118:** its fixed-grid run saw chatter "for about
  20 µs"; exact integration shows a limit cycle that does not end on this
  ladder while the ESR step exceeds the trip margin.
- **Hysteresis and a ramped release** (restore only 10 mV above the trip,
  then raise the clock in equal steps over the die stage's own bound,
  `2 L_die ΔI/ΔV_dyn` = 109 ns, holding while the voltage sits between the
  thresholds): 2 trips, settled at 140 ns, 35 ns of work lost.

The stretcher protects timing by slowing the clock while the voltage is
low; the twin does not model whether the logic tolerates 157 mV at half
clock. It shows that the release, not the trip, is where a stretcher goes
wrong.

## 8. Implementation notes (deviations from DCI-118)

- **No `GpuProfile.pdn` field and no `SimState` fields.** The ladders live in
  `profiles.PDN` beside their reasoning, and the per-state numbers ride in
  `Summary.pdn.edges` keyed by state index. A profile field would change the
  profile every response echoes, and new `SimState` fields would change
  every trace's bytes; this way every earlier answer is byte-identical
  (`scripts/golden.py --check GPU` moved only by the new
  `GET /api/pdn/ladders` route). `Workload.pdn`, `pdnRampNs` and
  `pdnStretch` leave the echoed workload when at their defaults.
- **Edges are priced from rest.** A trace's states are illustrative cycles,
  not nanoseconds, so each power change is taken as the first after a
  settled stretch. Falls overshoot by the same amount (linearity) and are
  recorded with negative amps.
- **The four other ladders are the H100 ladder resized** to each die's
  full-die current and an illustrative rail (0.80 V datacenter, 0.90 V
  consumer) at the same target-impedance ratio: every impedance by
  `(V/0.8)/(ΔI/686.4)`, C by its inverse. Resonances stay put and a full-die
  edge sags the same fraction of the rail on every die. They differ in amps,
  not in the lesson; a ladder with any further difference would be invented
  information.
- **The full-die edge is a labelled what-if** (`POST /api/pdn`), never
  something a trace does. The strip says so.
- **The three-beat tour** is three buttons on the strip (the step, the ramp,
  the guardband bill), each setting the ramp and a caption, not a
  `TourPlayer` tour: GPU's `#tour` is the spec_18 CUDA lesson tour.
- **Sources read:** Das (Arm Research) for the three-droop picture and its
  bands; Shi and Li (Synopsys) for gradual wake-up as the rush-current fix.
  No vendor publishes a GPU's core voltage or PDN; every ladder constant
  stays illustrative.
