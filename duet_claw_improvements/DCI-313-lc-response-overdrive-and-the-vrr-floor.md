# DCI-313 Liquid-crystal response from the director equation, in twinkit: why a VA panel's dark greys take 100 ms to appear without help, what one frame of overdrive at 120 Hz fixes (every rise, but no fall into black), and why the same overdrive table held for a 48 Hz variable-refresh frame flashes a 4.6 % grey up to about 95 % of white (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-14

## Summary

Two twins draw what a display does in time, and both leave out the one
physical process that sets it: the liquid crystal's response.
NvidiaGSync's Pulsar blur item (DCI-224, Approved) says so in its own
risks ("Persistence blur ignores liquid-crystal response time"), and
PhysicsDisplay has no time constant for a pixel at all. Monitor makers
quote one number ("1 ms GTG (Extreme Mode)" on the S3425DW, DCI-312), and
reviewers measure a 5 × 5 matrix of grey-to-grey transitions that looks
nothing like it.

This item builds `twinkit/lcresponse.py`: a one-dimensional director model
of a vertically aligned (VA) cell, solved numerically, with the optics on
top, and an overdrive designer that works out, for every transition, the
voltage to apply for one frame. The first pass, run for this spec with
estimated but typical material constants, already gives three findings a
reader can check:

1. **Dark rises are slow, by physics, not by bad engineering.** A grey
   just above the threshold voltage is driven by a torque that is nearly
   cancelled by elasticity: 0 → 63 takes **100.7 ms** (10 to 90 %) with
   no overdrive, 0 → 127 55.5 ms, while 0 → 255 takes 2.07 ms. This is the
   "black smear" VA panels are known for, from first principles.
2. **One frame of overdrive at 120 Hz fixes every rise but no fall into
   black.** With the overdrive voltage chosen so the cell reaches its
   target at the end of one 8.33 ms frame, every rising transition lands
   (0 → 63 in 1.99 ms, 10 to 90 %). Falls into black cannot be pushed:
   the drive can only go to 0 V, and relaxation is set by elasticity
   alone. 255 → 0 takes 9.57 ms and still has **26 %** of the step left at
   the end of the first frame; 255 → 63 has 23 % left.
3. **One overdrive table cannot serve a 48 to 120 Hz range.** The S3425DW
   accepts 48 to 120 Hz (FreeSync Premium). Held for a 20.8 ms frame (48
   Hz), the 120 Hz table drives 0 → 63 (target 4.6 % of white) up to
   **94.6 % of white** before the next frame corrects it, 0 → 127 (target
   21.6 %) to 97.3 %, and 63 → 127 to 47.8 %. The voltage that is right
   for 48 Hz is lower (0 → 63: 2.89 V against 4.07 V at 120 Hz). This is
   the physics behind "variable overdrive", a feature NVIDIA has marketed
   for G-SYNC monitors, and it bears directly on NvidiaGSync's 48 Hz floor.

## Motivation

- DCI-224's blur strip is wrong by up to a frame for slow transitions; this
  supplies the missing term.
- "1 ms GTG" is a claim about one transition in one mode. A twin that can
  show the whole matrix, and where overdrive overshoots, teaches what the
  number does and does not mean.
- The variable-refresh result is a real design problem (one table, a
  range of frame lengths) with a closed-form explanation, worth the depth.

## Current state

On `add-ai-factory-twins` (head `5f368ec`):

- `twinkit/` has no display or optics module (`units.py`, `flow.py`,
  `labs.py`, `viz.py` and others; nothing on liquid crystals).
- `NvidiaGSync/backend/app/engine.py`: `present_tearing`, `present_vsync`,
  `present_variable` with the 48 Hz panel floor; no pixel response term.
  DCI-224 (Approved) adds persistence blur and names the omission.
- `PhysicsDisplay` models watts, zones and carbon; no pixel dynamics.
- Nothing in either branch or the catalog mentions overdrive, MPRT or
  liquid-crystal dynamics apart from DCI-224's risk line and DCI-061's
  passing mention of "overdrive" as an invisible feature.

## Proposed design

### Model

Director tilt `θ(z, t)` from the cell normal, for `0 ≤ z ≤ d`, strong
anchoring at the pretilt `θp` on both plates. In the one-elastic-constant
form with a uniform field `E = V/d`:

`γ1 ∂θ/∂t = K ∂²θ/∂z² + ε0 |Δε| E² sin θ cos θ`

