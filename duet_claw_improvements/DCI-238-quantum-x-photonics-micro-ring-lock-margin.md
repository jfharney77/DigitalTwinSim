# DCI-238 Test NVIDIA's stated reason for liquid in NvidiaQuantumXPhotonics: a micro-ring lock model where the resonance moves about 0.06 nm per kelvin, the modulator's bias point sits only about 1.3 K from the resonance centre (past which the ring's slope flips and the lane drops), heater watts for all 576 rings stay under about 2 % of the 648 W interface budget at any plausible swing, so the binding constraint is how fast the package temperature moves against how fast the lock loop follows (all estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-12

## Summary

NvidiaQuantumXPhotonics says, in its anatomy and in step 1 of its trace,
that NVIDIA gives the reason for liquid cooling as the on-package
micro-ring modulators, which "shift with temperature". The twin repeats
the claim but has no model of it: no wavelength, no ring, no heater, no
temperature on the package. This item builds that model and uses it to
ask which of three mechanisms makes temperature control hard, so the
twin can say *why* rings want a steady package rather than only that
they do.

The three candidate mechanisms, with first-pass numbers (every constant
below is a typical value from the silicon-photonics literature or a
labelled assumption, not an NVIDIA figure):

1. **Heater watts.** A ring is tuned by a heater beside it, and a heater
   can only add heat, so each ring is parked with enough heater power in
   reserve to back off when the package warms. At 0.06 nm/K and about
   4 mW per nm of tuning, a 40 K swing needs 2.4 nm of reserve, 9.6 mW
   per ring, 5.5 W for 576 rings. Adding a fabrication offset of up to
   one free spectral range (assumed 8 nm) gives at most about 18 W.
   Against the twin's 72 × 9 W = 648 W interface budget that is under
   3 % in the worst case and under 1 % for the thermal part. **Heater
   power does not force liquid.**
2. **The flip.** A modulator ring is biased on the flank of its
   Lorentzian notch, where the slope (and so the optical modulation
   amplitude) is largest: at a detuning of FWHM / (2√3). With a loaded
   Q of 5,000 at 1310 nm the FWHM is 0.262 nm, the bias sits 0.076 nm
   from the centre, and that is only about **1.26 K** of temperature
   drift. Drift away from the centre costs slope slowly (0.4 dB at
   0.5 K, 1.3 dB at 1 K); drift toward it costs slope fast (0.7 dB at
   0.5 K, 4.5 dB at 1 K) and past 1.26 K the slope changes sign, so the
   modulator inverts its bits and the lane is lost, not degraded. The
   model's tolerance is asymmetric, and the bad side is about one
   kelvin wide.
3. **Tracking.** A lock loop that follows the ring with its heater
   behaves, to first order, as a type-1 loop: following a temperature
   ramp of r K/s with loop bandwidth f_L leaves a lag of r / (2π f_L).
   Keeping that lag under 0.44 K (the 0.5 dB point on the bad side)
   needs f_L ≥ r / 2.8. The ramp is set by the ASIC beside the engine:
   a power step ΔP through a package-to-ring resistance R with time
   constant τ starts at ΔP·R / τ. The liquid loop's job, in this model,
   is to make R small, which shrinks both the swing (item 1) and the
   ramp (item 3).

The first pass suggests mechanism 2 together with 3 is the real reason:
the bad-side window is about a kelvin, and only a loop that is fast
compared with the package's thermal transients keeps a ring inside it.
That is a claim this item must test, not assume. The deep-reasoning
work is to derive the model properly, bound every constant with a
source, and find the ranges of R, τ and f_L for which the claim holds.

## Motivation

- The twin's own words say rings are "sensitive to temperature". A
  model that says how sensitive, and what that sensitivity costs,
  turns a quoted reason into a tested one.
- The asymmetry (a slow penalty one way, a lane loss the other) is the
  kind of non-obvious, physically grounded result this repo is for.
- It connects to DCI-130 (the 10x resiliency claim) and DCI-126 (port
  ticks and blast radius): a ring that flips is a new single-lane
  failure mode with a temperature cause.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `NvidiaQuantumXPhotonics/backend/app/engine.py`: published counts
  (72 engines × 8 lanes = 576 lanes; 18 ELS × 8 = 144 lasers; 4 lanes
  per laser), `CPO_WATTS_PER_INTERFACE = 9`, `SWITCH_WATTS = 3_950`, the
  loss and power ledgers, and the `resiliency` field from DCI-130. No
  temperature, wavelength or ring state.
- `anatomy.py` and `catalog.py`: the micro-ring modulator explained in
  words, with NVIDIA's reason for liquid quoted.
- `counterfactual.py`, `scenarios.py`: the pluggable comparison and
  scenarios; nothing thermal.

## Proposed design

### Ring model (`ring.py`, pure)

- Resonance: λ_r(T) = λ_0 + κ (T − T_0) − η P_h, where κ = λ·(dn_eff/dT)/n_g
  (≈ 0.05 to 0.08 nm/K; 0.06 used) and η is heater efficiency (nm per mW).
