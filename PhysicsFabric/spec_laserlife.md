# Which optic will fail, read from its laser (DCI-348)

What `backend/app/lanehealth.py` and `twinkit/laserlife.py` compute, why, what
was read for it, and where it differs from the catalog spec it was built from.
Every table here is produced by `tools/fabric_laser_tables.py`, which shares no
code with either module; `twinkit/tests/test_laserlife.py` and
`backend/tests/test_lanehealth.py` compare them.

    python3 tools/fabric_laser_tables.py

Nothing in this item touches the engine or the trace. It is served on its own
route, `GET /api/lanehealth`, and drawn under the Link health panel.

## 1. The setting

`linkreport.py` (DCI-033) is the receiver's view of a link: SNR margin, FEC,
frame loss, goodput, and a forecast of the days left. It cannot say what is
wearing out. This is the transmitter's view, from what a module reports about
itself: per-lane laser bias current, transmit power and module temperature,
beside the far end's receive power and margin.

One module type is modelled: a laser per lane, each under its own automatic
power control (APC), as in an EML-based FR4-class module. A silicon-photonics
module that feeds several lanes from one laser reports that laser once, and
the table in section 6 does not describe it.

## 2. Wear under power control

A module holds its light at P0 by raising the drive current. The relative rise
is taken as

    D(t) = ΔI/I0 = A · t_eq^m          t_eq = Σ Δt · AF(T)
    AF(T) = exp[(Ea/k)(1/T_ref − 1/T)]

with T_ref = 50 °C and Ea = 0.40 eV:

| Module temperature | 40 °C | 50 °C | 55 °C | 60 °C | 65 °C | 70 °C |
|---|---|---|---|---|---|---|
| AF | 0.63 | 1.00 | 1.24 | 1.54 | 1.89 | 2.31 |

A port at 65 °C wears 1.52 times as fast as one at 55 °C.

The driver can add a share h of the starting current (the headroom) before it
is at its ceiling. Until then the light is flat and so is the far end's
margin: wear is silent to the receiver.

## 3. Past the ceiling

With the current pinned at I0(1+h) and the laser needing I0(1+D),

    optical loss (dB) = 10 log10[(1+D)/(1+h)]            for D > h

and a PIN receiver limited by thermal noise loses 2 dB of electrical margin
per optical dB (SNR goes as power squared; a shot-noise-limited receiver
loses 1). Reaching the ceiling at t_s, with h = 0.5:

