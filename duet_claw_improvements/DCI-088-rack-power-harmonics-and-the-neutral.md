# DCI-088 Harmonics in PhysicsRackPower: why a balanced rack's neutral is not zero, how far it can climb (√3 × a phase), and what the twin's own 0.98 power factor already implies

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-06

## Summary

PhysicsRackPower computes the neutral current of a three-phase wye feed
as the phasor sum of three fundamental (50/60 Hz) currents, so a balanced
rack reads 0 A. Its README is explicit that this is incomplete:
"Switch-mode power supplies also draw triplen harmonics (the 3rd, 9th and
so on), which are in phase with each other on all three phases and add in
the neutral where the fundamental cancels", and "What we don't model"
lists harmonics. DCI-026 drew the phasor rose and repeats the caveat.

This item builds the missing physics: a per-phase harmonic spectrum, the
per-harmonic phasor sum in the neutral, true RMS, the split of power
factor into displacement and distortion, and the K-factor a feeding
transformer would be rated for. It proves the three facts that make the
lesson (triplens add, the rest cancel, and the neutral reaches √3 × a
phase current when supplies draw narrow pulses), pins worked tables, and
ships behind `harmonics = "off"` so every existing trace is unchanged.

## Motivation

- A balanced rack reading 0 A in the neutral is the one number in the twin
  a real meter will contradict. The fix is not a fudge factor; it is a
  short, exact calculation the twin is already set up for.
- The twin's `power_factor` constant (0.98, "modern server PSUs with
  active PFC run 0.95–0.99") already encodes distortion. If the supplies'
  displacement factor is 1, a total power factor of 0.98 means the current
  carries a total harmonic distortion of √(1/0.98² − 1) = 20.3 %. The twin
  is asserting harmonics it does not draw.
- It is the classic data-centre surprise (oversized neutrals, derated
  transformers, the neutral running hotter than any phase) and it follows
  from a few lines of Fourier arithmetic, so it fits the suite's style:
  every number derivable by hand.
