# DCI-072 Dell Pro Rugged 12 Tablet (RA02260) twin: sealed against water jets, so the shell is the heatsink, and sun, screen and processor share one heat budget

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

A twin of the Dell Pro Rugged 12 Tablet, model RA02260: a 12-inch, IP66
tablet with a 1,200-nit touch screen and an Intel Core Ultra processor. The
one idea: a device sealed against dust and powerful water jets has no open
air path, so every watt leaves through its outer surface. Out in the sun,
three things draw on that one surface budget: the processor, the backlight
running at full brightness so the screen stays readable, and the sunlight
the shell absorbs. The twin shows a field worker's shift where the screen
stays readable and the processor holds its clock in the shade, and where, in
direct summer sun, either the brightness or the clock has to give. That
story is not told by `DellProRugged14`, whose lesson is two hot-swap
battery bays on a semi-rugged IP53 laptop.

## Motivation

The repo has a semi-rugged laptop (`DellProRugged14`), a rugged edge server
(`PhysicsXR`) and a client physics engine (`PhysicsClient`), but no fully
sealed device and no model of solar load. "Why does my rugged tablet dim
itself in the sun?" is a real field question with a physical answer, and the
answer generalises to every sealed enclosure the repo might add later.

## Confirmed on dell.com (2026-12-06)

