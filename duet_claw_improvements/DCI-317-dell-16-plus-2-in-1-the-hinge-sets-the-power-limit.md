# DCI-317 Dell 16 Plus 2-in-1 (DB06250) in PhysicsClient: the hinge sets the power limit. Five postures put different surfaces against a person and different vents against the room, so the same 17 W Core Ultra 5 226V holds its base power on a desk or in tent mode, about 12 W on a lap and about 9 W held as a 2.05 kg tablet, just above Intel's 8 W minimum assured power (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-14

## Summary

Every laptop in PhysicsClient has one shape. Its environment has a single
boolean, `on_lap`, which multiplies the thermal budget by an estimated
0.70 because the bottom intake is blocked. A convertible breaks that
model: its 360° hinge turns one machine into a laptop, a tent, a stand
and a tablet, and each posture changes which surface touches a person,
for how long, and which vents face the room.

The **Dell 16 Plus 2-in-1 (DB06250)** is Dell's current 16-inch
convertible. dell.com's US product page (stored copy read 2026-12-13,
fetched for this spec on 2026-12-14) lists it from **$1,429.99**, with
Add to Cart, and these facts:

| Fact | dell.com |
|---|---|
| Processors | Intel Core Ultra 5 226V ("8 Cores, up to 4.5 GHz, 40 TOPS NPU"), Core Ultra 7 256V and 258V, Core Ultra 9 288V (the Ultra 9 builds marked Out of Stock) |
| Prices | $1,429.99 (Ultra 5 226V, 16 GB, 512 GB, FHD+), $1,629.99 (Ultra 7 256V, 16 GB, 1 TB), $2,279.99 (Ultra 7 258V, 32 GB, QHD+), $2,429.99 (Ultra 9 288V) |
| Memory | "16 GB LPDDR5x, up to 8533 MT/s (onboard)", 32 GB option |
| Display | "16 in FHD+ (1920x1200) Antiglare, Touch, 300 Nits, 60 Hz"; QHD+ (2560x1600) on some builds |
| Battery | "4-Cell 64Whr (Integrated)" |
| Weight | "Starting weight : 4.52 lb (2.05 kg)" |
| Size | 16.99 × 356.78 × 250.60 mm |
| Materials | LCD cover and base cover aluminium; bezel and palmrest plastic |
| Ports | USB 3.2 Gen 1 Type-A, USB 3.2 Gen 2 Type-C with DisplayPort 1.4 and Power Delivery, Thunderbolt 4 with DisplayPort 2.1 and Power Delivery, HDMI 2.1, audio jack |

The page lists no adapter wattage, no pen, no vent locations and no
operating temperature, and its spec table does not say "360°"; the hinge
is described only in the page's review summary ("versatile hinge" between
laptop and tablet modes). The base processor's power figures come from
Intel's specification page for the Core Ultra 5 226V (fetched
2026-12-14): **Processor Base Power 17 W, Maximum Turbo Power 37 W,
Minimum Assured Power 8 W**.

The lesson this twin adds: **the posture, not the processor, sets the
sustained watts.** With PhysicsClient's own skin cap (46 °C, estimate) and
a per-posture budget factor, the first pass gives:

