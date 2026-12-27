# Liquid-crystal response from the director equation (DCI-313)

Status: built in part, 19 December 2026. Code: `twinkit/lcresponse.py` (the
model), `tools/lc_response_tables.py` (an independent second working),
`backend/app/lcresponse.py` and `backend/app/lc_tables.py` (what the twin
serves at `GET /api/lcresponse`), `frontend/src/components/LcResponseStrip.tsx`.

Every constant of the cell is an estimate, so every figure here is one. The
cell is a VA cell; it is not the twin's panel and not any monitor.

## Model

`theta(z, t)` is the director's tilt from the cell normal, `0 <= z <= d`, fixed
at the pretilt on both plates. Director `n = (sin theta, 0, cos theta)`, so
splay is `sin^2(theta) theta_z^2` and bend is `cos^2(theta) theta_z^2`:

    f = (1/2) K(theta) theta_z^2 - (1/2) eps0 eps_zz(theta) E^2
    K(theta) = K33 cos^2(theta) + K11 sin^2(theta)
    eps_zz(theta) = eps_par + |d_eps| sin^2(theta)          (d_eps < 0)

    gamma1 theta_t = (K theta_z)_z - (1/2) K'(theta) theta_z^2
                     + eps0 |d_eps| E^2 sin(theta) cos(theta)

At rest the director is along the normal and the deformation that starts is
bend, so the threshold and the elastic time carry `K33`:

    Vth  = pi sqrt(K33 / (eps0 |d_eps|))        = 1.9752 V
    tau0 = gamma1 d^2 / (K33 pi^2)              = 10.639 ms
    rate of the first mode = (V^2 / Vth^2 - 1) / tau0

Optics: crossed polarisers, azimuth 45 degrees, `T = sin^2(delta / 2)`,
`delta = (2 pi / lambda) integral (n_o n_e / sqrt(n_e^2 cos^2 + n_o^2 sin^2) - n_o) dz`.
Grey `g` is `(g / 255)^2.2` of white. White is the voltage where `delta = pi`
(5.89 V on 24 layers, 5.92 V converged); grey 0 is 0 V.

Constants (all estimates): `gamma1` 0.12 Pa s, `K` 14 pN, `d_eps` -4,
`n_o` 1.485, `n_e` 1.585, `d` 3.5 micrometres, 550 nm, pretilt 1.5 degrees,
drive 0 to 6 V. For the refinements: `eps_perp` 7.6 (so `eps_par` 3.6) and a
storage capacitor equal to the cell's capacitance at rest; neither has a
source.

### The three refinements

1. **Two elastic constants.** `K11 != K33` in the equation above. The example
   pair is 13.3 and 15.3 pN (SID 2025 P-265, Table 3, one mixture).
2. **Field redistribution.** The spec asked for a tridiagonal solve of
   `(eps_zz phi_z)_z = 0`. In one dimension that integrates in closed form:
   the displacement `D` is uniform, `E(z) = D / (eps0 eps_zz)`, and
   `V = (D / eps0) I` with `I = integral dz / eps_zz`. So
   `E(z) = V / (eps_zz(z) I)`; no matrix is needed. The threshold is unchanged
   (at rest `eps_zz` is uniform); above it the tilted layers see less field.
3. **Charge hold.** At the start of each frame the pixel is charged to the
   data voltage: `Q = V (C_lc + C_st)` with `C_lc = eps0 / I` per unit area.
   Then `Q` is fixed and `V(t) = Q / (C_lc(t) + C_st)`. A rising pixel's
   capacitance grows, so its voltage sags. A steady grey is unchanged, which
   the tests check.

## Two workings

| | `twinkit/lcresponse.py` | `tools/lc_response_tables.py` |
|---|---|---|
| Space | finite differences, 24 layers, half cell by symmetry | sine series, 10 odd modes, weak form |
| Time | explicit Euler, 10 microseconds | Runge-Kutta 4, up to 40 microseconds |
| Steady states | backward-Euler pseudo-time march | shooting on the first integral `K theta_z^2 / 2 - W(theta) = -W(theta_mid)` |
| Shared | nothing; the tool imports `math` and `sys` only (tested) | |