- **Product page, UK store** (`dell.com/en-uk/shop/laptops-2-in-1-pcs/dell-pro-rugged-12-tablet/spd/dell-pro-ra02260-rugged-tablet/...`),
  read from a stored copy retrieved 2026-12-04, quoted figures for the
  configuration shown: "Intel Core Ultra 5 236V vPro (8 Cores, up to 4.7 GHz)
  40 TOPS NPU"; display "30.5cm (12"), Touch, FHD+, 60Hz, WVA, 1200 nits,
  Anti-Glare, stylus"; "2 Cell 35.6 Whr Battery", with a "Secondary Battery"
  option listed; "IP66" (page description); weight from 2.89 lb (1.31 kg);
  29.60 × 301.00 × 208.00 mm; "2 Thunderbolt 4 (40 Gbps) with DisplayPort Alt
  Mode/USB4/Power Delivery" and "1 USB 3.2 Gen 1 (5 Gbps) port with
  PowerShare", plus optional top and side bays. Price shown £3,451.20 for
  that configuration, with Buy Now and Add to Basket buttons and a notice
  that the action was unavailable because of a technical issue.
- **US and Canada product URLs** returned by search
  (`dell.com/en-us/shop/cty/pdp/spd/dell-pro-ra02260-rugged-tablet`, and the
  `en-ca` page) redirected to the store home page when fetched on
  2026-12-06, so US availability is unconfirmed. The search results list
  the product in the Australia, New Zealand, Hong Kong, Ireland, UK and
  Canada stores.
- **Not read, and required before coding** (the spec forbids inventing
  them): the drop height and MIL-STD-810 test list, the operating and
  storage temperature ranges, whether the cooling is fanless or a sealed
  internal fan, the secondary battery's capacity and whether it hot-swaps,
  the display's reflectance or contrast figure, and the processor's base
  and maximum power from Intel's own page for the Core Ultra 5 236V.

The model number RA02260 and "Rugged 12" appear nowhere on `main` or
`add-ai-factory-twins`.

## Current state

- `DellProRugged14/` (`add-ai-factory-twins`, `8a5be8a`): the hot-swap
  field-shift twin (two 53.5 Wh bays, IP53, 1,100-nit option). Its shift
  table includes "80 min outdoors, 1,100 nits + 5G" as a power draw only;
  there is no thermal or solar term.
- `PhysicsClient/`: client physics (battery, fan noise as a quadratic in
  dB, battery health as a slider). No sealed-enclosure or solar model.
- `PhysicsXR/`: hostile inlet temperatures for a fan-cooled server.
- `scripts/new_twin.py` scaffolds a twin; `twinkit` supplies leveling,
  labs, units, golden digests and the static API.

## Proposed design

### Physics (all coefficients illustrative until sourced, flagged `estimated=True`)

Steady state, one lumped shell at temperature `T_s` in ambient `T_a`:

    P_cpu + P_bl + α · A_sun · G  =  h_c · A · (T_s − T_a)  +  ε σ A (T_s⁴ − T_sky,eff⁴)

- `G` is solar irradiance on the face (0 in shade, up to roughly 1,000 W/m²
  in clear midday sun, a standard engineering figure to cite), `A_sun` the
  sunlit face area (from 301 × 208 mm, 0.0626 m² for one face), `α` the
  shell's solar absorptance (dark rubberised shell high, to be sourced),
  `A` the total surface area from the box dimensions (about 0.15 m²).
- `h_c` natural convection (a few W/m²K, cited from a heat-transfer text),
  `ε` emissivity, `T_sky,eff` an effective radiant surround.
- Backlight power `P_bl = k_bl · L` for luminance `L` in nits; `k_bl` from a
  cited panel efficacy, never from Dell.
- Readability: ambient contrast ratio
  `ACR = (L + R·E/π) / (L·(1/CR) + R·E/π)` with illuminance `E` in lux
  (around 100,000 in direct sun), panel reflectance `R` and native contrast
  `CR`. A readability threshold (ACR ≥ 3, cited from display-readability
  literature) sets the brightness the worker needs; the twin asks for that
  `L` and the thermal limit decides whether it gets it.
- Limits: a skin-temperature limit for a handheld device (cited from a
  standard such as IEC 62368-1's touch-temperature tables) and the
  processor's junction limit with a fixed `R_jc + R_spreader` from die to
  shell.
- Controller: priority order is a product decision to confirm, not
  assumed. The twin offers two policies, "screen first" (cut processor
  power to hold brightness) and "clock first" (dim to hold clock), and shows
  both.

### Engine and trace

- `simulate(scenario)` steps a shift (minutes) with a first-order shell
  time constant `τ = m·c / (h_eff·A)` (mass 1.31 kg, `c` of the shell
  material cited), events "walk into sun", "back in the truck", "rain"
  (rain raises `h_c` and cuts `G`).
- `SimState`: `shell_c`, `cpu_w`, `backlight_w`, `solar_w`, `nits_wanted`,
  `nits_given`, `acr`, `clock_ghz`, `battery_wh_left`, `limit` (which limit
  binds: none, skin, junction, battery).
- Invariants (pytest): heat balance closes every tick in steady state to
  1e-6 W; `nits_given ≤ nits_wanted ≤ 1200`; shell never exceeds the skin
  limit by more than one tick's overshoot; battery monotone without a
  charger; shade with no solar never limits at the default workload.

### Story beats

1. Shade, 25 °C: full brightness not needed, full clock.
2. Direct sun, 35 °C: readability needs most of 1,200 nits; solar load
   alone is tens of watts on the face; the shell hits the skin limit and the
   chosen policy gives up clock or brightness. The hero number is the
   processor watts left after the sun and the screen take their share.
3. Rain: convection rises, solar falls, both come back.
4. The secondary battery: added only once its capacity is confirmed.

## Implementation steps

1. Re-read the product page live in a US or UK store, the owner's manual
   (temperature ranges, drop and MIL-STD list, cooling, secondary battery)
   and Intel's 236V page; record each figure with its source in
   `DellProRugged12Tablet/README.md`. Stop and report if the page no longer
   lists the product.
2. Source the physics constants (solar irradiance, natural convection,
   absorptance, emissivity, panel efficacy, readability threshold, skin
   limit) with citations in `constants.py`.
3. Scaffold `DellProRugged12Tablet` with `scripts/new_twin.py`, engine as
   above, anatomy (shell, panel and backlight, processor, battery, bays),
   presets, labs and Explain entries at three reading levels.
4. Tests: the invariants above, the two policies' limiting cases, and a
   hand-computed steady-state check written into `MODEL.md`.
5. Register the twin in `components.json`, the glossary, cross-refs and the
   fact-consistency check (`DCI-015`) so its 1,200 nits and 35.6 Wh agree
   wherever they appear.

## Acceptance criteria

- Every Dell figure in the twin carries a dell.com source and date; no
  figure in the "Not read" list appears until sourced.
- The sun scenario shows a binding limit and the two policies differ in
  what they give up; the shade scenario binds nothing.
- `MODEL.md` contains one hand-computed steady state that the engine matches
  to 0.1 °C.
- The twin passes the repo's shared checks (units, golden digests, budgets,
  contrast).

## Effort estimate with reasoning

**L (1 to 2 days).** A new twin from the scaffold, with a small but new
physics model (radiation plus solar load plus readability) that needs
sourcing for about eight constants, plus the usual anatomy, labs and copy.

## Risks

- Dell's US page did not load; the product may be regional or between
  refreshes. Step 1 re-checks before any code.
- Solar-load numbers are sensitive to absorptance and orientation; the twin
  presents them as a mental model, and the sensitivity sweep (DCI-050) will
  flag them.
- If Dell publishes a different thermal policy for this tablet, the twin
  adopts Dell's policy and drops the toggle.

## Status history

- 2026-12-06: Proposed. Product confirmed on dell.com (UK page, stored copy
  of 2026-12-04, Buy Now and Add to Basket shown); both branches searched
  for RA02260 and "Rugged 12" with no hits; `DellProRugged14` read to keep
  the story distinct.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
