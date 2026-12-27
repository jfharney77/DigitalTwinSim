# DCI-120 What the T560 sounds like at your desk: Dell's sound power through distance and the room, where walking from 1 m to 3 m buys 2 dB and an absorbent room buys 3.5

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

DellPowerEdgeT560's whole argument is that a tower server can live in an
office, and it judges each build by Dell's declared **sound power** (LwA,m,
in bels) against Dell's five acoustical categories. Sound power is a
property of the machine. What a person hears is **sound pressure** at their
chair, which depends on how far away they sit and how much the room's
surfaces absorb. The twin already carries both of Dell's numbers for each
column (sound power and the sound pressure at the bystander position) but
never connects them, so it cannot answer the question an office buyer
asks: how loud is it where I sit?

The connection is one standard formula, and it checks out against Dell's
own table: for a floor-standing source radiating into a half space, sound
pressure at 1 m is sound power minus 10·log10(2π) = 7.98 dB. That
reproduces 8 of the T560 guide's 10 bystander figures exactly (as the twin
transcribed them); one differs by 2 dB and the loudest column's two
figures both sit 6 dB below it, which the twin should report, not hide.

Adding a room (Sabine's room constant) gives the lesson: in a hard
5 x 4 m office the reverberant field dominates beyond about 0.8 m, so
moving from 1 m to 3 m away buys only 1.8 dB, while making the room more
absorbent (average absorption 0.15 to 0.30) buys 2 dB at 1 m and 3.5 dB
at 3 m.

## Motivation

- It finishes the T560 twin's own argument in the units people live in. A
  category is a procurement label; "about 39 dB(A) at your chair, idle" is
  a fact a reader can compare with the room they are sitting in.
- It catches a data question for free: the formula is a consistency check
  on the transcribed table. Two columns do not fit, which is either a
  transcription error, a different measuring position, or a real effect,
  and the twin should say which after re-reading the guide.
- It is reusable: DCI-011's T160, DCI-102's R360 and the PhysicsClient
  devices (DCI-064's fan noise) all end in "what does a person hear", and
  this is the shared step after the source's sound power.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellPowerEdgeT560/backend/app/engine.py`: `CATEGORIES` (Dell's five
  categories with idle and operating LwA,m limits, from the T360 Technical
  Guide Rev. A03), `category_for`, `category_for_pair`, `power_ratio`, and
  `_ACOUSTICS`, the T560 guide's Table 19 as `(idle B, operating B, idle
  dB(A), operating dB(A), idle at 28 °C B, max loading at 35 °C B)` for
  five columns. The dB(A) figures are the bystander sound pressure; the
  narration says "35 dB(A) at a bystander's position" for the Minimum
  column.
- `DellPowerEdgeT560/backend/app/models.py`: `AcousticRow` with
  `idle_bels`, `operating_bels`, `idle_dba`, `operating_dba`; `DayState`
  carries `sound_dba`.
- `DellPowerEdgeT560/frontend/src/components/TowerView.tsx` draws the
  tower; nothing draws a room or a listener.
- No twin in the repo converts sound power to sound pressure at a distance
  or in a room ("room constant", "Sabine" and "critical distance" appear
  nowhere). DCI-064 (PhysicsClient fan noise) adds sources as energy and
  stops at the source level.

## The model

### Free field over a floor

For a source on a reflecting floor radiating into a half space
(directivity Q = 2), at distance r in metres:

```
Lp(r) = Lw − 10·log10(2π r²)          (dB, with Lw in dB = 10 × bels)
```

At r = 1 m the offset is 7.98 dB. Against the twin's transcription of
Table 19:

| Column | Idle Lw | Lw − 7.98 | Dell idle dB(A) | Operating Lw | Lw − 7.98 | Dell operating dB(A) |
|---|---|---|---|---|---|---|
| Minimum | 43 | 35.0 | 35 | 44 | 36.0 | 36 |
| Basic | 44 | 36.0 | 36 | 47 | 39.0 | 41 |
| Mainstream | 48 | 40.0 | 40 | 49 | 41.0 | 41 |
| Feature Rich | 49 | 41.0 | 41 | 53 | 45.0 | 45 |
| Hilltop | 57 | 49.0 | 43 | 86 | 78.0 | 72 |

Eight cells agree to the decibel. Basic operating is 2 dB louder than the
formula; both Hilltop cells are 6 dB quieter. The bystander position in
the ISO 7779 family of measurements is about 1 m from the machine, so the
agreement elsewhere suggests that is what Dell's column means; the twin
must re-read Table 19 and its notes before saying why two cells differ.

### In a room

With the room's total surface S (m²) and average absorption coefficient ᾱ,
the room constant is `R = S·ᾱ / (1 − ᾱ)` and

```
Lp(r) = Lw + 10·log10( Q / (4π r²) + 4 / R )
```

The two terms are equal at the critical distance `r_c = √(Q·R / (16π))`;
beyond it the reverberant field dominates and distance stops helping.

Illustrative office, 5 x 4 x 2.7 m (S = 88.6 m²):

| Room | R | r_c | Lp − Lw at 1 m | 2 m | 3 m | 5 m |
|---|---|---|---|---|---|---|
| Hard (ᾱ = 0.15) | 15.6 m² | 0.79 m | −3.8 | −5.3 | −5.6 | −5.8 |
| Treated (ᾱ = 0.30) | 38.0 m² | 1.23 m | −5.8 | −8.4 | −9.1 | −9.5 |

So the Minimum build idle (Lw 43 dB) is about 39 dB(A) at 1 m in the hard
room and 37 dB(A) at 3 m; Feature Rich operating (Lw 53 dB) is about
49 dB(A) at 1 m and 47 dB(A) at 3 m. In the hard room the room adds about
4 dB at the bystander position compared with Dell's free-field-style
figure. Two identical towers add 3 dB everywhere (energy sum).

The absorption coefficients and the room are illustrative; the formulas
are textbook (Sabine; the direct-plus-reverberant field equation) and
must be cited from an acoustics text in implementation.

## Proposed design

- `twinkit/acoustics.py` (pure): `lp_free(lw_db, r, q=2)`,
  `room_constant(s_m2, alpha)`, `lp_room(lw_db, r, s_m2, alpha, q=2)`,
  `critical_distance(...)`, `energy_sum(levels)`. Tests: the 7.98 dB
  offset, `lp_room` tending to `lp_free` as ᾱ → 1, the critical distance
  where the two terms are equal, and two equal sources adding 3.01 dB.
- T560: a `listener` block in the request (`distance_m` 0.5 to 6,
  `room` in {`hard`, `treated`, `free`}, `towers` 1 or 2) and a derived
  `sound_at_listener_dba` on each `DayState`, behind defaults that leave
  today's trace and digest unchanged.
- A consistency test that applies `lp_free(·, 1 m)` to `_ACOUSTICS` and
  expects agreement within 0.5 dB on every cell except a named, sourced
  exception list (today: Basic operating and both Hilltop cells, until
  Table 19 is re-read).
- `TowerView`: a small floor plan beside the tower with the listener's
  chair at the chosen distance, two rings for the direct and reverberant
  parts, and the critical distance drawn as a dashed circle.

## Implementation steps

1. Re-read the T560 Technical Guide's acoustics table and its notes (the
   measurement standard, the bystander position, the Hilltop
   configuration), and correct `_ACOUSTICS` if it was mis-transcribed.
2. Cite the room equation and Sabine's room constant from an acoustics
   reference, and typical absorption coefficients for office finishes.
3. Write `twinkit/acoustics.py` and its tests.
4. Add the consistency test against `_ACOUSTICS`, with the exception list
   documented in the README.
5. Add the listener block and derived field to T560's engine with the
   digest unchanged at defaults; then the floor-plan inset in `TowerView`.
6. Offer the same block to `DellPowerEdgeT160` in its own item if John
   wants it there.

## Acceptance criteria

- `lp_free(43, 1)` = 35.0 dB and the consistency test passes with the
  documented exceptions.
- At defaults the T560 golden digest is unchanged.
- In the hard room, the twin shows about 1.8 dB gained from 1 m to 3 m and
  about 3.5 dB gained at 3 m by treating the room, and it says that both
  the room and the absorption are illustrative.
- The README says which figures are Dell's (sound power, bystander
  pressure, categories) and which are the twin's (the room model and its
  inputs).

## Effort estimate with reasoning

M, about 5 to 6 hours. The physics is two formulas; the work is re-reading
the table, a shared module with tests, an additive engine field behind
defaults, and a small inset drawing.

## Risks

- Dell's categories are defined on sound power; the new number must never
  be compared against the category limits, or the twin will mix two
  quantities. The UI keeps them in separate rows.
- The room model assumes a diffuse field; small, cluttered offices are not
  diffuse. Presenting the result as "about" and to the decibel avoids false
  precision.
- If the Hilltop mismatch turns out to be a transcription error, the
  T560's own Hilltop narration may need correcting, which changes its
  digest; that is John's call.

## Status history

- 2026-12-08: Proposed. `engine.py` and `models.py` of
  `DellPowerEdgeT560` read on `8a5be8a`. The free-field check computed
  against the twin's `_ACOUSTICS` with a short script (8 of 10 cells exact,
  Basic operating +2 dB, Hilltop −6 dB on both); the room table computed
  with the same script for an illustrative 5 x 4 x 2.7 m office.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing acoustics.py and ListenerCard.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