| Wear exponent m | 1 dB of light is gone at | after the ceiling | margin slope just after a 5-year ceiling | mean over the first optical dB |
|---|---|---|---|---|
| 0.5 (the twin's estimate) | 3.157 t_s | 2.157 t_s | 0.000793 dB/day | 0.000508 dB/day |
| 1.0 (linear, as both life tests read extrapolate) | 1.777 t_s | 0.777 t_s | 0.001585 dB/day | 0.001410 dB/day |

Derivation: (1+D)/(1+h) = 10^0.1 gives D = 0.8884; D ∝ t^m gives
t/t_s = (0.8884/0.5)^(1/m). The slope at the ceiling is
−2 · (10/ln 10) · m · h / ((1+h) · t_s). The tool gets the same numbers by
bisection on the wear law and a forward difference.

DCI-033's worked forecast falls 0.05 dB a day: 63 times faster than the
square-root law past a five-year ceiling, 32 times faster than the linear
one. A margin falling that fast is not gradual laser wear. With transmit power
flat it is the path if the far end's receive power is falling and the receiver
if it is not. That sentence is `forecastNote` on the new route, at five
reading levels.

## 4. Rapid degradation and the curvature test

A defective laser adds a term that accelerates after an onset:

    D(t) = A t^m + ((t − t_on)/τ)²        fails when the extra term reaches 0.3

The detector fits y = α + βx + γx² to the last 28 daily readings of corrected
bias and flags when γ/se(γ) > 5 on 3 consecutive days (se from the same
window, 25 degrees of freedom). `twinkit.laserlife` uses centred orthogonal
polynomials; the tool solves the 3 × 3 normal equations. On 48 series the two
statistics differ by at most 1.3e-12.

Seeded simulation (seed 3480): 400 defective lanes, onset uniform on days 60
to 200 of a one-year record, onset-to-failure lognormal with median 60 days
and log-sd 0.5; 400 healthy lanes; every lane also wears on the square-root
law toward a 20-year ceiling; one reading a day with Gaussian scatter σ.

| Window, z, K | σ | Caught | Missed | Warning days p10 / p50 / p90 | False alarms in 400 healthy lane-years |
|---|---|---|---|---|---|
| 21 d, 4, 1 | 0.5 % | 275 | 125 | 17 / 30 / 49 | 44 (110 per 1,000) |
| 28 d, 4, 3 | 0.5 % | 311 | 89 | 18 / 31 / 49 | 1 (2.5 per 1,000) |
| **28 d, 5, 3** | 0.5 % | **265** | 135 | 16 / **27** / 41 | **0** |
| 28 d, 4, 3 | 2.0 % | 91 | 309 | 3 / 9 / 18 | 1 |
| 28 d, 5, 3 | 2.0 % | 50 | 350 | 3 / 7 / 13 | 0 |

Scoring: a lane is caught when a run of K days completes at or after its onset
and before it fails; the warning is the failure day minus that day. No run
completed before an onset except on the single-day rule (15 of them, counted
apart). All 400 defective lanes fail inside the record.

The default rule catches 66.25 % with a median of 27 days. The acceptance line
is 65 %, so it passes by five lanes in 400; one binomial standard deviation
is 9.5 lanes. Treat "about two in three" as the finding, not the second digit.
Quadrupling σ takes the catch from 265 to 50, which no tuning recovers.

## 5. Temperature correction

Bias moves with temperature even with no wear, roughly as exp(T/T0). Each
reading is corrected to T_ref,

    I_corr = I · exp[−(T − T_ref)/T0_eff]

with T0_eff fitted per lane by regressing ln I on T over its first 14 days.
The seven lanes were generated with T0 = 60 K, a ±4 °C daily swing, a ±1.5 °C
weekly one and 0.4 % noise per reading; the fits return 59.8 to 61.8 K and the
daily corrected reading is steady to 0.17 to 0.35 %, inside the 0.5 % the
detector table assumes.

## 6. Localization

Trends of four signals, each `flat`, `down` or `up` against a dead-band from
its own scatter (4 standard errors of a Theil-Sen slope, never less than
0.03 dB); bias is `flat`, `up` (significant and either 2 % over the record or
half the headroom used), `curving` (the detector fired) or `pinned` (at the
ceiling).

| Corrected bias | Transmit power | Far-end receive power | Far-end margin | Cause |
|---|---|---|---|---|
| flat | flat | flat | flat | healthy |
| up | flat | flat | flat | wearing |
| pinned | flat | flat | flat | wearing (at the ceiling, light not yet moving) |
| curving | flat | flat | flat | rapid |
| curving | down | down | flat or down | rapid (late) |
| pinned | down | down | flat or down | past headroom |
| flat | flat | down | flat or down | path loss |
| flat | flat | flat | down | receiver |
| anything else | | | | unexplained |

`test_no_verdict_contradicts_the_physics_on_any_of_the_108_patterns` walks all
4 × 3 × 3 × 3 combinations: a bias that is not flat is never path loss or
receiver; a flat bias is never a swap; transmit power falling while the far
end sees the same light, light falling with the bias below its ceiling, and
anything going up are all unexplained.

## 7. What to do

A planned swap drains the link first and loses no job. With p the chance of
failing before the next chance to swap, swap if

    p · (C_job + C_emergency) > C_labour + C_module · r

Example, all illustrative: 1,024 GPUs losing 25 minutes at $2.50 a GPU-hour is
$1,067; emergency $150; labour $150; module $1,200; r = 0.05. p* = 210/1,217
= 0.1726.

A swap can only be planned for the next window (14 days, estimate). So a lane
likely to fail before it (p > p*) is drained now; one likely to fail before
the window after that is swapped at the next one; otherwise it is watched.
Path loss is cleaned and never swapped.

## 8. The seven lanes

| Lane | Made as | Read as | Action | Deciding numbers |
|---|---|---|---|---|
| healthy | 200-year ceiling | healthy | none | bias +0.9 %, 7 % of headroom |
| wearing | 65 °C port, 4-year ceiling, 2.5 years old | wearing | watch | bias +3.7 %, 87 % of headroom, exponent fitted 0.495 |
| rapid | onset day 118, fails 80 days later | rapid | swap in the next window | curvature 8.6, flagged day 137, 20 days left (true: 19) |
| past-headroom | 3-year ceiling, 3.3 years old, thin margin | past headroom | watch | Tx −0.10 dB, margin slope predicted 0.0011, measured 0.0012 dB/day, 482 days to the drain line |
| path-loss | 0.025 dB/day optical from day 160 | path loss | clean | Rx −0.57 dB, margin −1.19 dB, 13 days to the drain line |
| receiver | 0.01 dB/day electrical from day 100 | receiver | watch | Tx and Rx flat, margin −0.28 dB |
| two-things | wearing and path loss together | unexplained | watch | bias up with receive power down |

The past-headroom lane is the second worked example the spec asked for: its
slope comes from section 3, not from a contaminated connector, and it is 45
times slower than DCI-033's forecast.

## 9. Fleet wear-out (seed 348)

8,192 lanes; ceiling life at 50 °C lognormal, median 20 years, log-sd 0.8;
a quarter of ports at 65 °C, the rest at 55 °C; sudden failures 0.5 % a year.

| Fleet age | Past the ceiling (expected) | Reach it in the next 30 days | Hot ports among those past it | Sudden failures in 30 days |
|---|---|---|---|---|
| 1.5 y | 21 (24.3) | 4 | 15 of 21 | 3.36 |
| 3.0 y | 213 (228.4) | 22 | 131 of 213 | 3.36 |
| 4.0 y | 466 (482.1) | 31 | 229 of 466 | 3.36 |

Flagging "reaches the ceiling within 30 days" from a square-root fit through
the install baseline (flag when the probability exceeds p*):

| Fleet age | History | σ | p* = 0.05 (flag, true, false, missed) | p* = 0.3 |
|---|---|---|---|---|
| 3.0 y | 90 d | 0.5 % | 23, 22, 1, 0 | 20, 19, 1, 3 |
| 3.0 y | 90 d | 2.0 % | 34, 21, 13, 1 | 22, 18, 4, 4 |
| 4.0 y | 180 d | 0.5 % | 32, 31, 1, 0 | 30, 30, 0, 1 |
| 4.0 y | 180 d | 2.0 % | 43, 31, 12, 0 | 30, 27, 3, 4 |

Reaching the ceiling is predictable from a sound trend, and by section 3 it is
not what takes a link down.

## 10. What was read on 2026-12-19, and what stays an estimate

| Source | What it settled |
|---|---|
| OIF CMIS 5.2 (`oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf`), section 8.10.4 | Media lane monitors: Tx bias (LSB 2 µA times a multiplier), Tx power and Rx power (LSB 0.1 µW). Bias within ±10 % of nominal, power within ±3 dB. Nothing on stability over time. |
| SNIA SFF-8636 Rev 2.12 | The same monitors per channel for four-lane modules, optional for separable modules; accuracy referred to the product specification. |
| SNIA SFF-8472 Rev 12.5a | The same accuracy figures; temperature in 1/256 °C steps, within ±3 °C. |
| Vilokkinen, Savolainen, Sipilä, Electronics Letters 40(23), 2004 (modulight.com) | APC life test at 85 °C; end of life is a 50 % rise in threshold current; linear extrapolation; lognormal; "Telcordia default activation energy of Ea = 0.4 eV" citing GR-468-CORE; T0 of 81 and 92 K on AlGaInAs; median life 180 to 204 years at 85 °C. |
| Abdelli et al., arXiv 2203.14762 (2020) | 1.55 µm DFB lasers at constant power and 70 °C; failure by linear extrapolation of the operating-current change to 50 %; median 1.8e5 hours, sigma 0.4. |

Not read: Telcordia GR-468 itself (paywalled; quoted through the two papers),
any paper on rapid-degradation signatures, any field failure rate.

Sourced: Ea = 0.40 eV (as a quoted Telcordia default). Estimates, labelled in
`constants.py` and in the UI: the headroom h = 0.5 (taken equal to the 50 %
end-of-life rise; a driver's real limit is the module maker's), m = 0.5 (both
papers extrapolate linearly, so both are shown), T0 = 60 K for the synthetic
readings, the rapid term and its 0.3 failure size, the onset-to-failure
distribution, 2 dB per optical dB, the 0.5 % sudden-failure rate, the 14-day
window, every dollar figure and every detector threshold.

The standards promise accuracy against true, not stability. The method uses
each lane's own baseline, which cancels a fixed offset and does not cancel a
monitor that drifts; the report says so in its assumptions.

The 20-year median life is pessimistic. Scaling the DFB test to 50 °C on
0.4 eV gives about 47 years with log-sd 0.4, and on that distribution 0.005
lanes of 8,192 are past the ceiling at four years. The AlGaInAs test implies
centuries. The fleet table is a what-if on a short-lived laser, not a forecast.

## 11. Sensitivity (the spec's step 6)

Each estimated laser constant moved by −50 %, −20 %, +20 % and +50 %, one at a
time, with the lanes regenerated. Of 15 constants and 60 runs, seven flip a
verdict, all on the rapid lane or the detector:

| Constant | Change | Lane | Becomes |
|---|---|---|---|
| `rapid_window_days` | 28 to 14 or 22 | rapid | wearing, watch (not flagged by day 180) |
| `rapid_z` | 5 to 2.5 | healthy | rapid, watch (a false alarm) |
| `rapid_z` | 5 to 7.5 | rapid | wearing, watch |
| `rapid_fail_rise` | 0.3 to 0.15 | rapid | wearing, watch (the same failure time needs a gentler curve) |
| `maintenance_window_days` | 14 to 7 | rapid | rapid, watch |
| `maintenance_window_days` | 14 to 21 | rapid | rapid, drain now |

Ea, T_ref, the headroom, the exponent, T0, the dB-per-dB factor, the watch
band, the trend dead-band and the swap threshold flip nothing at these sizes.
`scripts/sensitivity.py` sweeps the engine through `simulate`, which does not
read these constants, so this sweep lives in
`test_which_verdicts_flip_when_an_estimate_moves`.

## 12. Differences from the catalog spec

| Spec | Built | Why |
|---|---|---|
| AF at 55 °C is 1.25 | 1.24 | exp(0.2189) = 1.2447 |
| 1 dB of light at 3.15 t_s, 2.15 after | 3.157 and 2.157 | the spec truncated |
| Margin falls "on average about 0.0008 dB a day just after the ceiling" | 0.000793 at the ceiling; the mean over the first optical dB is 0.000508 | the figure is the instantaneous slope |
| DCI-033's example is 60 times faster | 63 | 0.05 / 0.000793 |
| Default rule catches 283 of 400, median 26 days | 265 of 400, median 27 | the spec's scratch script is not in the repo; same seed number, different draws and scoring. All five rows are pinned in the tests beside the spec's |
| 21-day single-day rule: 310 caught, 98 false alarms per 1,000 | 275 and 110 | as above |
| 28 d, z 5 at σ 2 %: 33 caught ("about 1 in 5" is the z = 4 row) | 50 (z 5), 91 (z 4) | as above |
| Fleet: 27 / 215 / 470 past the ceiling, 3 / 10 / 26 in the next 30 days | 21 / 213 / 466 and 4 / 22 / 31 | sampling; all inside three Poisson standard deviations of the lognormal's own 24.3 / 228.4 / 482.1 |
| Fleet flag table | re-derived (section 9) | as above |
| Wear exponent 0.5 only | 0.5 and 1.0 side by side | both life tests read extrapolate linearly |
| Past headroom: swap | watch when the drain line is beyond two windows (482 days here) | step 5's own rule; section 2 of the spec says graceful wear-out almost never takes a link down |
| `p_fail_before_window` | that, and `p_fail_before_following` | a swap can only be planned for the next window, so the swap decision turns on the window after it |
| Forecast example in `/api/linkhealth` gains a sentence and a second example | both are on `/api/lanehealth` (`forecastNote`, the past-headroom lane) | `/api/linkhealth` is golden-pinned and stays byte-identical |
| "Flat transmit and receive power points to the receiver or the path" | flat receive power is the receiver; falling receive power is the path | path loss shows in the far end's receive power |
| `ea_laser_ev` in eV | value 0.40, unit written `V` (eV per unit charge) | the shared unit vocabulary has no electronvolt and this item may not edit it |
| Marker on the flagged link in `FabricView.tsx` | not built | the lanes are synthetic exhibits, not links of the run; a marker on the map would say the engine simulates lasers |
| `drain_now` and `swap_next_window` handed to DCI-109's drain logic | the action is reported; nothing fires a `drain-gray` event | same reason |
| `twinkit.laserlife.t_eq(Δt, T)` | `t_eq(times, temps, ...)` returning the running total | the fit needs it per sample |
| `LaneReading` per lane on the wire | the last reading and 180 daily corrected-bias values | 720 readings × 7 lanes would be most of the payload |