They agree to 0.2% on grey voltages once the grid is refined (the 24-layer
white voltage is 0.5% low), to 1.5% on times and to 0.3 points of white on the
levels reached. `twinkit/tests/test_lcresponse.py` holds them to that.

## Is the end-of-frame level monotone in the voltage?

The overdrive voltage is found by bisection, which needs it.

- **Proved, for the uniform field with the voltage held.** The equation is a
  scalar quasilinear parabolic equation with fixed boundary values, and its
  only dependence on `V` is the term `eps0 |d_eps| (V/d)^2 sin cos`, which is
  non-decreasing in `V` wherever `0 <= theta <= pi/2`. Two solutions from the
  same start with `V1 < V2` therefore satisfy the comparison principle:
  `theta(z, t; V1) <= theta(z, t; V2)` for all `z` and `t`. The retardation is
  increasing in `theta` pointwise, so the end-of-frame **retardation** is
  non-decreasing in `V`.
- **Where it fails.** The transmission `sin^2(delta / 2)` turns over at
  `delta = pi`. The cell's full retardation is `2 pi d dn / lambda = 1.27 pi`,
  and a drive above the white voltage held long enough passes `pi`. So the
  transmission is not monotone above the white voltage (tested on the
  redistributed-field cell, whose white voltage is 5.59 V against a 6 V
  limit). The designer therefore bisects on retardation, not on transmission.
- **Only tested, not proved.** With a redistributed field or a held charge the
  torque depends on the whole profile through `I`, and the comparison
  principle does not apply as stated. Monotonicity of the retardation was
  checked on a 0.5 V grid from greys 0, 127 and 255 at both frame lengths with
  all three refinements on, and held.

## Results (one-constant model)

10 to 90% with no overdrive, ms (rows from, columns to):

| from \\ to | 0 | 63 | 127 | 191 | 255 |
|---|---|---|---|---|---|
| 0 | | 118.2 | 55.8 | 26.4 | 2.09 |
| 63 | 6.66 | | 46.7 | 24.2 | 1.97 |
| 127 | 6.83 | 48.5 | | 20.4 | 1.68 |
| 191 | 7.47 | 34.6 | 28.4 | | 1.40 |
| 255 | 9.57 | 28.6 | 25.4 | 17.7 | |

One 120 Hz frame of overdrive: every rise lands. Left of the step: 63 to 0
6.5%, 127 to 0 6.8%, 191 to 0 8.7%, 255 to 0 26.3%, 255 to 63 22.8%, 255 to 127
6.1%.

The 120 Hz voltage held for one 48 Hz frame (percent of white):

| Transition | Target | Reached | Volts at 120 Hz | Volts at 48 Hz |
|---|---|---|---|---|
| 0 to 63 | 4.6 | 94.7 | 4.07 | 2.89 |
| 0 to 127 | 21.6 | 97.5 | 4.41 | 3.12 |
| 0 to 191 | 53.0 | 98.7 | 4.71 | 3.34 |
| 63 to 127 | 21.6 | 47.9 | 2.68 | 2.38 |
| 127 to 191 | 53.0 | 67.2 | 2.89 | 2.66 |
| 255 to 191 | 53.0 | 16.5 | 1.89 | 2.55 |

### Variable refresh, 48 to 120 Hz

Worst distance from the target when the next frame arrives, in percent of
white, over every frame length in the range. The frame length is assumed
known when the voltage is chosen; a mispredicted frame adds to every column.

| Transition | 120 Hz table | Best one table | Two tables | Line between the ends | Line through three rates |
|---|---|---|---|---|---|
| 0 to 63 | 90.1 | 4.6 | 4.3 | 1.1 | 0.35 |
| 0 to 127 | 75.9 | 21.5 | 20.1 | 4.7 | 1.4 |
| 0 to 191 | 45.7 | 43.3 | 36.7 | 7.0 | 2.1 |
| 63 to 127 | 26.3 | 8.0 | 4.7 | 0.15 | 0.06 |
| 127 to 191 | 14.3 | 6.9 | 4.2 | 0.32 | 0.13 |
| 255 to 191 | 36.4 | 12.6 | 8.2 | 3.4 | 1.1 |

