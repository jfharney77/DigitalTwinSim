# DCI-113 A breaker that remembers in PhysicsRackPower: a two-body thermal model inside IEC 60898-1's bands, so 110 % holds for an hour, 133 % takes about forty minutes from warm, and a pulsing GPU load is judged by its RMS, not its mean

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-08

## Summary

PhysicsRackPower trips its breakers with a one-line accumulator: above
rating, `heat += (I/In)² − 1` per second; at or below rating, `heat -= 1`
per second; trip at 60. That curve is far faster than the product standard
allows. IEC 60898-1, which the twin's 230/400 V feed implies, says a
breaker must carry 1.13 In for an hour without tripping and must trip at
1.45 In within an hour. The twin's breaker trips at 110 % in 4.8 minutes,
at 113 % in 3.6 minutes, and even at 101 % in 50 minutes. Its `breaker-math`
scenario, a step from 89 % to 133 %, trips 78 s later; a breaker inside the
standard's bands, started warm from 89 %, plausibly holds for tens of
minutes. The accumulator also forgets: below rating it cools at a fixed
rate towards zero, so a breaker that has carried 99 % all day starts an
overload as cold as a new one.

This item replaces the accumulator with a physically grounded thermal model
of the breaker's bimetal and its housing: two first-order bodies heated by
I², a trip when their combined rise crosses a threshold, constants chosen
inside IEC 60898-1's bands and labelled as the twin's until a manufacturer's
curve is transcribed. The closed form gives a live "time to trip" on every
tick. Three lessons follow that the twin cannot teach today: preload
matters (the same overload trips sooner from warm), the breaker judges
current by its heating effect (RMS), not by the mean that a power meter
reports, and the 80 % planning rule should be applied to RMS current for a
load that pulses.

## Motivation

- The twin's own guided question ("at 110 % of rating, roughly how long
  would the breaker have held?") has, under the standard, the answer "at
  least an hour, probably indefinitely", not "minutes". A lesson that teaches
  the wrong curve shape is worse than no curve.
- GPU training loads pulse with compute and communication phases. A rack
  that meters at 89 % mean can heat its breaker like a 95 % steady load.
  That is the practical lesson for the repo's AI-factory story.
