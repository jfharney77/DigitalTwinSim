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
| `SimState` gains `pixel_settle_ms`; the smear strip adds it | Not built | The default trace must stay byte-identical. The strip is a separate endpoint and panel. |
| `variable_overdrive: bool` input | Not built as an input | The existing overdrive strip (TI-028) already switches policy; this item adds the study table beside it. |
| Fit to a published VA grey-to-grey matrix, 16 of 20 within 25% | **Not built** | No measured matrix could be read as numbers on 19 December 2026. |
| PhysicsDisplay `va-34c` response panel | Not built | Another component. `twinkit.lcresponse` is ready for it. |
| Implicit (Crank-Nicolson) option | Not built | The explicit step stayed stable with every refinement on. |
| Tables cached per `CellParams` hash | Stored in `lc_tables.py`, regenerated by `scripts/gen_lc_tables.py` | The twelve-second solve is too slow for a request and for the hosted build. |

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