- Notch transmission: T(δ) = 1 − A / (1 + (2δ / w)²), with δ = λ_laser − λ_r,
  w = λ / Q_loaded, A the extinction depth.
- Modulation slope S(δ) = dT/dδ; bias δ* = w / (2√3) maximises |S|.
- Penalty for a lock error e: 10·log10(S(δ*) / S(δ* + e)); the flip
  at e = −δ*. Optical self-heating (absorbed power shifting λ_r red, the
  source of thermal bistability) is included as an extra term ∝ the
  circulating power, and the lock procedure must approach from the
  blue side; derive the condition under which the bias point is stable.

### Package model (`package_thermal.py`, pure)

- A two-node RC: ASIC power P_A(t) heats the photonic die through R_AP
  with time constant τ_P; coolant sets the base. Swing ΔT = ΔP·R_AP;
  peak ramp ΔP·R_AP / τ_P. Air and liquid cases differ in R_AP and in
  the coolant base's own swing.
- Traffic steps from the existing scenarios (an all-reduce burst, a
  link flap) set ΔP; the ASIC's power range must be sourced or
  labelled an assumption.

### Lock model (`lock.py`, pure)

- Type-1 loop with bandwidth f_L and an integrator-limited heater
  (0 ≤ P_h ≤ P_max). Closed form for ramp lag; numerical solution for a
  step through the RC, including heater saturation (the heater at 0 mW
  cannot cool, so a red-shift beyond the reserve is unrecoverable until
  the package cools).
- Output per lane: worst lag, worst penalty, whether it flipped.

### Twin integration

- A `thermal` scenario: steady, then an ASIC power step, with
  `ringLockMarginK` (bad-side margin left, ≥ 0 when healthy),
  `lanesFlipped` (exists to be 0 on the liquid case), `heaterWatts` for
  all 576 rings, and an air counterfactual run through the same
  functions.
- A "Why liquid" panel: the three mechanisms as three bars (watts,
  margin, lag) for liquid and air, each labelled with its assumptions.

### Data

`ring_constants.json` with every constant, its range, its source (a
paper, a datasheet, or "assumption"), and the value the twin uses.

## Implementation steps

1. Write `NvidiaQuantumXPhotonics/spec_ring_lock.md`: the Lorentzian
   slope and its maximum, the penalty function, the flip, the
   self-heating stability condition, the ramp-lag result for a type-1
   loop and the step response through the RC with heater saturation.
2. Source every constant (κ, Q range for 200G PAM4 modulators, η,
   FSR, R_AP, τ_P, typical dither-lock bandwidths) or mark it an
   assumption with a range.
3. Write an independent `tools/qxp_ring_tables.py` that recomputes the
   tables (heater watts vs swing; penalty vs error both sides; required
   f_L vs ramp) and pin: FWHM 0.262 nm and bias 0.0756 nm at Q 5,000;
   flip at 1.26 K; 0.5 dB bad-side at 0.44 K; 1 dB worse-side at 0.59 K;
   5.53 W for 40 K at 4 mW/nm.
4. Write `ring.py`, `package_thermal.py`, `lock.py` with property tests
   (penalty monotone in |e| on each side; flip exactly at −δ*; heater
   watts linear in swing).
5. Add the `thermal` scenario and the panel, leaving the eleven
   happy-path steps byte-identical (the existing hash test).
6. Write the sensitivity sweep: over Q 3,000 to 8,000 and κ 0.05 to
   0.08, report where the conclusion (mechanism 2 and 3, not 1) holds
   and where it would not.

## Acceptance criteria

- Every constant has a source or is labelled an assumption with a
  range, and the panel shows the labels.
- The pinned values in step 3 are reproduced by both the twin and the
  independent tool.
- The liquid case keeps `lanesFlipped == 0` through the step; the air
  case's result is whatever the model says, with the conclusion
  written from it, not before it.
- The happy-path trace hash is unchanged.
- The copy never states the model's numbers as NVIDIA's.

## Effort estimate with reasoning

XL (3 or more days, about 400k to 700k tokens): the derivations
(bias-point maximum, asymmetric penalty, self-heating stability, loop
response with a saturating actuator) need careful work and checks, the
constants need sourcing across several papers with ranges, and the
sensitivity sweep is what decides whether the conclusion holds. The
code is moderate; the reasoning and verification passes are the cost.

## Risks

- NVIDIA has not published its ring Q, operating wavelength, heater
  efficiency or lock bandwidth. The result is a model of a typical
  micro-ring modulator switch, and the copy must say so.
- Real modulators may use more than one ring per lane, or lock to a
  different bias; the model should take the bias as a parameter.
- If the sensitivity sweep shows heater watts do matter in part of the
  range, the conclusion must say that, even though the first pass
  says otherwise.

## Status history

- 2026-12-12: Proposed (04:00 ET slot). `engine.py`, `anatomy.py`,
  `catalog.py` and the README read on `add-ai-factory-twins` `5f368ec`.
  All numbers in this spec are this item's first-pass estimates from
  textbook ring formulas and assumed constants.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
