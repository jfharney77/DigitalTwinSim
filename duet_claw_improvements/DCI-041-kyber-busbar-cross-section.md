# DCI-041 Draw the two busbars' copper to scale in NvidiaKyber800VDC's PathView

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

The Kyber twin's whole argument is copper: the same megawatt at 800 V needs
1,250 A, at 54 V it needs 18,519 A, and the conductor scales with the
current. Today `PathView` draws the two rack busbars as two tall strips whose
*widths* are 0.6 and 8.9 map units (anatomy.py: "the ghost is this times
800/54"), and the cross-sections, masses and losses are only numbers in a
table in `PathCounters`. This item adds a to-scale cross-section inset to
`PathView`: the two conductors drawn as squares of true relative size (about
20 mm and 79 mm a side at the twin's 3 A/mm²), each with its current, its
I²R loss at the current step's busbar power, and its copper mass, plus a
"same heat budget" tick that shows why the bar cannot simply be thinner.
Every number is already in each `PowerPathState`; no backend change.

## Motivation

- A width that is 14.8 times wider reads as "14.8 times more copper" only if
  the reader assumes equal depth. A square cross-section drawn to scale makes
  the ratio of *areas* the thing seen, and it puts a physical size in the
  reader's hand (a 20 mm bar against a 79 mm one).
- The loss is the part people miss. At the rated megawatt the twin's own
  formula gives about 258 W in the 800 V pair and about 3,822 W in the 54 V
  pair, even though the 54 V bar has 14.8 times the copper: the loss is
  I²R, and I is 14.8 times larger while R is only 14.8 times smaller. The
  current page states the copper but never draws the heat.
- At part load (the 30 % idle step) the loss falls with the square of the
  current, to about 23 W and 344 W. Drawing the loss as a glow whose
  intensity follows the step makes the I² visible during playback.
- Distinct from `future_enhancements/10` (the Sankey ledger, built on this
  twin, which draws the busbar's loss as one band among the stages) and
  `/12` (the compare view, built on this twin, which puts the 54 V map
  beside the 800 V one but keeps the same strips). Neither draws a
  cross-section or a scale.

## Current state

All paths on `add-ai-factory-twins`; `main` has no Kyber twin.

- `NvidiaKyber800VDC/frontend/src/components/PathView.tsx` (315 lines):
  data-driven SVG over `anatomy.regions`, zones as background boxes, link
  lines, a `FlowLayer` overlay slot, two orientation captions. No inset, no
  scale bar.
- `NvidiaKyber800VDC/backend/app/anatomy.py`: `rack-busbar` at x 67.5,
  y 8, w `_BUSBAR_W = 0.6`, h 44; `ghost-busbar` at x 70, w
  `_GHOST_BUSBAR_W = 8.9`. Map is 100 × 60.
- `NvidiaKyber800VDC/backend/app/engine.py`: `conductor_mm2(volts)` =
  rated amps / `CURRENT_DENSITY_A_PER_MM2` (3.0), `busbar_copper_kg`,
  `busbar_loss_watts` (copper resistivity 1.72e-8 Ω·m, 2 m pair). The
  state carries `busbarWatts`, `busbarAmps`, `conductorMm2`,
  `busbarCopperKg` and the `cf*` twins of each.
- `NvidiaKyber800VDC/frontend/src/components/PathCounters.tsx` lines
  110 to 116: the two cross-sections and masses as table cells.
- The loss per stage is computed in `viz.py` from `ledger()` for the
  Sankey; the state itself carries the total `lossWatts`, not the busbar's
  share.

## Proposed design

### Inset geometry

A 22 × 14 map-unit box in the rack zone's lower right (below the busbars'
44-unit height; the map has 60 units, the busbars end at y 52, so the inset
sits from y 44 to y 58 to the right of the busbars, or the map height grows
by 12 units if that collides with region labels; decide on the fixture).

Inside it, one scale for both squares:

```
side_mm(V)   = sqrt(conductor_mm2(V))          # 20.4 mm and 78.6 mm
scale        = 10 map units / side_mm(54 V)    # the big square is 10 units
side_units(V)= side_mm(V) * scale              # 2.6 and 10.0 units
```

- Solid copper square for 800 V (copper tint from the shared palette's
  `power` family), dashed outline square for 54 V (the map's existing ghost
  convention).
- A 10 mm scale bar under the pair.
- Under each square: `1,250 A`, `417 mm²`, `15 kg`, and the loss at this
  step; for 54 V the same four with `cf`.

### The loss at this step

Computed in the frontend from fields already in the state, so no backend
change:

```
R(V)     = rho * (2 * L) / (conductorMm2 * 1e-6)   # rho, L from viz or a constant mirror
loss(V)  = busbarAmps^2 * R(V)
```

To avoid a second copy of `rho` and `L`, add the two per-step values to
the response's `viz` block instead (`busbarLossWatts`, `cfBusbarLossWatts`),
computed by `viz.py` exactly as it already does for the Sankey band. This is
the one optional backend touch; if taken, `tests/test_viz.py` asserts the
new fields equal the ledger's busbar row at every step.

Loss is drawn as a glow (an SVG radial gradient behind each square) whose
opacity is `loss / cf_loss_at_rated` clamped to [0.08, 1], so the 54 V square
at full load is fully lit, the 800 V square at full load is about 7 % lit,
and both fade at the idle step.

### The "why not thinner" tick

One line of text under the inset, level-aware through `leveling.L`: at
levels 1 and 2, "Same copper per amp, so 15× the amps needs 15× the copper,
and still runs 15× hotter"; at 3+, "Sized at 3 A/mm²: area ∝ I, loss ∝ I²R ∝ I".
The ratio is computed (`cfBusbarAmps / busbarAmps`), never typed.

### Accessibility and theme

- The inset is one `MapFrame` sub-region with an accessible name listing the
  four numbers per bar; it joins the existing keyboard order after the
  busbars.
- Colours from the shared palette; text checked by DCI-035's helper when that
  lands.

## Implementation steps

1. (Optional backend) add `busbar_loss_watts` and `cf_busbar_loss_watts`
   per step to `viz.py`'s output and the test that ties them to `ledger()`.
2. Write the pure `crossSections(state)` helper in
   `NvidiaKyber800VDC/frontend/src/crossSection.ts` returning side lengths,
   labels and glow opacities; unit-test the 20.4/78.6 mm sides and the
   14.8 ratio against the state fields.
3. Draw the inset in `PathView.tsx` behind an optional `crossSection` prop
   so tours and the compare view can leave it out.
4. Add the inset to `smoke.json`'s visual checks in light, dark and mobile.
5. Update the twin's README "what the map shows" paragraph.

## Acceptance criteria

- The two squares' side ratio equals `sqrt(cfConductorMm2 / conductorMm2)`
  (3.85) to three digits, on every step.
- At the rated step the labels read 1,250 A / 18,519 A, 417 / 6,173 mm²,
  15 / 221 kg, and losses of about 258 W / 3,822 W (from the engine, not
  typed).
- The glow at the idle step is the square of the current ratio dimmer than
  at the rated step.
- No new number appears that is not a trace or viz field, or computed from
  them in `crossSection.ts`.
- `smoke --twin NvidiaKyber800VDC` passes in light, dark and mobile.

## Effort estimate with reasoning

M (3 to 5 hours). The numbers exist; the work is one pure helper with tests,
an SVG inset that fits the existing 100 × 60 map without colliding with labels,
the level-aware caption, and the smoke run.

## Risks

- Map crowding: the rack zone is narrow. Mitigation: grow the map height by
  12 units rather than shrinking text.
- Readers may take 3 A/mm² as a real design value. The caption says
  "illustrative current density", as the engine docstring already does.

## Status history

- 2026-12-05: Proposed.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `NvidiaKyber800VDC/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Drawn under the map, not as an inset.
