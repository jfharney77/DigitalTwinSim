# DCI-282 Dell 100W USB-C GaN Ultra Slim Adapter (492-BDNJ) in PhysicsClient: the brick's own heat, a load curve in place of the flat 90 %, and why the adapter runs about 37 to 54 K above the room at 100 W but only 13 to 19 K at a 45 W working load

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-13

## Summary

Dell sells a **Dell 100W USB-C GaN Ultra Slim Adapter**. Dell's US site
lists it as part 492-BDNJ (manufacturer part 5YXW8) at **$69.99**
(dell.com US search results page, stored copy read 2026-12-13; the
product detail page itself rendered only as the accessories category
this run). Neither branch models it: PhysicsClient's adapters are a
wattage list (`CHARGER_W = [130, 165, 180, 240, 280, 330]` plus the
Pro Max 14's 100 W preset) converted at one flat
`charger_efficiency = 0.90` (marked an estimate, "GaN/brick adapter
class"), and no twin gives an adapter a temperature.

This item adds the adapter as PhysicsClient's first named power brick,
with:

1. **A load-dependent loss curve** in place of the flat 0.90:
   `loss(P) = a + b·P + c·P²` (fixed, switching and conduction losses).
2. **The brick's own temperature**: its losses leave through its
   surface, so its rise above the room follows the laptop's work, not
   the label.
3. **Its idle draw** with the laptop unplugged.

The lesson: a 100 W adapter is not "100 W of heat somewhere else". At
the twin's estimated curve it sheds 8.7 W at full load from about 123
cm³, enough for a 37 to 54 K surface rise, and 3.1 W at a 45 W working
load, 13 to 19 K. The GaN part is why the body can be this small, and
the small body is why where you put it (on a desk, on a carpet, in a
bag) matters.

## Motivation

- PhysicsClient's pm14-100w preset already teaches that the Pro Max 14
  on its 100 W adapter leans on the battery in a burst. The adapter is
  the other half of that story and is drawn as a box with no physics.
- "My charger is hot" is the most common adapter question; the twin can
  answer it with an energy balance instead of a reassurance.
- The flat 0.90 overstates wall power at full load (111.1 W in for
  100 W out, against 108.7 W on the curve below) and understates it at
  light load, where fixed losses dominate.

## Current state

- `PhysicsClient/backend/app/constants.py`: `charger_efficiency` 0.90,
  estimated.
- `PhysicsClient/backend/app/engine.py` (lines ~336 to 367):
  `adapter_dc` and `ac_w = adapter_dc / eff`.
- `PhysicsClient/backend/app/models.py`: `CHARGER_W`.
- `PhysicsClient/backend/app/presets.py`: `PM14_100W` (`charger_w=100`)
  and the pm14-100w / pm14-130w pair.
- No adapter temperature or idle draw anywhere in the repo.

## Facts and their sources

| Fact | Value | Source |
|---|---|---|
| Name, Dell part, maker part, price | Dell 100W USB-C GaN Ultra Slim Adapter, 492-BDNJ, 5YXW8, $69.99 | dell.com US search page, stored copy read 2026-12-13 |
| Output | 100 W; 5, 9, 15, 20 V | reseller-hosted Dell spec sheet ("Dell - USB-C power adapter - Gallium Nitride (GaN), ultra slim - 100 Watt", UK variant X3DWK); confirm on Dell's own page |
| Input | AC 100 to 240 V, 50/60 Hz | same sheet |
| Size | 5.5 × 10.2 × 2.2 cm (123.4 cm³) | same sheet |
| Weight | 330 g | same sheet; heavy for "ultra slim", may include the cord, flag |
| Operating temperature | 0 to 40 °C | same sheet |
| Efficiency curve | not published | estimates below |

Never put an estimate in the twin's catalog as a Dell figure. Before
building, read Dell's own detail page for 492-BDNJ (and the en-ie /
en-uk 492-BDNM page) to confirm or replace every "same sheet" row.

## Proposed design

### Loss curve (estimates, marked as such)

`loss(P) = 0.4 + 0.0402·P + 4.28e-4·P²` W, fitted to an assumed 93.5 %
at 50 W and 92.0 % at 100 W with 0.4 W of fixed active-mode loss.

| Output W | Loss W | Efficiency |
|---|---|---|
| 10 | 0.84 | 92.2 % |
| 25 | 1.67 | 93.7 % |
| 45 | 3.08 | 93.6 % |
| 50 | 3.48 | 93.5 % |
| 75 | 5.82 | 92.8 % |
| 100 | 8.70 | 92.0 % |

The average of 25/50/75/100 % is 93.0 %, above the 88 % the US DOE
Level VI rule sets for this class (recalled; read 10 CFR 430 Subpart B
Appendix Z before quoting). No-load draw is a separate input, default
0.1 W (estimate; Level VI's cap for this class is 0.21 W, recalled).

### Brick temperature

Steady state: `ΔT = loss / (h · A)`, with `h ≈ 13 W/m²K` (natural
convection about 6.5 plus radiation about 6.5 at ε 0.9, estimate) and
`A` the free surface: 181.3 cm² with all six faces exposed, 125.2 cm²
lying on a desk that insulates its 56.1 cm² base.

| Load | Loss | Rise, all faces | Rise, on a desk |
|---|---|---|---|
| 45 W | 3.08 W | 13.1 K | 18.9 K |
| 100 W | 8.70 W | 36.9 K | 53.5 K |

At the sheet's 40 °C ceiling and full load the desk case reaches about
93 °C, which is why the rated ambient stops at 40 °C. In a bag the
convection term collapses and the model has no steady state below the
adapter's protection: the trace shows it as "derate or shut off", not a
temperature. A first-order lag with time constant `m·c / (h·A)` (330 g
× about 900 J/kg·K for potting and plastic, estimate) gives
a time constant of about 21 minutes with all faces free and 30 minutes on a desk, so a 10-minute burst never reaches
the steady rise.

### Twin changes

- `twinkit/adapter.py` (or `PhysicsClient/backend/app/adapter.py` if the
  shared kit is not ready): `AdapterSpec` (name, part, watts, volts,
  dims, loss coefficients with `estimated` flags and sources),
  `loss_w(p)`, `wall_w(p)`, `surface_rise_k(p, placement)`,
  `step_temp(t_prev, p, dt)`.
- `DeviceConfig.adapter_id` (default `None` keeps the flat 0.90 and every
  golden trace byte-identical); the pm14-100w preset gains
  `adapter_id="dell-gan-100w"` only in a new preset pair, "on a desk" and
  "on a sofa cushion" (h 8, base and one side covered, estimate).
- Trace fields `adapterLossW`, `adapterSurfaceC`, `adapterWallW`
  (omitted when no adapter is named, so older presets serialize as
  before).
- `DeviceView` (or DCI-101's watt bar if built first): the adapter box
  gains a loss sliver and a temperature tick.

## Implementation steps

1. Read Dell's detail page for 492-BDNJ live; record each figure with
   its URL and date in `PhysicsClient/sources.json`.
2. Write the adapter module and tests: the table above at four points
   (within 0.01 W), the DOE average ≥ 0.88, rise 36.9 / 53.5 K at 100 W.
3. Add the preset pair and trace fields; pin the new presets' goldens.
4. Draw the loss sliver and temperature tick.
5. Add the catalog entry with every estimate labeled.

## Acceptance criteria

- With no `adapter_id`, every existing PhysicsClient golden is unchanged.
- The new presets show `adapterWallW` 108.7 W at 100 W out and 48.1 W at
  45 W out; `adapterSurfaceC` approaches 25 + 53.5 °C at full load on a
  desk with the stated time constant.
- Every Dell figure in the catalog cites a Dell page with a date; every
  other number is marked as an estimate.

## Effort estimate with reasoning

L (about a day): a new module with tests, a config field threaded
through an engine that several presets share, two presets with golden
traces, a drawing change and the source work on Dell's pages.

## Risks

- Dell's detail page did not render this run; the size, weight and
  voltages are from a reseller-hosted Dell sheet and may differ by
  region (BDNJ US, BDNM UK/IE, BDNY AU).
- The loss curve and `h` are estimates; the lesson (rise follows load,
  placement matters) holds across a ±30 % sweep, the exact degrees do
  not.
- A surface temperature can read as a safety claim. The copy must say
  it is a model, and quote no touch-temperature limit until IEC 62368-1's
  table has been read.

## Status history

- 2026-12-13: Proposed (16:00 ET slot). Product confirmed on dell.com's
  US search page (stored copy, $69.99); physical figures from a
  reseller-hosted Dell sheet, flagged to confirm; loss and temperature
  figures from a scratch script, all estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