- *Best one table*: one voltage per transition. Its miss is short at the
  shortest frame and past at the longest; the best voltage makes the two
  equal (bisection). For a rise from black it lands by undershooting almost
  the whole step at 120 Hz, which is why its miss is close to the target.
- *Two tables*: the same, separately on 48 to 75.9 Hz and 75.9 to 120 Hz. The
  split is the geometric mean of the two frame lengths; it was not optimised.
- *Lines*: the voltage read off a straight line in refresh rate between tuned
  points (48 and 120 Hz; then 48, 75.9 and 120 Hz), probed at seven rates.

Rises from black defeat tables because the tilt grows exponentially from the
pretilt: nothing shows for most of the frame and then everything does, so the
level at the end of the frame is steep in both voltage and time.

At the twin's own 360 Hz ceiling (2.78 ms), 3 of the 10 rises land inside one
scan; none of the four from black does, and the nearest (0 to 63 at 6 V) has
84% of its step left.

### How the refinements move the figures

| Model | Vth | Grey 63 | 0 to 63, ms | 0 to 255, ms | 255 to 0, ms | 0 to 63 at 48 Hz on the 120 Hz voltage |
|---|---|---|---|---|---|---|
| One constant, uniform field, voltage held | 1.975 | 2.029 V | 118.2 | 2.09 | 9.57 | 94.7% |
| K11 13.3, K33 15.3 pN | 2.065 | 2.105 V | 119.3 | 2.03 | 9.26 | 94.4% |
| Field redistributed | 1.975 | 2.127 V | 80.4 | 2.72 | 9.52 | 92.9% |
| Charge held | 1.975 | 2.029 V | 125.7 | 3.86 | 9.57 | 78.5% |
| All three | 2.065 | 2.208 V | 84.2 | 4.34 | 9.21 | 69.0% |

Under charge hold a held voltage is re-applied every 1/120 s. The independent
tool gives 119.0, 80.2, 125.5 and 84.0 ms and 94.3, 92.8, 78.4 and 68.8% for
the four refined rows.

## Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| 0 to 63 takes 100.7 ms | **118.2 ms** (118.0 on 96 layers and by the tool) | The spec's scratch solver put grey 63 at 2.035 V. The converged value is 2.029 V (2.030 V by shooting). At 3% above threshold that 0.3% of voltage is 12% of the first-mode rate (1/173 ms against 1/194 ms). |
| 127 to 63 takes 53.1 ms; 191 to 63 takes 35.7 ms | **48.5 ms; 34.6 ms** | The same grey-63 voltage. All other 17 cells agree within 2% and are tested to that. |
| Grey voltages 2.035, 2.250, 2.620, 5.929 V | 2.029, 2.248, 2.616, 5.893 V on 24 layers; 2.030, 2.250, 2.618, 5.924 V converged | Tested within 0.04 V of the spec; the 24-layer white voltage is 0.5% low and changes no figure above by more than 1%. |
| Explicit stability limit 1.2e-4 s at 24 layers | 9.1e-5 s | `gamma1 dz^2 / (2 K)` with the spec's own constants. 10 microseconds is inside either. |
| Field redistribution by a tridiagonal solve | Closed form `E = V / (eps_zz I)` | Exact in one dimension. |
| Overdrive by bisection on the end-of-frame transmission | Bisection on the retardation | Transmission is not monotone above the white voltage (above). |
| `SimState` gains `pixel_settle_ms`; the smear strip adds it | **Built 2026-12-26 on a new route**, `GET /api/lcsettle`: `pixelSettleMs` per frame and `blurWithSettlePx` = speed x (persistence + settle) | The default trace must stay byte-identical, so the field is not on `SimState`. The grey change per frame is a reader's choice of four steps (the trace has no image content), each frame one step from rest. |
| `variable_overdrive: bool` input | `policy` = off, fixed (tuned for one 360 Hz scan), variable (tuned for the previous hold) on `/api/lcsettle` | Three values instead of a bool, the same three as the TI-028 strip, so the overshoot shows against both no overdrive and a fixed table. |
| Fit to a published VA grey-to-grey matrix, 16 of 20 within 25% | Built 2026-12-26: **51 of 56** within 25% | The matrix found is a laboratory cell's (Chen and others, Optica 2016, 8 x 8), not a reviewer's 5 x 5 of a monitor. See "The fit" below. |
| PhysicsDisplay `va-34c` response panel | **Built 2026-12-26**: `PhysicsDisplay` `GET /api/response` and the panel under the monitor | Dell's three settings drawn as overdrive strengths 0, 0.5 and 1 of the one-frame boost (estimates; Dell does not publish them). |
| Implicit (Crank-Nicolson) option | Not built | The explicit step stayed stable with every refinement on. |
| Tables cached per `CellParams` hash | Stored in `lc_tables.py`, regenerated by `scripts/gen_lc_tables.py` | The twelve-second solve is too slow for a request and for the hosted build. |

