# DCI-105 What the hand feels in PhysicsClient: contact temperature from the shell's material, so a 46 °C aluminium palm rest and a 46 °C plastic one stop being the same number

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-07

## Summary

PhysicsClient's skin cap is one number, 46 °C on the chassis surface, the
same for every device and every surface, and it overrides the fans and cuts
the power limits. What a person feels, and what touch-temperature standards
regulate, is not the surface temperature alone: it depends on what the
surface is made of. When skin touches a surface, the interface settles
almost at once to a temperature set by the two materials' thermal
effusivities, `e = √(k ρ c)`:

    T_contact = (e_s T_s + e_skin T_skin) / (e_s + e_skin).

Aluminium's effusivity is about twenty times skin's, so a 46 °C aluminium
palm rest feels like 45.4 °C; ABS plastic's is less than half of skin's, so
a 46 °C plastic surface feels like 36.9 °C. This item adds the shell
material to each device, computes contact temperature, and lets the cap be
stated against what touches the hand, with the standard's own
material-dependent limits once they are read.

## Motivation

The twin's README makes the skin cap a lesson: a slow chassis zone "with a
hard 46 °C contact limit that overrides fan logic entirely", and the map
warns that the colour ramp "would make a dangerous palm rest look
reassuringly blue". Readers then compare a metal workstation and a plastic
consumer laptop at the same surface temperature and conclude they are
equally uncomfortable. They are not, and the reason (effusivity) is one
formula with three textbook properties. It also explains a familiar fact
the twin cannot today: metal chassis are throttled harder for comfort than
plastic ones at the same watts.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsClient/backend/app/constants.py`: `skin_cap_c = 46` °C, source
  "estimate — spec 07 names 45–48 °C as the human-contact cap"; `skin_tau =
  120` s.
- `PhysicsClient/backend/app/engine.py`: `t_skin` relaxes to its steady
  state with `skin_tau`; `skin_clamp` scales both PL and GPU demand when
  `t_skin` nears the cap; `pl_state = "skin-limited"`. The lap scenario
  (`on_lap`) preheats and blocks the bottom intake.
- No device carries a shell material; "aluminium", "magnesium" and
  "plastic" appear nowhere in PhysicsClient's backend.
- `DeviceView.tsx` marks the skin zone "AT CAP" within 1 °C of 46 °C.

## Proposed design

### The physics

For two semi-infinite bodies brought into contact at temperatures `T_1`
and `T_2`, the interface temperature is constant in time and equal to the
effusivity-weighted mean above; it holds for touches of seconds to a few
minutes, before skin blood flow and the shell's finite thickness matter.
For long contact (a laptop on a lap for an hour) the contact temperature
drifts toward the surface temperature, and the model must say so.

Textbook properties (to be cited from one handbook; values used here for
the worked table, computed with a short script):

| Material | k (W/m·K) | ρ (kg/m³) | c (J/kg·K) | e (W·s^½/m²·K) |
|---|---|---|---|---|
| Aluminium | 237 | 2,700 | 900 | 24,000 |
| Magnesium alloy | 96 | 1,800 | 1,000 | 13,100 |
| Glass | 1.0 | 2,500 | 840 | 1,450 |
| ABS plastic | 0.17 | 1,050 | 1,400 | 500 |
| Skin (33 °C) | 0.37 | 1,100 | 3,400 | 1,180 |

Contact temperature at a skin temperature of 33 °C:

| Surface | 40 °C | 43 °C | 46 °C | 48 °C |
|---|---|---|---|---|
| Aluminium | 39.7 | 42.5 | 45.4 | 47.3 |
| Magnesium alloy | 39.4 | 42.2 | 44.9 | 46.8 |
| Glass | 36.9 | 38.5 | 40.2 | 41.3 |
| ABS plastic | 35.1 | 36.0 | 36.9 | 37.5 |

Inverted, the surface temperature that gives a 43 °C contact is 43.5 °C
for aluminium, 43.9 °C for magnesium, 51.1 °C for glass and 66.5 °C for
ABS. That is why touch-temperature standards set different limits for
metal, glass and plastic surfaces and by contact duration.

### In the twin

- `DeviceConfig.shell: {palm_rest, underside}` materials, each from a
  small table in `constants.py` with the properties and their source. The
  material of each product must be read from Dell's own product page or
  owner's manual; where Dell does not say, the preset carries "not stated"
  and the default stays today's behaviour.
- `SimState.skin_contact_c` (brief touch, the formula) and
  `skin_contact_long_c` (equal to `skin_temp_c`, the long-contact limit),
  so the drift is visible rather than hidden.
- `skin_cap_mode = "surface"` (today, default) or `"contact"`. Under
  `contact`, the cap compares contact temperature with a per-material,
  per-duration limit table. That table comes from the standard, not from
  this spec: IEC 62368-1's touch-temperature limits for accessible parts
  and ISO 13732-1's contact burn thresholds are the two to read, and every
  pinned limit must quote its table and edition. Until they are read, the
  `contact` mode uses the single 46 °C on contact temperature and says so.
- The lap scenario uses the long-contact value; the palm rest during
  typing uses the brief-touch value.

## Implementation steps

1. Read IEC 62368-1's touch-temperature table and ISO 13732-1 (current
   editions) and record the material and duration limits with quotes in
   `sources.json`; cite one handbook for the five material properties.
2. Read the shell material for each PhysicsClient preset's real product
   (Alienware 16, Alienware 18, the Alienware tower's side panel, Dell Pro
   Max 16 Plus) from Dell's pages or manuals; record "not stated" where
   Dell is silent.
3. Add `contact_temp_c(t_surface, t_skin, e_surface, e_skin)` with tests:
   equal effusivities give the mean; `e_surface → ∞` gives the surface
   temperature; the table above reproduces to 0.1 °C.
4. Add the config, state fields and `skin_cap_mode`; under `surface` the
   golden digest is unchanged.
5. A guided scenario, `same-heat-different-hand`: one workload, the same
   surface temperature on an aluminium and a plastic shell, and the
   contact cap throttling only the aluminium one.
6. Label the skin zone with both numbers ("surface 46°, feels 45°").

## Acceptance criteria

- Default behaviour and golden digest unchanged.
- Every material property and every limit in the `contact` table quotes a
  source; no product material is assumed.
- In `same-heat-different-hand`, the aluminium shell is skin-limited and
  the ABS shell is not, at the same watts and surface temperature.
- The lap scenario uses the long-contact value and says why.

## Effort estimate with reasoning

M, about 5 to 6 hours: one formula with tests, a material table, two
state fields and a mode flag, one scenario and a label, plus the reading
of two standards' tables and four product pages, which is most of the
time.

## Risks

- Standards text may be paywalled; if the limit tables cannot be read
  first-hand, ship the contact temperature as an explanation only and keep
  the single cap.
- Skin effusivity varies with perfusion and site (roughly 1,000 to 1,800);
  show the sensitivity on the tour rather than a single "feels like".
- Shell materials are often mixed (a metal palm rest over a plastic base);
  per-surface materials handle this, but only if Dell's pages say which.

## Status history

- 2026-12-07: Proposed. `constants.py`, `engine.py` and `DeviceView.tsx`
  read on `8a5be8a`; both tables computed with a short script from
  textbook properties, to be re-cited.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/feel.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