- It ties to DCI-065 (PSU hot spare): a supply at light load draws a more
  distorted current than one near full load, so the way redundant pairs
  share load changes the neutral, not only efficiency.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsRackPower/backend/app/engine.py` `neutral_current(i_a, i_b,
  i_c)`: `sqrt(((I_A−I_B)² + (I_B−I_C)² + (I_C−I_A)²)/2)`, the
  fundamental phasor sum with a common power factor.
- `constants.py`: `phase_voltage_v` 230 (not an estimate); `power_factor`
  0.98 (estimate). Phase amps = watts ÷ (230 × 0.98) = watts ÷ 225.4.
- `models.py` `SimState`: `phase_{a,b,c}_w`, `phase_{a,b,c}_amps`,
  `phase_{a,b,c}_pct`, `tripped_phases`, `imbalance_pct`, `neutral_amps`.
- `README.md` "Neutral current" works 0 / 7.68 / 17.75 / 26.62 A cases
  and the "Balanced rack" preset (700 / 600 / 700 W) at 0.44 A; "What we
  don't model" names harmonics. `presets.py` explain text says
  "Fundamental only; triplen harmonics not modelled".
- `frontend/src/components/PhaseMeters.tsx`, `PhasorRose.tsx` (DCI-026)
  draw the fundamental only.

## The model

### Spectrum

Each phase x ∈ {A, B, C} feeds loads totalling P_x watts. Its current is

  i_x(t) = Σ_h √2 · I_{x,h} · sin(h(ωt − θ_x) − φ_h),  θ_x = 0, 2π/3, 4π/3

with odd h from 1 to 39 (half-wave symmetric supplies draw no even
harmonics; the standard's tables stop at 40). The fundamental follows from
real power: I_{x,1} = P_x / (V · cos φ₁), where cos φ₁ is the
displacement factor. Higher orders are a profile: I_{x,h} = r_h · I_{x,1}.
The same supply type on every phase means the same φ_h on every phase,
which is what lets the neutral sum be taken per harmonic.

Two profiles ship:

- `class-d-limit`: the IEC 61000-3-2 Class D limits in mA/W (3: 3.40,
  5: 1.90, 7: 1.0, 9: 0.50, 11: 0.35, 13: 0.29, 15: 0.25, 17: 0.22,
  19: 0.20, 21: 0.18, 23: 0.16, 25: 0.15, 27: 0.14, 29: 0.13, 31: 0.12,
  33: 0.11, 35: 0.11, 37: 0.10, 39: 0.09; with absolute caps 2.30, 1.14,
  0.77, 0.40, 0.33, 0.21, 0.15, … A, the lower applying). Source: the
  Wikipedia article "IEC 61000-3-2", which reproduces the tables and warns
  they come from the obsolete 2005+A1+A2 edition; the implementation must
  re-check them against the current edition before pinning and record the
  edition it used. This is the worst a compliant small supply may draw,
  not what Dell's supplies draw.
- `pf-consistent`: the Class D shape scaled by s so that the total power
  factor equals the twin's `power_factor` with cos φ₁ = 1. It invents no
  spectrum; it only spreads the distortion the twin already asserts over
  orders in the standard's proportions. s = 0.2144 for PF 0.98.

A third, `datasheet`, is a slot for a measured spectrum or THD-versus-load
curve from a cited PSU document (Dell or the PSU maker). Without such a
source it stays empty; the model must not invent one.

### Neutral, per harmonic

For each h the neutral phasor is

  I_{N,h} = | Σ_x I_{x,h} · e^{−j h θ_x} |

and, because different frequencies are orthogonal over a cycle,

  I_N,rms = √( Σ_h I_{N,h}² ),  I_{x,rms} = √( Σ_h I_{x,h}² ).

**Fact 1 (triplens add).** For h = 3m, h·θ_x = 2πm·x, so every term has
angle 0 and I_{N,h} = I_{A,h} + I_{B,h} + I_{C,h}; balanced, 3·I_h.

**Fact 2 (the rest cancel when balanced).** For h not a multiple of 3,
Σ_x e^{−j h 2πx/3} = 0 (the three cube roots of unity, permuted), so
balanced phases leave nothing in the neutral at that order. Unbalanced,
it is the existing closed form applied to the h-th amplitudes: the
fundamental case reproduces `neutral_current()`.

**Fact 3 (how far it climbs).** In the time domain i_N = i_A + i_B + i_C.
By Cauchy–Schwarz, I_N,rms ≤ 3·I_ph for any waveforms (reached by a pure
third harmonic). For single-phase supplies with capacitor-input
rectifiers, each phase conducts a positive pulse near 90° and a negative
one near 270° of its own voltage, so across the three phases there are
six pulses 60° apart. If each pulse is narrower than 60°, the supports do
not overlap, cross terms vanish, and I_N,rms² = Σ_x I_{x,rms}² = 3·I_ph²:
the neutral carries exactly √3 × a phase current. A numerical check with
rectangular pulses gives 1.7321 for widths of 30°, 50° and 59°, 1.4641 at
70°, 1.0002 at 90°, and 0.016 at 120° (a 120° flat-top wave has almost no
triplen content). The implementation pins these.

### Power factor and K-factor

True power factor = cos φ₁ × I₁/I_rms = cos φ₁ / √(1 + THD²), with
THD = √(Σ_{h>1} I_h²)/I₁. With harmonics on, the twin keeps phase RMS
amps equal to today's (watts ÷ (V × PF)) by deriving cos φ₁ = PF ×
√(1 + THD²), capped at 1; if the profile's THD is larger than the PF
allows, the run reports the conflict instead of silently lowering the
phase current. So the phase amps, breaker percentages and trips stay as
they are; what changes is the neutral and the new readouts.

K-factor (transformer derating index, UL 1561 / IEEE C57.110 usage):
K = Σ_h (I_h / I_rms)² · h². Pure sine: 1. The definition must be
re-read from the standard and cited before it is pinned.

## Worked numbers

All at 230 V, cos φ₁ = 1, fundamental I₁ = P/230, computed with a short
script while writing this spec.

**Balanced, 600 W per phase, Class D shape scaled by s:**

| s | THD | true PF | I_phase (A) | I_N (A) | I_N / I_phase | K |
|---|---|---|---|---|---|---|
| 1.0 (at the limit) | 94.7 % | 0.726 | 3.593 | 6.221 | 1.7316 | 13.73 |
| 0.5 | 47.3 % | 0.904 | 2.886 | 3.110 | 1.078 | 5.93 |
| 0.25 | 23.7 % | 0.973 | 2.681 | 1.555 | 0.580 | 2.43 |
| 0.1 | 9.5 % | 0.996 | 2.620 | 0.622 | 0.237 | 1.24 |
| 0 | 0 | 1.000 | 2.609 | 0 | 0 | 1.00 |

The limit spectrum lands within 0.03 % of √3: the standard's Class D
table was drawn from exactly the narrow-pulse waveform of Fact 3.

**`pf-consistent` profile (s = 0.2144, THD 20.3 %, K 2.07):**

| Phase watts A / B / C | I_phase (A) | I_N today (A) | I_N with harmonics (A) | of which fundamental / 3rd (A) |
|---|---|---|---|---|
| 700 / 600 / 700 ("Balanced rack") | 3.106 / 2.662 / 3.106 | 0.44 | 1.545 | 0.435 / 1.458 |
| 600 / 600 / 600 | 2.662 each | 0 | 1.334 | 0 / 1.312 |
| 1000 / 1000 / 1000 | 4.437 each | 0 | 2.223 | 0 / 2.187 |
| 2000 / 1000 / 1000 | 8.873 / 4.437 / 4.437 | 4.44 | 5.284 | 4.348 / 2.916 |

The phase amps match today's (1000 W → 4.437 A). The "Balanced rack"
preset's neutral goes from 0.44 A to 1.55 A, three and a half times.
"Today" uses phase RMS in the phasor sum; with harmonics on, the
fundamental neutral uses I₁ (4.348 A, not 4.437 A, in the last row), a
2 % correction the README must explain.

## Proposed design

- `twinkit/harmonics.py` (pure, no I/O): `Spectrum = dict[int, float]`;
  `class_d_limit(watts)`, `scaled(spectrum, s)`, `thd(spec)`,
  `true_pf(spec, cos_phi1)`, `k_factor(spec)`, `neutral(spectra) ->
  dict[int, float]`, `rms(spec)`, `synth(spec, phases, n) -> list[float]`
  (time domain, for the Parseval test and a waveform drawing later).
- `PhysicsRackPower` config: `harmonics: Literal["off", "pf-consistent",
  "class-d-limit"] = "off"`. New `SimState` fields (zero when off):
  `neutral_rms_amps`, `neutral_triplen_amps`, `thd_pct`,
  `displacement_pf`, `k_factor`, `neutral_vs_phase` (ratio to the largest
  phase). `neutral_amps` keeps its meaning (fundamental).
- Validation rule: warn when `neutral_rms_amps` exceeds the largest phase
  current ("the neutral is the most loaded conductor"), and when the
  profile's THD is incompatible with `power_factor`.
- Guided scenario `the-neutral-that-should-be-zero`: the balanced
  preset with harmonics off, then on; narration quotes only trace values.
- Explain entry `harmonics` with Facts 1 to 3 at three reading levels.
- `PhasorRose` gains a second ring for the 3rd harmonic (three arrows
  that stack instead of cancelling); a follow-up visual, not in this item.

## Implementation steps

1. Write `PhysicsRackPower/spec_harmonics.md`: the derivation above,
   the three facts with proofs, both tables re-computed independently,
   the Class D table re-checked against the current edition, and the
   K-factor definition re-read with a citation.
2. `twinkit/harmonics.py` with tests: fundamental-only reproduces
   `neutral_current()` for 200 random triples; balanced triplen sum is
   exactly 3×; balanced non-triplen sums are below 1e-12; Parseval:
   time-domain RMS of `synth` matches the spectral RMS within 1e-6;
   rectangular-pulse waveforms give √3 below 60° widths; K of a sine is 1.
3. Engine wiring behind `harmonics`; every existing guided scenario's
   trace byte-identical with it off (golden digests, DCI-025); both
   tables pinned with it on.
4. Validation rules, guided scenario, explain entry, README rewrite of
   "What this number is not" and "What we don't model".
5. Units check (DCI-030) for the new constants.

## Acceptance criteria

- With `harmonics = "off"` no existing trace changes.
- The two tables above are reproduced by the tests to 3 decimals.
- Facts 1 to 3 are each a passing test, and the spec gives their proofs.
- No supply spectrum is attributed to a Dell product without a cited
  source; the shipped profiles are labelled as the standard's limit and
  as derived from the twin's own power factor.

## Effort estimate with reasoning

XL, **Deep reasoning** (~400k to 700k tokens). The code is a few hundred
lines; the cost is in getting the physics exactly right and checked: the
proofs, the phase-angle convention for each harmonic sequence, keeping
phase amps invariant while splitting the power factor, re-reading two
standards' definitions, independent re-computation of every table, and
the time-domain cross-check. Errors here are sign or convention errors
that look plausible, so the verification passes are most of the work.

## Risks

- The standard's limits are not a product's spectrum. The README and UI
  must say "a compliant small supply may draw up to this", never "your
  PSU draws this". The `pf-consistent` profile is a deduction from the
  twin's own estimate, and is labelled that way.
- Large server PSUs (over 600 W, or 16 A per phase) may fall outside
  Class D; the profile names its scope.
- Mixed supply types on one phase have different φ_h; the per-harmonic
  sum then lies between the phasor sum and the arithmetic sum. The model
  reports the same-type case and states the bound for mixed racks.
- Raising the neutral could be misread as a trip risk. No breaker watches
  the neutral in this twin; the warning is about conductor heating and
  says so.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py`, `models.py`,
  `presets.py` and the README read on `add-ai-factory-twins` at `8a5be8a`.
  The Class D tables were read from the Wikipedia article on IEC
  61000-3-2 (stored copy, edition caveat noted). Both tables and the pulse
  check were computed with short scripts while writing the spec; Fact 3
  was checked numerically.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/harmonics.py and spec_harmonics.md. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