## Per-frame settle time (second pass, 2026-12-26)

`twinkit.lcresponse.settle(panel, a, b, volts, hold_s)` drives grey `a` at
`volts` for one frame's hold, then at `b`'s own voltage, and reports when the
transmission enters, for good, the band within 10% of the step around `b`
(counted from the scan, so a monotone step's settle is its 90% time, not its
10 to 90% time), the overshoot past `b` in percent of white, and the level
when the hold ends. `NvidiaGSync/scripts/gen_lc_settle.py` runs it for every
`(expected hold, hold)` pair the three traces produce (151 pairs, four grey
steps, about 36 s) into `backend/app/lc_settle_tables.py`; `app/lcsettle.py`
looks the answers up for each frame. The holds come from `overdrive.scan_gaps`,
so the frame list and the repeat-scan rule are the engine's.

On the default trace (67 frames another scan follows):

| Grey step | Off: settle | Settled inside the hold (off / fixed / variable) | Worst overshoot, % of white (fixed / variable) |
|---|---|---|---|
| 0 to 63 | 184.3 ms | 0 / 0 / 11 | 95.4 / 95.4 |
| 63 to 127 | 51.2 ms | 0 / 16 / 28 | 66.9 / 49.7 |
| 255 to 0 | 11.5 ms, every policy | 7 / 7 / 7 | 0 / 0 |

The fixed table for 0 to 63 is clipped at 6 V (no rise from black lands in one
2.78 ms scan), so on a 5.6 ms frame it carries the dark grey to 81% of white
past its target. The variable policy is exact when the hold repeats and
overshoots as badly as the fixed one after a short frame followed by a long
one. Speed x (persistence + settle) reaches 215 px on 0 to 63 with no
overdrive; it counts a pixel still on its way as fully smeared, so it is an
upper estimate, as the copy says.

Second working: `tools/lc_response_tables.py` `settle_ms` steps the sine
series in 5 ms pieces after the hold until a whole piece stays inside the band
and scans backwards, with no early stop. Over every third stored row (204) it
agrees within 3.0% on the settle time and 0.8 points of white on the
overshoot, except near a small overshoot onto the dark grey, where the slow
recovery makes the settle time sensitive to the peak: 5.4% at 0 to 63, 6 V
for 3.6 ms (51.2 against 54.0 ms, peaks 2.32 and 2.56% of white).
`backend/tests/test_lcsettle.py` allows 2% without overshoot and 6% with it.

## The fit (2026-12-26)

**Data.** Chen, Peng, Gou, Lee, Wand and Wu, Optica 3, 1033 (2016),
https://api.creol.ucf.edu/Publications/11161.pdf, read 26 December 2026.
Table 1: 10 to 90% times between eight grey levels of a commercial VA cell
(d 3.3 micrometres, 633 nm, 22 degrees C) filled with MX-40593 (dn 0.098 at
633 nm, d_eps -2.47, gamma1 59.5 mPa s, K33 11.9 pN), measured "with
overdrive and undershoot". Average 1.29 ms, as the paper says. Typed as
`twinkit.lcresponse.CHEN_2016_GTG` and again in the tool.