- Every constant here is either from a cited standard or explicitly the
  twin's estimate, matching the repo's sourcing discipline.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`:

- `PhysicsRackPower/backend/app/engine.py` (`DT = 1.0` s). Per phase, per
  tick: `amps = phase_w / (volts * pf)`; trip instantly at
  `breaker_magnetic_multiple * rating`; above rating
  `trip_heat[p] += (overload² − 1) * DT` and trip at `breaker_i2t_threshold`;
  otherwise `trip_heat[p] = max(0, trip_heat[p] − DT)`.
- `PhysicsRackPower/backend/app/constants.py`: `phase_voltage_v` 230,
  `power_factor` 0.98 (estimate), `breaker_continuous_fraction` 0.80 (NEC
  210.19/210.20), `breaker_i2t_threshold` 60 (estimate),
  `breaker_magnetic_multiple` 5 (estimate, C curve 5 to 10 x).
- `PhysicsRackPower/backend/app/presets.py`: `HEAVY_PHASE` is four 800 W
  boxes on one 16 A phase (14.20 A, 88.7 %); guided scenario `breaker-math`
  steps all four to 1,200 W at t = 120 s (21.30 A, 133.1 %), narrated as
  tripping "roughly 80 seconds later" with the formula
  `(1.33² − 1)·t ≥ 60 → trip ≈ t+78 s`; the explainer `breaker-trip` states
  `heat += (I/I_rated)² − 1 per second`.
- `PhysicsRackPower/README.md` lesson 2 ("Breaker math") and the anatomy
  text describe "a simplified thermal-magnetic I²t curve".
- Nothing in the twin reports RMS current, time to trip or breaker
  temperature.

## Sources

- Schneider Electric FAQ FA369327 ("Characteristics of the inverse
  time-delay over-current opening releases at the reference temperature of
  Acti 9 iC60 circuit breakers based on IEC 60898-1 and IEC 60947-2",
  last modified 2021-09-29), read 2026-12-08: IEC 60898-1 conventional
  non-tripping current 1.13 In, conventional tripping current 1.45 In,
  conventional time 1 h, tests at a 30 °C reference; manufacturers may
  define other reference temperatures (50 °C for Schneider's dual-standard
  MCBs).
- ABB, "What you need to know about miniature circuit breaker trip curves"
  (2021), read 2026-12-08: B trips magnetically at 3 to 5 In, C at 5 to
  10 In, D at 10 to 20 In.
- To read before building (not read here): IEC 60898-1's time-current table
  itself (the 2.55 In test and its time limits, and which tests start cold
  or hot), and one manufacturer's published C16 time-current curve to
  replace the twin's estimated constants.

## The model

### State and equations

Let x(t) = I(t)/In. The breaker has two thermal bodies, both in units where
a steady current x gives a combined rise of x²:

- the bimetal (fast): τ₁ dθ₁/dt = a·x² − θ₁
- the housing and terminals (slow): τ₂ dθ₂/dt = (1 − a)·x² − θ₂

The release trips when θ = θ₁ + θ₂ ≥ k² (thermal) or when x ≥ m (magnetic,
instant). In steady state θ = x², so the thermal release never trips for
x ≤ k: k is the "ultimate trip current" as a multiple of In.

Physical reading: I²R heating in the bimetal and contacts; the bimetal
bends with its own temperature, which sits on top of the housing's; heat
leaves each body in proportion to its rise (Newton cooling). Two bodies are
the smallest model that has both a fast response to large overloads and a
long memory of preload. One body cannot do both: fitting it to large
overloads makes it forget in minutes.

### Closed form at constant current

From (θ₁₀, θ₂₀) at constant x:

θ(t) = x² − (a·x² − θ₁₀)·e^(−t/τ₁) − ((1 − a)·x² − θ₂₀)·e^(−t/τ₂)

If both bodies start at or below their own shares (θ₁₀ ≤ a·x² and
θ₂₀ ≤ (1 − a)·x², which holds whenever the breaker was in equilibrium at a
lower current), both terms rise monotonically, so θ(t) is increasing and the
trip time t* solving θ(t*) = k² is unique; find it by bisection on
[0, horizon]. It exists if and only if x² > k². From cold, t*(x) is strictly
decreasing in x (∂θ/∂x > 0 at every t > 0), and at fixed x it is strictly
decreasing in either initial rise. Those two monotonicities become property
tests.

With one body (τ₂ → ∞ removed, a = 1): t* = τ·ln((x² − θ₀)/(x² − k²)), a
useful check on the code.

If a body starts above its share (for example the bimetal right after a
large overload has dropped back), θ(t) can first fall and then rise; the
time-to-trip then needs the first crossing, found by stepping in τ₁/10 and
bisecting the first bracket. The engine's own tick loop does not need the
closed form at all; the closed form is for the live ETA and the tests.

### Choosing constants inside the standard's bands

Constraints used (cited above): no trip within 1 h at 1.13 In from cold;
trip within 1 h at 1.45 In, here required from both cold and hot (after
1 h at 1.13 In); magnetic release at m = 5 (the twin's existing constant,
inside C's 5 to 10).

The twin's estimate: a = 0.4, τ₁ = 40 s, τ₂ = 1,200 s, k = 1.3 (k² = 1.69).

Checks:

- 1.13 In: steady θ = 1.2769 < 1.69, so it never trips. After 1 h from
  cold θ = 1.2388.
- 1.45 In from that hot state: trips in 309 s (< 3,600 s). From cold:
  1,341 s (< 3,600 s).
- Any k in (1.13, 1.45) satisfies the steady-state conditions; k = 1.3 is
  the middle of the band, which is why the 1.33 In case below lands so close
  to the line. That sensitivity is part of the lesson.

The 2.55 In point is not used until the standard's table is read; the model
gives 37 s from cold, which the build must check against that table.

### Tables (computed with a 0.1 s Euler simulation and checked against the closed form)

Trip time at constant current, 16 A breaker:

| I / In | Today's engine (cold) | Two-body, cold | Two-body, from 89 % steady | Two-body, from 99 % steady |
|---|---|---|---|---|
| 1.01 | 2,985 s | never | never | never |
| 1.10 | 285 s | never | never | never |
| 1.13 | 216 s | never | never | never |
| 1.25 | 106 s | never | never | never |
| 1.33 | 78 s | 3,119 s | 2,412 s | 2,150 s |
| 1.40 | 62 s | 1,766 s | 1,149 s | 934 s |
| 1.45 | 54 s | 1,341 s | 778 s | 588 s |
| 2.00 | 19 s | 106 s | 42 s | 32 s |
| 3.00 | 7 s | 23 s | 12 s | 9 s |
| 5.00 | instant | instant | instant | instant |

(Today's engine has no preload: its accumulator is 0 at or below rating,
so its three right-hand columns would equal its cold column.)

The `breaker-math` scenario (89 % for 120 s, then 133.1 %): today's engine
trips at t = 197 s; the two-body model, starting from 89 % equilibrium,
trips about 2,377 s after the step. Under the standard the true answer is
not pinned: 1.33 In lies between 1.13 and 1.45, so a compliant breaker may
trip in minutes or hold past an hour. The scenario's honest narration is
"between a few minutes and never, depending on the breaker's curve; this
twin's estimate is about 40 minutes", with the planning lesson unchanged:
the phase was over the 80 % line from the start.

### Pulsing loads: mean against RMS

For a square wave between x_hi (fraction D of the period P) and x_lo, a
first-order body with share s and time constant τ settles into a periodic
orbit with mean s·x̄² where x̄² = D·x_hi² + (1 − D)·x_lo² is the mean
square (RMS²), and peak-to-peak ripple

R(s, τ) = s·(x_hi² − x_lo²)·(1 − e^(−DP/τ))·(1 − e^(−(1−D)P/τ)) / (1 − e^(−P/τ)).

For P ≪ τ this is about s·(x_hi² − x_lo²)·D(1 − D)·P/τ. The two bodies'
peaks fall at the same instant (the end of the high phase), so the combined
peak is RMS² + (R₁ + R₂)/2 approximately, and exactly the maximum of the
summed orbit. The breaker trips on a sustained pulse train if and only if
that peak reaches k². A power meter that averages watts reports the mean x̄,
and mean ≤ RMS always (Jensen, since x² is convex), with equality only for a
steady load.

Checked against simulation (0.01 s steps, after settling), four 1-kW-class
boxes on 16 A:

| Pulse per box | Mean I/In | RMS I/In | θ peak, simulated | Ripple R₁+R₂, formula | Ripple, simulated |
|---|---|---|---|---|---|
| 1,100 / 500 W, 30 s / 30 s | 0.887 | 0.948 | 0.987 | 0.1781 | 0.1782 |
| 1,300 / 700 W, 30 s / 30 s | 1.109 | 1.158 | 1.452 | 0.2227 | 0.2227 |
| 1,300 / 700 W, 2 s / 2 s | 1.109 | 1.158 | 1.349 | 0.0155 | 0.0155 |
| 1,250 / 700 W, 90 s / 30 s | 1.234 | 1.262 | 1.701 | 0.2770 | 0.2770 |

The first row is the lesson: the same 89 % mean as `HEAVY_PHASE`'s steady
load, but the breaker runs at a peak rise of 0.987 against the steady
load's 0.787, about 25 % closer to the trip line, and its RMS current is
95 % of rating, over the 80 % planning line by 15 points where the meter
says 9. The last row trips (peak 1.70 > 1.69) after about 4,650 s; today's
engine trips that train in 65 s, and it never trips the 1,200 / 800 W,
60 s / 60 s train that heats the breaker to the same RMS as a steady 113 %.

### Ambient

IEC 60898-1 calibrates at 30 °C. A warmer enclosure pre-heats both bodies.
The model takes an `ambient_rise` added to θ in steady state, but the value
per °C must come from a manufacturer's derating table; until one is cited
it stays 0 and the twin says ambient is not modelled.

## Proposed design

### Data model

- `constants.py`: `breaker_fast_share` 0.4, `breaker_tau_fast_s` 40,
  `breaker_tau_slow_s` 1,200, `breaker_ultimate_multiple` 1.3, each marked
  estimated with the band it satisfies in its `source`;
  `iec_conventional_non_trip` 1.13, `iec_conventional_trip` 1.45,
  `iec_conventional_time_s` 3,600, not estimated, citing FA369327.
- `Config.breaker_model: Literal["i2t", "thermal"] = "i2t"` so every
  existing trace and golden digest is unchanged until John switches it.
- `SimState` per phase: `breakerTheta` (θ/k², 0 to 1 = trip),
  `tripEtaS` (closed form at the present current, `None` if it never trips),
  `rmsAmps60s` (RMS over the last 60 s window) beside the existing mean
  amps.
- `Summary`: worst `breakerTheta`, first trip time, and the RMS-based 80 %
  check result beside today's mean-based one.

### Algorithm, per tick and phase

1. Magnetic: trip if x ≥ m.
2. Thermal: exact update for a step of DT at constant x (no Euler error):
   θᵢ ← sᵢx² + (θᵢ − sᵢx²)·e^(−DT/τᵢ).
3. Trip if θ₁ + θ₂ ≥ k². A tripped breaker keeps cooling (x = 0), so a
   later "reset" event can refuse to close while θ is still high: that is
   physical and a good follow-up event.
4. ETA: the closed form with bisection (60 iterations), or the first-crossing
   search when a body is above its share.

### Lesson text

- `breaker-math`: re-narrated as above, at all three levels, once John has
  chosen `"thermal"`.
- New guided scenario `pulsing-gpus`: the first pulse row, showing a
  meter at 89 % and an RMS readout at 95 %, with the question "which number
  should the 80 % rule use?".
- The `breaker-trip` explainer: the two equations, the IEC bands as a
  shaded band on the curve, and today's curve beside it.

## Implementation steps

1. Read IEC 60898-1's time-current table (or a faithful national adoption)
   and one manufacturer's C16 curve and derating table; record page numbers.
   Re-fit (a, τ₁, τ₂, k) to the manufacturer's curve if one is read, keeping
   the IEC checks as tests.
2. Write `twinkit/breaker.py`: `step()`, `theta_at()`, `trip_eta()`,
   `pulse_orbit()` (the ripple formula), pure, with tests: the one-body closed
   form against simulation, the IEC checks above, both monotonicities as
   property tests, the four-row pulse table to 4 decimals, and the
   first-crossing case.
3. Wire `breaker_model = "thermal"` into PhysicsRackPower's engine with the
   new state fields; assert the existing golden traces are byte-identical
   under `"i2t"`.
4. Pin the constant-current table and the `breaker-math` trip time under
   `"thermal"`.
5. Add the `pulsing-gpus` scenario and the RMS check in `validation.py`
   (warn when RMS, not only mean, passes 80 %).
6. Draw `breakerTheta` as a thermometer and `tripEtaS` as a countdown on
   `PhaseMeters`; this can follow as its own visual item.
7. Ask John before switching the default and rewriting the narration.

## Acceptance criteria

- Under `"thermal"`, no constant current at or below 1.13 In trips within
  3,600 s from cold, and 1.45 In trips within 3,600 s from cold and from the
  1.13 In hot state.
- The constant-current table and the four pulse rows are pinned in tests and
  match the closed form within 1 s and 0.001 respectively.
- `tripEtaS` equals the simulated trip time within one tick for every
  constant-current scenario.
- Under `"i2t"` every existing golden digest is unchanged.
- Every new constant has a source string; the estimated ones say which
  standard band they were chosen inside.

## Effort estimate with reasoning

XL, deep reasoning (about 3 to 4 days, roughly 400k to 700k tokens). The
code is small; the cost is in getting the physics and the sourcing right:
reading the standard's full table and a manufacturer's curve, fitting four
constants to it without breaking the bands, proving and testing the
monotonicity and first-crossing cases, re-deriving the ripple orbit, and
rewriting three narration levels of two scenarios so that every number in
the text comes from the trace. Each of those needs an independent
re-computation pass.

## Risks

- Real curves are bands, not lines, and differ between makers. The twin
  must present its curve as one compliant example, never as "the" curve.
- North American rack PDUs often use UL 489 breakers, whose test points
  differ from IEC 60898-1. The twin's 230/400 V feed makes IEC the natural
  standard; say so, and do not quote UL figures without reading UL 489.
- Slowing the trip makes the `breaker-math` scenario less dramatic. The
  planning lesson does not depend on drama: the 80 % rule is about
  continuous heating, and the RMS scenario makes the point sharper.
- Changing the default changes the golden traces; that is John's call.

## Status history

- 2026-12-08: Proposed. `engine.py`, `constants.py`, `presets.py` and
  `README.md` read on `8a5be8a`. IEC 60898-1 conventional currents and time
  read on Schneider's FAQ FA369327; magnetic bands on ABB's trip-curve note.
  All tables computed with a short script: today's accumulator reproduced
  tick for tick (it gives the `breaker-math` trip at t = 197 s, matching the
  narration's t + 78 s), the two-body model by 0.1 s and 0.01 s Euler
  simulation, and every trip time and ripple checked against the closed
  forms.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/breaker.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
