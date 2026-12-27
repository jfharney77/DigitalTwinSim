# A breaker that remembers (DCI-113)

Behind `RackConfig.breaker_model` (`"i2t"` by default, today's accumulator,
so every existing trace is unchanged). Code: `twinkit/breaker.py` and the
breaker block of `engine.simulate`. Tests: `twinkit/tests/test_breaker.py`,
`backend/tests/test_breaker_thermal.py`.

## Model

x = I/In. Bimetal: tau1 theta1' = a x^2 - theta1. Housing: tau2 theta2' =
(1 - a) x^2 - theta2. Trip when theta1 + theta2 >= k^2, or at once when x >= m.
Steady theta = x^2, so k is the ultimate tripping current. Each tick the
engine applies the exact update theta_i <- s_i x^2 + (theta_i - s_i x^2)
e^(-1 s / tau_i), then checks the line.

At constant x: theta(t) = x^2 - d1 e^(-t/tau1) - d2 e^(-t/tau2), with d_i each
body's distance below its share. theta'(t) = d1/tau1 e^(-t/tau1) +
d2/tau2 e^(-t/tau2); the ratio of the two terms is monotone in t, so theta'
changes sign at most once, at t* = ln(-(d1/tau1)/(d2/tau2)) / (1/tau1 - 1/tau2).
So:

* d1, d2 >= 0: theta rises to x^2; it crosses k^2 iff x > k (bisection).
* d1 < 0 < d2: falls to a minimum at t*, then rises to x^2; crossing iff x > k,
  on the rising branch.
* d1 > 0 > d2: rises to a maximum at t*, then falls; crossing iff theta(t*) >=
  k^2, bisected on [0, t*]. This is the "first crossing" case (a hot bimetal
  over a cool housing) and is tested against a 0.01 s Euler run.
* both <= 0: falls; never.

This replaces the spec's suggested grid search with the exact turning point.
`trip_eta` is the live `tripEtaS`; on every tick of every constant-current
test run, t + ETA equals the simulated trip tick within one tick.

## Constants and the IEC bands

IEC 60898-1 (Schneider Electric FAQ FA369327, read 2026-12-10): conventional
non-tripping current 1.13 In, conventional tripping current 1.45 In,
conventional time 1 h, at a 30 degC reference. The FAQ gives no cold/hot
starting conditions and no 2.55 In test; Eaton's MCB curve sheet (read the
same day, labelled IEC/EN 61009) annotates 2.55 In at 1 to 60 s for In below
32 A. The standard's own table was not read, so the 2.55 In point is not
tested (the model gives 37 s from cold, inside Eaton's annotation).

The twin's estimate, a = 0.4, tau1 = 40 s, tau2 = 1,200 s, k = 1.3:

* 1.13 In from cold: steady theta 1.2769 < 1.69, never; 1.2388 after 1 h.
* 1.45 In: 1,341 s from cold; 309 s from the 1-hour 1.13 In state.
* Any k between 1.13 and 1.45 satisfies the steady conditions; 1.3 is near the
  middle, which is why 1.33 In lands near an hour.

## Tables (pinned within 1 s)

| I / In | today's i2t (cold) | cold | from 88.7 % | from 99 % |
|---|---|---|---|---|
| 1.01 to 1.25 | 2,985 to 106 s | never | never | never |
| 1.33 | 78 s | 3,119 s | 2,412 s | 2,150 s |
| 1.40 | 62 s | 1,766 s | 1,149 s | 934 s |
| 1.45 | 54 s | 1,341 s | 778 s | 588 s |
| 2.00 | 19 s | 106 s | 42 s | 32 s |
| 3.00 | 7 s | 23 s | 12 s | 9 s |

The spec's "from 89 %" column is HEAVY_PHASE's 88.73 %; at exactly 89 % the
closed form gives 2,406 / 1,144 / 774 s. `breaker-math` under `"thermal"`
trips at t = 2,496 s, 2,376 s after the step (i2t: t = 197).

Pulse rows (`pulse_orbit`, checked against the exact step run to its orbit):
mean / RMS / peak / ripple 0.887 / 0.948 / 0.987 / 0.1781; 1.109 / 1.158 /
1.452 / 0.2227; 1.109 / 1.158 / 1.349 / 0.0155; 1.234 / 1.262 / 1.701 /
0.2770, as the spec.

## In the twin

`breakerTheta` (theta / k^2), `tripEtaS` (None: never at this current),
`meanAmps60s`, `rmsAmps60s` per phase; `Summary.worstBreakerTheta`,
`firstTripS`, `meanOverContinuous`, `rmsOverContinuous`. The thermal model
starts each breaker settled at `breaker_preload_pct` of rating, or at its
t = 0 current when that is None. Validation rule `breaker-rms` judges the 80 %
rule on the worst 60-second RMS beside the mean. The default stays `"i2t"`
and `breaker-math` keeps its narration until the owner chooses.

Not modelled: ambient (IEC calibrates at 30 degC; no maker's derating table
read), reset refusal while hot, UL 489 curves.