| Posture | What touches a person | Vents | Budget factor (estimate) | Sustained package power |
|---|---|---|---|---|
| Laptop on a desk | plastic palmrest, wrists | free | 1.00 | 17 W (base power) |
| Tent | nothing for long | free | 1.00 | 17 W |
| Stand (keyboard face down) | nothing for long | free if the intake is on the bottom cover, which then faces up | 1.00 | 17 W |
| Laptop on a lap | bottom cover (aluminium) on thighs | bottom intake blocked | 0.70 (the twin's existing constant) | 11.9 W |
| Tablet, held | aluminium base cover in both hands, the lid against the base | base cover pressed to the back of the lid | 0.55 | 9.4 W |

(The desk figure assumes Dell runs the 226V at Intel's base power; Dell
publishes no power limit, so this is the twin's assumption. The 0.55 is
an estimate.)

Two further results come out of the twin's existing contact model
(DCI-105's effusivity formula, `T = (e₁T₁ + e₂T₂)/(e₁ + e₂)`, with the
constants PhysicsClient already carries):

- **Held as a tablet, the hands are on metal.** With aluminium's
  effusivity (about 23,950) against skin's (about 1,180), the first touch
  feels within 1 K of the surface temperature, while a plastic palmrest
  of ABS (about 500) at the same temperature feels much cooler: a 46 °C
  first-touch cap, with skin at 33 °C, allows about 46.6 °C on aluminium
  but about 77 °C on ABS. So the posture that blocks the vents is also the one where a
  person touches the material that passes heat fastest.
- **The tablet's floor.** 9.4 W leaves 1.4 W above Intel's 8 W minimum
  assured power. A posture factor below 0.47 would ask the processor for
  less than Intel assures it can run at, which the twin should show as
  the point where the skin cap, not the workload, sets performance.

## Motivation

- A convertible is a different thermal object from a clamshell, and no
  PhysicsClient preset or other twin models one. The Dell Pro Rugged 12
  tablet (DCI-072) is a slate, not a hinge.
- `on_lap` already exists, so the posture model is a generalisation of a
  rule the twin has, not a new mechanism.
- It is a current consumer product at a mainstream price, on dell.com with
  Add to Cart, unlike several monitors this catalog had to drop.

## Current state

- `PhysicsClient/backend/app/engine.py`: `env.on_lap` multiplies the
  budget by `on_lap_budget_factor` (0.70, estimate) and the
  `set-on-lap` event toggles it with the message "Moved onto a lap —
  bottom intake blocked"; `contact_temp()` (DCI-105, partly built) gives
  the interface temperature of skin on a surface.
- `PhysicsClient/backend/app/constants.py`: `skin_cap_c` 46 °C (estimate);
  `ShellMaterialProps` rows for aluminium and plastics; skin effusivity
  range 1,000 to 1,800.
- `PhysicsClient/backend/app/presets.py`: Alienware, Pro Max Plus, Pro
  Max 14 and two illustrative shell presets; no convertible.
- `DellPro14Premium`, `DellXPS14` and the catalog's laptop items model
  clamshells only.

## Proposed design

### Data model

- `Posture = Literal["desk", "lap", "tent", "stand", "tablet-held",
  "tablet-flat"]` in `models.py`, replacing nothing: `on_lap = True` maps
  to `posture = "lap"` so every existing preset and golden is unchanged.
- `PostureRule` (constants, each with source and `estimated`):
  `budget_factor`, `touched_surface` (`palmrest`, `bottom`, `lid-back`,
  `none`), `contact_minutes` (how long a person stays on it),
  `intake_open` (bool).
- `ConvertibleConfig` on the device: `hinge_degrees` (360 only if a Dell
  document says so), `base_cover_material`, `palmrest_material`,
  `intake_face` (`bottom`, `side`, `rear`, from the service manual).
- New step fields: `posture`, `posture_budget_w`, `touched_material`,
  `first_touch_c` (the contact model on the touched surface).

### Algorithm

For each step: budget = posture rule factor × the device's desk budget;
the skin cap is applied to the touched surface's interface temperature
from `contact_temp()`; the governing limit is the lowest of the Tj limit,
the skin-cap power and the posture budget, and the step names which one
governs. A `set-posture` event replaces `set-on-lap` (which stays as an
alias).

### Preset and scenario

- `dell-16-plus-2in1` preset: Ultra 5 226V, 17 / 37 / 8 W from Intel's
  page, 64 Wh, 2.05 kg, aluminium base cover and plastic palmrest from
  dell.com.
- `fold-it-back` scenario: a video call on the desk, then tent, then
  picked up as a tablet, then put on a lap; the counter shows which limit
  governs at each step.

## Implementation steps

1. Read the Dell 16 Plus 2-in-1 (DB06250) Owner's Manual or Service Manual
   on dell.com for the hinge range, the vent locations and any operating
   temperature; record each figure with its page. If the intake is not on
   the bottom cover, change the stand and tablet rows' `intake_open` and
   say so in the spec's status history.
2. Add `Posture`, `PostureRule` and the alias for `on_lap`; regenerate no
   goldens (they must be unchanged).
3. Add the convertible fields, the preset and the `fold-it-back` scenario
   with its golden and a Vitest case for the posture chip in the controls.
4. Pin the first-pass table (17 / 17 / 17 / 11.9 / 9.4 W) with the factors
   named as estimates, and the aluminium and ABS first-touch caps (46.6
   and about 77 °C) from the existing material rows.
5. Add the dell.com and Intel pages to the twin's `sources.json` with
   their read dates; add the product to `status_watch.json` and, if DCI-315
   has landed, its $1,429.99 to `price_watch.json`.

## Acceptance criteria

- Every existing PhysicsClient golden is unchanged.
- The new preset's facts each carry a dell.com or Intel source; no
  adapter wattage, vent location or hinge angle appears without one.
- `fold-it-back` shows the governing limit changing from base power (desk,
  tent) to posture budget (lap, tablet-held), with the tablet step at
  least 8 W and the step text naming the touched material.
- A property test: lowering any posture factor never raises that step's
  sustained power.

## Effort estimate

L (1 to 1.5 days): a new enum and rule table threaded through an engine
that already has the lap case, one preset with a sourced fact table, one
scenario with goldens, a controls chip, and the manual read. No new
physics beyond the existing contact model.

## Risks

- Dell publishes no power limits or posture policy for this model. The
  factors are the twin's estimates and must say so in every step text.
- The vent locations decide two rows; until the manual is read they are
  assumptions (step 1 is first for that reason).
- The page's stored copy also showed a "technical issue" notice on adding
  to cart. Availability should be re-checked on the day the item is built.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-fourth batch). dell.com US
  DB06250 page (stored copy 2026-12-13) and Intel's Core Ultra 5 226V
  specification page (stored copy 2026-12-14) read for this spec.
  PhysicsClient's `on_lap` and contact model read on `add-ai-factory-twins`
  (`5f368ec`). First-pass factors other than 0.70 are estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