**Readings the paper leaves open, and what is assumed.**

| Open | Assumed | Effect |
|---|---|---|
| "eight gray levels equally" | equal steps of transmittance, 0 V to the white voltage | the other reading (equal steps of voltage from threshold to white) gives 21 of 56 with the published constants and 24 with the fitted ones, not refitted to it |
| size of the overdrive and undershoot | the fastest the drive allows: the limit for a rise, 0 V for a fall, until 90% of the step | sets the quick cells; the falls to level 1 need no assumption (0 V is the only undershoot) |
| drive limit | 6.7 V, the paper's peak-transmittance voltage | a 10 V limit with published constants gives 18 of 56 instead of 40: rises become far too fast |
| K11, pretilt, n_o | K11 = K33, 1.5 degrees, 1.485 | estimates |

**Fit.** Three knobs, as the spec asked: a multiplier on gamma1 (gamma1/K),
d_eps (the threshold) and dn (d dn). Objective: rms of ln(model / measured)
over the 56 cells. Nelder-Mead, fixed start (the published values), fixed
simplex, 60 iterations, 132 solves, 45 s; deterministic.

| | Published | Fitted |
|---|---|---|
| gamma1 | 59.5 mPa s | 53.5 mPa s |
| d_eps | -2.47 | -2.76 |
| dn at 633 nm | 0.098 | 0.0857 (d dn 0.283 micrometres) |
| Threshold, closed form | 2.32 V | 2.19 V (paper measured 2.1 V; not fitted to) |
| Within 25% | 40 of 56 | **51 of 56** |
| rms of the log ratio | 21.2% | 14.3% |

Misses after the fit: 1 to 2 (0.42 against 0.58 ms), 1 to 3 (0.48 / 0.70),
1 to 5 (0.64 / 0.93), 2 to 3 (0.16 / 0.12), 7 to 8 (1.00 / 0.69). The first
three are rises from black that the paper's overdrive made slower than a
full-limit drive; 7 to 8 suggests the paper overdrove the last step above
6.7 V. In every row the fall to level 1 is the slowest change, in model and
measurement (tested).

**Second working.** `tools/lc_response_tables.py --fit 0.05352 2.7569
0.08573` computes the same matrix by shooting and a sine series; six cells are
compared in `twinkit/tests/test_lcresponse.py` (they agree within 0.1%).

**What the fit does not do.** It does not change the strip's cell
(`BASELINE`), whose constants stay estimates for a commercial monitor-type
mixture (120 mPa s against this research mixture's 59.5). It checks the model
and its drive assumption against measurement, nothing more.

No monitor's matrix was found: the RTINGS review of the S3425DW
(https://www.rtings.com/monitor/reviews/dell/s3425dw), fetched once on 26
December 2026, came back with only the site's navigation in its text.

## A scale check, not a fit

Chen and others (Crystals 2013, Table 2) simulate a VA cell for LCOS with
`d` 0.93 micrometres and `gamma1 / K33` about 6.7 ms per square micrometre, so
`tau0` is 0.59 ms. Their decays to the darkest level are 0.33 to 0.40 ms, which
is 0.56 to 0.68 `tau0`. This model's falls to black are 6.66 to 9.57 ms, 0.63
to 0.90 `tau0`; the high end is the fall from full white, which their eight
levels may not reach. The cells differ (reflective, other grey levels), so
this says only that the fall times are of the right size.

## Sources read on 19 December 2026

- https://www.mdpi.com/2073-4352/3/3/483 (viscosity, anisotropy and
  birefringence ranges; the simulated table above).
- https://sid.org/Portals/sid/Files/SID-Digest/docs/P-265.pdf (K11 and K33).
- https://www.dell.com/en-us/shop/p/APD/210-BRMV/ (a VA monitor listed at 48
  to 120 Hz, used as the example range).