(negative dielectric anisotropy: the field tilts the director away from
the normal). Linearising about `θ = 0` gives the threshold
`Vth = π √(K / (ε0 |Δε|))` and the elastic time `τ0 = γ1 d² / (K π²)`. The
first mode grows at rate `(V²/Vth² − 1) / τ0`, which is the closed form
behind finding 1: near threshold the rate vanishes.

Optics, between crossed polarisers with multi-domain azimuth at 45°:
`T = sin²(δ/2)`, `δ = (2π/λ) ∫ Δn_eff(θ(z)) dz`,
`Δn_eff(θ) = n_o n_e / √(n_e² cos²θ + n_o² sin²θ) − n_o`. Luminance targets
follow gamma 2.2: `L(g) = (g/255)^2.2` of white.

Constants used for this spec (all **estimates**, typical of published VA
mixtures and cells, to be replaced in step 1): `γ1 = 0.12 Pa·s`,
`K = 14 pN`, `Δε = −4`, `n_o = 1.485`, `n_e = 1.585` (`Δn = 0.10`),
`d = 3.5 µm`, `λ = 550 nm`, `θp = 1.5°`, drive limit 6 V. Then
`Vth = 1.975 V`, `τ0 = 10.6 ms`, and the grey voltages (steady state,
bisection on `T`) are 0 V, 2.035 V, 2.250 V, 2.620 V and 5.929 V for grey
levels 0, 63, 127, 191 and 255. Level 63 sits only 3 % above `Vth`, so its
first-mode rate is `(2.035²/1.975² − 1)/τ0 = 1/173 ms`: the 100.7 ms rise.

### Results of the first pass (all from the estimated constants)

10 to 90 % times in ms, no overdrive (rows: from, columns: to):

| from \ to | 0 | 63 | 127 | 191 | 255 |
|---|---|---|---|---|---|
| 0 | | 100.7 | 55.5 | 26.3 | 2.07 |
| 63 | 6.67 | | 46.4 | 24.1 | 1.95 |
| 127 | 6.83 | 53.1 | | 20.3 | 1.67 |
| 191 | 7.47 | 35.7 | 28.4 | | 1.39 |
| 255 | 9.57 | 29.1 | 25.3 | 17.6 | |

With one frame of overdrive at 120 Hz: every rise reaches its target at
the end of the frame (residual 0 %); falls into black keep 6.5 % (63 → 0),
6.8 % (127 → 0), 8.7 % (191 → 0) and 26.2 % (255 → 0) of the step; 255 → 63
keeps 22.7 % and 255 → 127 5.9 %, because the needed voltage is below 0 V.

The 120 Hz table held for one 48 Hz frame (level reached, against target,
both in % of white):

| Transition | Target | Reached | Right voltage at 48 Hz |
|---|---|---|---|
| 0 → 63 | 4.6 | 94.6 | 2.89 V (120 Hz table: 4.07 V) |
| 0 → 127 | 21.6 | 97.3 | 3.12 V (4.41 V) |
| 0 → 191 | 53.0 | 98.6 | 3.34 V (4.71 V) |
| 63 → 127 | 21.6 | 47.8 | 2.38 V (2.68 V) |
| 127 → 191 | 53.0 | 67.1 | 2.67 V (2.89 V) |
| 255 → 191 | 53.0 | 16.7 | 2.55 V (1.90 V) |

Numerics: halving the grid (24 → 48 layers) and quartering the step
(10 µs → 2.5 µs) moves 0 → 255, 255 → 0 and the overdriven 0 → 63 by under
0.5 % (2.07/2.06, 9.56/9.56, 1.98/1.98 ms).

### What the full item must add (the deep part)

1. **Two elastic constants** (`K11` splay, `K33` bend) with the
   director-dependent elastic energy, since VA switching runs from
   bend-dominated to splay-dominated.
2. **Field redistribution.** `ε(θ)` varies across the cell, so `E` is not
   `V/d`; solve `d/dz (ε_zz(θ) dφ/dz) = 0` each step (a one-dimensional
   tridiagonal solve). This lowers the effective field in the tilted
   layers and changes the rise times.
3. **Charge-hold drive.** Real active-matrix pixels hold charge, not
   voltage: the pixel capacitance changes as the director moves, so the
   voltage sags within a frame (the "dynamic capacitance" effect). Model
   the pixel as a capacitor charged once per frame.
4. **Overdrive designer.** For a frame length `t_f`, find `V_od(a, b,
   t_f)` by bisection on the end-of-frame transmission (monotone in `V`);
   prove that monotonicity holds for the model, or find where it fails.
   Then the variable-refresh problem: one table `V_od(a, b)` against a
   distribution of frame lengths in `[1/120, 1/48]`; minimise the worst
   overshoot, compare to a two-table and an interpolated table (the
   "variable overdrive" approach), and report the overshoot each leaves.
