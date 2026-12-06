# DCI-026 Phasor rose and neutral current in PhysicsRackPower's PhaseMeters

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

PhysicsRackPower's `PhaseMeters.tsx` shows three horizontal bars and a single
"imbalance %" number. Add a small phasor rose beside the bars: the three phase
currents drawn as arrows 120° apart, tip to tail, with the closing arrow drawn
in the error tone as the neutral current. A balanced rack closes the triangle
and the neutral arrow vanishes; moving one server to phase A opens it and the
neutral arrow grows. One new derived number, `neutralAmps`, goes into the
trace with an exact identity test.

## Motivation

- The twin's lesson is "balance the phases", but "imbalance 33 %" is an
  abstract percentage. What an electrician actually worries about on a wye
  feed is the current that imbalance pushes down the shared neutral
  conductor, and why a perfectly balanced rack carries none.
- The phasor picture explains *why* balance matters in one glance: three
  equal arrows at 120° sum to zero; unequal ones do not.
- The data is already there. `PhysicsRackPower/backend/app/constants.py`
  states the feed is the "230 V L-N branch of a 400 V three-phase feed" (a
  wye with neutral), and the engine already computes `phase_a_amps`,
  `phase_b_amps` and `phase_c_amps` every tick.

## Current state

- `PhysicsRackPower/frontend/src/components/PhaseMeters.tsx` (128 lines): three
  `Meter` bars with the 80 % continuous-load notch, an `imbalance` stat, and
  explain cards for `imbalance`, `phase-current` and `breaker-trip`.
- `PhysicsRackPower/backend/app/engine.py` computes
  `amps = {p: phase_w[p] / (volts * pf)}` and
  `imbalance = 100 * max(|phase_w[p] - avg|) / avg`. No neutral current
  anywhere in the repository (searched both branches for "neutral current").
- `RackView.tsx` exports `PHASE_COLOR`, which the rose reuses.
- Checked against `future_enhancements/10` (Sankey ledgers), `11` (particles),
  `22` (one palette), `24` (sparklines of trace numbers) and the
  `TWIN_IMPROVEMENTS.md` rack-power entries: none draws phasors or computes a
  neutral current.

## Proposed design

### The physics (exact for the twin's own model)

The twin uses one power factor for every load, so all three phase currents
lag their voltages by the same angle φ = acos(PF). The common rotation does
not change the magnitude of their sum, so with phase angles 0°, −120°, +120°:

    I_N = |I_A + I_B·e^{−j120°} + I_C·e^{+j120°}|
        = sqrt(I_A² + I_B² + I_C² − I_A·I_B − I_B·I_C − I_C·I_A)

Worked values at 230 V, PF 0.98 (from the twin's constants):

| Phase watts (A / B / C) | Phase amps | Neutral amps |
|---|---|---|
| 3000 / 3000 / 3000 | 13.31 / 13.31 / 13.31 | 0.00 |
| 4000 / 3000 / 2000 | 17.75 / 13.31 / 8.87 | 7.68 |
| 4000 / 4000 / 0 | 17.75 / 17.75 / 0 | 17.75 |
| 6000 / 0 / 0 | 26.62 / 0 / 0 | 26.62 |

The fourth row is the teaching moment: with two phases tripped or empty, the
neutral carries the full phase current.

Stated limitation, printed in the explain card: this is the fundamental
(50/60 Hz) neutral only. Triplen harmonics from switch-mode supplies add in
the neutral instead of cancelling; active-PFC server PSUs keep them small,
but the twin does not model harmonics.

### Data

Add `neutral_amps: float` to `SimState`, computed in the same tick block as
`amps`, rounded to 2 decimals. Add an `Explain` entry `neutral-current` with
the equation above. On a tripped phase its amps are 0, which the formula
already handles.

### Drawing

- A 120 × 120 px SVG to the right of the three bars (below them on narrow
  screens).
- Three arrows drawn tip to tail from the centre: A at 0°, then B at −120°,
  then C at +120° (screen angles with up = 0°), each length proportional to
  its amps on one shared scale (the breaker rating is the outer ring), each in
  its `PHASE_COLOR`.
- The closing arrow from the last tip back to the origin, in `#c8281e`,
  labelled "N 7.7 A". Below 0.5 A it is drawn as a dot labelled "N ≈ 0".
- A faint dashed equilateral triangle shows where the balanced tips would sit
  for the same total, so the learner sees the distortion.
- A tripped phase draws as a grey stub of length 0.
- `<title>` text: "Neutral current 7.7 A: phases 17.8, 13.3 and 8.9 A do not
  cancel." (accessibility, in line with `future_enhancements/17`).
- No animation; the rose redraws on each step.

## Implementation steps

1. `engine.py`: compute `neutral_amps`; add the field to `models.py`; mirror
   `neutralAmps` in `frontend/src/types.ts`.
2. Tests in `backend/tests/`: neutral is 0 within 1e-9 for equal phase amps;
   equals the single live phase's amps when two are 0; equals the complex
   phasor sum computed independently with `cmath` on every tick of every
   preset; never exceeds the largest phase current.
3. Add the `neutral-current` explain entry.
4. Write `PhasorRose.tsx` and place it in `PhaseMeters.tsx`.
5. Add a lab question to `labs.py`: "Move one server so the neutral arrow
   shrinks" with the check `neutral_amps` decreases.
6. Twin backend tests, `npm run build`, `tools/check_twins.py`.

## Acceptance criteria

- The balanced preset shows a closed triangle and "N ≈ 0".
- Moving a load with the existing `move-load` event changes the neutral arrow
  in the same step as the bars.
- `neutralAmps` matches the `cmath` phasor sum to 0.01 A on every tick of
  every preset.
- Old responses without `neutralAmps` render the bars as today, with no rose.

## Effort estimate with reasoning

M (about 4 to 6 hours). One closed-form field with exact tests (about an
hour), one small SVG component (two to three hours), the explain card and a
lab question. No new physics beyond the formula.

## Risks

- Learners may read the neutral number as a breaker limit. The neutral has no
  breaker in this twin; the explain card says the conductor is sized for it,
  not tripped by it.
- Harmonic neutral current is ignored; the explain card says so.
- Frontend work sits in the in-flight Visual set's no-touch zone
  (`add-ai-factory-twins` CLAUDE.md, "In flight right now"). Build the
  backend field and tests now; draw the rose once that set lands.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted. It changed `PhaseMeters.tsx` only to use the shared swatch class; the rose can now be drawn.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsRackPower/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: A fourth lab is written and tested but held back (`HELD_LABS`) because the course cites a three-lab test.
