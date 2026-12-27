# Harmonics and the neutral (DCI-088)

Behind `RackConfig.harmonics` (`"off"` by default, so every existing trace is
unchanged). Code: `twinkit/harmonics.py` (spectra, complex per-order neutral,
THD, true PF, K-factor, time-domain synthesis) and `engine.harmonic_profile` /
the instruments block of `engine.simulate`. Tests:
`twinkit/tests/test_harmonics.py`, `backend/tests/test_harmonics.py`.

## Model

Each phase x in {A, B, C} draws odd harmonics h = 1..39:

    i_x(t) = sum_h sqrt(2) I_x,h sin(h (wt - theta_x) - phi_h),  theta_x = 0, 2pi/3, 4pi/3

with I_x,h = r_h I_x,1. One supply type on every phase means one phi_h on
every phase, so phi_h factors out of each order's neutral sum.

    I_N,h = | sum_x I_x,h e^(-j h theta_x) |,   I_N,rms = sqrt(sum_h I_N,h^2)

The second identity is Parseval: different orders are orthogonal over a
cycle. `test_parseval_time_domain_rms_matches_the_spectrum` checks it with
`synth` against the spectral RMS (1e-6).

## The three facts, with proofs

**Fact 1 (triplens add).** For h = 3m, h theta_x = 2 pi m x, a whole number of
turns, so every term has angle 0 and I_N,h = I_A,h + I_B,h + I_C,h; balanced,
3 I_h.

**Fact 2 (the rest cancel when balanced).** For h not a multiple of 3, the
three factors e^(-j h 2 pi x / 3) are the three cube roots of unity (h = 1 mod
3 gives them in order, h = 2 mod 3 reversed, the negative sequence), which
sum to zero. Unbalanced, the length of the sum is
sqrt(((a-b)^2 + (b-c)^2 + (c-a)^2) / 2) applied to the h-th amplitudes, the
same closed form as `engine.neutral_current` (the conjugate in the negative
sequence does not change a length). This is what the engine evaluates, and
`test_engine_neutral_is_the_complex_sum_on_every_tick` checks it against the
complex sum on every tick.

**Fact 3 (how far it climbs).** In the time domain i_N = i_A + i_B + i_C, so by
Cauchy-Schwarz I_N,rms <= 3 I_ph (a pure third reaches it). A capacitor-input
rectifier conducts a positive pulse near 90 degrees and a negative one near
270 degrees of its own voltage; across three phases that is six pulses 60
degrees apart. Narrower than 60 degrees, no two overlap, all cross terms in
mean(i_N^2) vanish, and I_N,rms^2 = sum_x I_x,rms^2 = 3 I_ph^2: the neutral
carries sqrt(3) x a phase current. Re-computed (36,000 samples per cycle,
sampled at bin centres): 1.7321 at 30, 50 and 59 degrees, 1.464 at 70, 1.000
at 90 and 0.000 at 120 degrees. **Differs from the spec:** it quotes 1.4641,
1.0002 and 0.016; the last two are discretisation artefacts of its script. At
exactly 120 degrees the six pulses tile the cycle with alternating signs that
cancel sample for sample, so the neutral is exactly zero.

## Power factor and K-factor

True PF = cos phi_1 x I_1 / I_rms = cos phi_1 / sqrt(1 + THD^2). The engine
holds each phase's RMS current at W / (V x PF), today's value, by setting
cos phi_1 = PF x sqrt(1 + THD^2). If that exceeds 1 the profile is more
distorted than the twin's PF allows: the engine draws it at cos phi_1 = 1
(the harmonic readouts use the profile's own currents), keeps the phase
meters and breakers on PF, and validation rule `harmonics-pf` says so.

K = sum_h (I_h / I_rms)^2 h^2, per Wikipedia "K-factor (electrical
engineering)" (read 2026-12-10), which normalises to the rated RMS load
current; normalising to the actual RMS, as here, gives the K of the waveform
itself. The article cites neither UL 1561 nor IEEE C57.110, and the standards
themselves were not read. A sine gives K = 1.

## Profiles

* `class-d-limit`: IEC 61000-3-2 Class D, mA per watt (3: 3.40, 5: 1.90,
  7: 1.00, 9: 0.50, 11: 0.35, 13: 0.29 ... 39: 0.09) and the absolute caps
  (2.30, 1.14, 0.77, 0.40, 0.33, 0.21, 0.15, 0.13 ... 0.05 A), read from the
  Wikipedia article "IEC 61000-3-2" on 2026-12-10. The article says the tables
  come from the 2005 + A1:2008 + A2:2009 edition, now obsolete (the 2018 fifth
  edition was not read), and rounds the standard's 3.85/h to two decimals;
  the twin uses the article's values, which is what reproduces the spec's
  tables (3.85/h moves THD to 94.8% and K to 14.07). As ratios to I_1 the
  per-watt limit is (mA/W) x V x cos phi_1 / 1000, independent of watts. The
  caps are per supply; below 530 W the article's rounded caps never bind, so
  the per-watt shape is the limit for a small supply. The 75-600 W Class D
  scope is not stated in the article and is an estimate. This is the most a
  compliant small supply may draw, never "what your PSU draws".
* `pf-consistent`: the same shape scaled by s so the true PF is the twin's
  0.98 with cos phi_1 = 1: s x THD_D = sqrt(1/0.98^2 - 1), s = 0.2144, THD
  20.3%, K 2.07. It invents no spectrum; it spreads the distortion the twin
  already asserts over the standard's proportions.
* `datasheet`: not shipped. No Dell or PSU-maker spectrum was read.

## Worked tables (re-computed by the tests)

Balanced, 600 W a phase, 230 V, cos phi_1 = 1, Class D shape x s
(`test_the_balanced_table`, to 3 decimals):

| s | THD | true PF | I_phase (A) | I_N (A) | I_N / I_phase | K |
|---|---|---|---|---|---|---|
| 1.0 | 94.7 % | 0.726 | 3.593 | 6.221 | 1.732 | 13.73 |
| 0.5 | 47.3 % | 0.904 | 2.886 | 3.110 | 1.078 | 5.93 |
| 0.25 | 23.7 % | 0.973 | 2.681 | 1.555 | 0.580 | 2.43 |
| 0.1 | 9.5 % | 0.996 | 2.620 | 0.622 | 0.237 | 1.24 |
| 0 | 0 | 1.000 | 2.609 | 0 | 0 | 1.00 |

`pf-consistent`, from the engine's trace (`test_the_pf_consistent_table`):

| Phase W A / B / C | I_phase (A) | I_N today | I_N RMS | fundamental / 3rd |
|---|---|---|---|---|
| 700 / 600 / 700 | 3.11 / 2.66 / 3.11 | 0.44 | 1.545 | 0.435 / 1.458 |
| 600 / 600 / 600 | 2.66 each | 0 | 1.334 | 0 / 1.312 |
| 1000 / 1000 / 1000 | 4.44 each | 0 | 2.223 | 0 / 2.187 |
| 2000 / 1000 / 1000 | 8.87 / 4.44 / 4.44 | 4.44 | 5.284 | 4.348 / 2.916 |

`neutralAmps` keeps its meaning (the fundamental from phase RMS, today's
number); `neutralFundamentalAmps` uses I_1, 2% lower in the last row (4.348
against 4.44 A), because with harmonics on the phase RMS includes them.

## Limits

Mixed supply types on one phase have different phi_h; the per-order sum then
lies between the phasor sum (same type) and the arithmetic sum, and the twin
reports the same-type case. No breaker watches the neutral; the `neutral`
warning is about conductor heating.