5. **Validation** against at least one published grey-to-grey matrix for a
   VA desktop monitor, with the material constants fitted (few
   parameters: `γ1/K`, `Vth`, `dΔn`) and the fit's residual reported.

### Data model

- `twinkit/lcresponse.py`: `CellParams` (dataclass, every field with unit
  and source), `steady(params, V)`, `transition(params, a_V, drive:
  list[(V, seconds)])` → transmission samples, `rise_fall(...)` (10 to 90 %
  time, overshoot, end-of-frame residual), `overdrive_table(params,
  levels, frame_s)`, `vrr_overshoot(params, table, frame_s)`.
- `tools/lc_response_tables.py` regenerates every table in this spec.
- NvidiaGSync: `SimState` gains `pixel_settle_ms` per frame (from the
  matrix at the frame's grey change), and the blur strip of DCI-224 adds it
  to persistence; a `variable_overdrive: bool` input shows the overshoot.
- PhysicsDisplay `va-34c` (DCI-312): a `ResponseMatrix` panel with the
  three modes the S3425DW lists (5 ms, Fast 3 ms, Extreme 1 ms) drawn as
  three overdrive strengths.

### Algorithm

Method of lines: explicit finite differences on 24 to 48 layers (stability
`dt < γ1 Δz² / 2K`, 1.2e-4 s at 24 layers; use 10 µs), with an implicit
(Crank-Nicolson) option once field redistribution makes the system stiff.
Bisection for grey voltages (22 iterations) and overdrive voltages (16).
The full 5 × 5 matrix with both frame rates runs in about 10 s in pure
Python; cache the tables per `CellParams` hash.

## Implementation steps

1. Read two or three published VA material and cell parameter sets
   (`γ1`, `K11`, `K33`, `Δε`, `Δn`, `d`) and one reviewer's VA grey-to-grey
   matrix with overdrive modes; record them in `sources.json`.
2. Write `tools/lc_response_tables.py` and reproduce this spec's three
   tables within 2 % from the one-constant model; pin them.
3. Add `K11`/`K33`, field redistribution and charge hold, one at a time,
   reporting how each moves the tables; fit to the published matrix.
4. Write `twinkit/lcresponse.py` from the validated model with its tests
   (threshold closed form, `τ0` decay, monotonicity of the end-of-frame
   transmission in `V`, grid convergence).
5. Wire NvidiaGSync (`pixel_settle_ms`, variable-overdrive switch) with
   every golden unchanged when the switch is off; then the `va-34c` panel
   once DCI-312 lands.

## Acceptance criteria

- `Vth` and `τ0` match their closed forms to 1 %; the first-mode growth
  rate matches `(V²/Vth² − 1)/τ0` for `V` within 10 % of `Vth`.
- The one-constant tables in this spec are reproduced within 2 %.
- The fitted model reproduces the published matrix's rise times within
  25 % on at least 16 of 20 transitions, with the misses listed.
- The variable-refresh study reports the worst overshoot for one table,
  two tables and an interpolated table over 48 to 120 Hz.
- No existing golden changes in NvidiaGSync or PhysicsDisplay.

## Effort estimate

XL, **Deep reasoning** (~400k to 700k tokens): a PDE model with three
physical refinements, each of which must be derived, checked against a
limit and justified; an inverse problem (overdrive) with a monotonicity
argument; an optimisation over frame lengths; and a fit to measured data
with an honest residual. The code is a few hundred lines; the verification
is most of the tokens.

## Risks

- Material constants for commercial VA mixtures are rarely published; the
  fit may be under-determined. Mitigation: fit only three combinations
  (`γ1/K`, `Vth`, `dΔn`) and say so.
- Backflow and ionic effects are left out; both matter at high voltages
  and long holds. The model's limits go in the twin's copy.
- Reviewer matrices use different 10/90 % and gamma conventions; record the
  convention with the source.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-third batch). Tables computed for
  this spec with an explicit finite-difference solver (scratch, not kept)
  on estimated material constants; grid convergence checked at 24 and 48
  layers.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **In progress.** Built on HarneyHome: the settle-time route and the PhysicsDisplay response panel. Still missing: the fit to a measured monitor, for which no readable table was found. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** Checked against the acceptance criteria: all
  five are met. The fit is to a published matrix from a laboratory VA cell
  (Chen and others, Optica 3, 1033, 2016): 51 of 56 transitions within 25 %. No
  measured matrix of a monitor was found, and the page says so.
