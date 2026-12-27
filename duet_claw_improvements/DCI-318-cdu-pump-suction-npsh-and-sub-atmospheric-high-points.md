# DCI-318 Will PhysicsCDU's pumps cavitate: suction pressure from the expansion tank, the coolant's vapour pressure at return temperature, altitude and the strainer give NPSH available (about 23 m at the design point), a lost tank charge at 1,600 m with a loaded strainer leaves 2.4 m, a pump failure then doubles each survivor's need to about 4.5 m so the survivors cavitate, a tank piped to the discharge side cavitates at any temperature, and with the pumps stopped the rack's top runs 25 kPa below the room and draws air in through its vents (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-14

## Summary

PhysicsCDU models flow (pump curves, the `k^0.65` parallel law, the
manifold network) and heat (the exchanger, ride-through), but never
pressure in the absolute sense. A centrifugal pump needs the liquid at its
inlet to stay a margin above its vapour pressure. When it does not, vapour
bubbles form in the impeller eye and collapse on the vanes: flow and head
drop, the pump gets loud, and the vanes erode. In a closed secondary loop
nothing sets the absolute pressure except the expansion tank, so the
tank's charge, where it is piped, the site's altitude, the coolant's
temperature and the strainer's dirt together decide whether the pumps the
twin already models can deliver what it says they deliver.

This item works the problem out and adds it to the twin:

- **Net positive suction head available**, for a closed loop whose
  expansion tank joins at the pump suction:
  `NPSHa = (p_atm(h) + p_tank,g − Δp_suction − p_v(T_return)) / (ρ g)`.
- **What the pump needs** grows with its own flow: by the affinity laws
  `NPSHr(Q) ≈ NPSHr₀ (Q / Q₀)²` near the best-efficiency point. When one of
  three pumps fails and the controller holds the loop's flow, each
  survivor's flow rises 1.5 times and its need 2.25 times.
- **The point of no pressure change.** The tank fixes pressure only where
  it joins. Piped to the discharge side, it fixes the discharge, and the
  suction sits a full pump head lower.
- **High points when the pumps stop.** With no pump running, pressure at a
  point `Δz` above the tank's tee is `p_tank − ρ g Δz`. Below room
  pressure, automatic air vents and seals draw air in.

## Motivation

- The twin's `one-pump-down` and `no-spare` scenarios fail a pump and let
  the survivors carry the flow. That is exactly the step that raises each
  survivor's NPSH need, and the twin cannot say whether the survivors can
  actually do it.
- The `warm-water-day` scenario raises return temperatures; vapour
  pressure roughly doubles every 12 to 15 K in this range, so warm-water
  designs spend the suction margin.
- Ride-through (DCI-108) stops the CDU pumps when they are not on the UPS.
  The high-point result says what else happens then: the loop's top can go
  below room pressure and take in air, which the twin's restart does not
  model.
- No catalog item, `TWIN_IMPROVEMENTS.md` entry or `future_enhancements/`
  spec covers suction pressure, cavitation or air ingress (searched for
  "cavitation", "NPSH", "vapour pressure", "expansion tank").

## Current state

- `PhysicsCDU/backend/app/engine.py` (`add-ai-factory-twins`, `5f368ec`):
  `pump_flow_lpm(pumps_alive, setpoint_lpm)` with `Q_max(k) = Q_single ·
  k^0.65`; `twin_pump_curve()` and the manifold rig come from
  `from . import manifold as mf`; coolant properties from
  `from twinkit import fluids` (`COOLANT = fluids.DOWFROST_30V`).
  `fail-pump` and `restore-pump` events; `sec_return_c` on every step.
- `PhysicsCDU/backend/app/constants.py`: `flow_nominal_lpm` 340,
  `pump_single_flow_lpm` 210, `pump_parallel_exponent` 0.65,
  `pump_max_kw` 3.0, all estimates; `rho_pg25` and `cp_pg25` read from
  the fluids table at 32 °C.
- `PhysicsCDU/backend/app/presets.py`: three pumps on the standard and
  full-rack builds, two on `no-spare`.
- **Missing from git:** `twinkit/fluids.py` and
  `PhysicsCDU/backend/app/manifold.py` are imported but not committed
  (`15ddf9c5`; DCI-125 and DCI-068 are In progress). This item builds on
  both, so it waits for them (or for DCI-234's import check).
- Nothing in the engine knows an absolute pressure, a tank, an altitude
  or a vapour pressure.

## Proposed design

### Physics, worked through

**Atmosphere.** The 1976 standard atmosphere's troposphere:
`p_atm(h) = 101.325 (1 − 2.25577×10⁻⁵ h)^5.25588` kPa, so 101.3 kPa at sea
level, 83.5 kPa at 1,600 m and 70.1 kPa at 3,000 m. (DCI-320 puts this in
twinkit; this item uses it.)

**Vapour pressure of the coolant.** The twin's coolant is a propylene
glycol solution of about 30 %. Water's vapour pressure from the Antoine
equation (A 8.07131, B 1730.63, C 233.426, mmHg, 1 to 100 °C): 8.2 kPa at
42 °C, 15.7 at 55 °C, 19.9 at 60 °C and 31.1 at 70 °C. Raoult's law with the water mole fraction gives the
mixture: 30 % by volume is about 31 % by mass, so `x_w ≈ 0.905`, and the
glycol's own vapour pressure is two orders smaller and is left out. The
mixture: **7.4 kPa at 42 °C, 14.2 kPa at 55 °C, 18.0 kPa at 60 °C.**
Raoult's law assumes an activity coefficient of 1; the full item must
find a measured vapour-pressure table for the actual product or bound the
error.

**Density.** About 1,017 kg/m³ near 45 °C (to be taken from
`twinkit.fluids` at the return temperature), so `ρ g ≈ 9.98 kPa/m`.

**Suction losses.** Strainer 10 kPa clean at 340 L/min, 40 kPa loaded
(estimates; Δp ∝ Q²), plus 5 kPa of suction pipe and fittings.

**Pump need.** `NPSHr₀ = 2.0 m` at 113 L/min per pump (three pumps sharing
340 L/min), an estimate for a small end-suction pump; with two survivors
each pump carries 170 L/min, so `NPSHr ≈ 2.0 × 1.5² = 4.5 m`. ANSI/HI 9.6.1
recommends an NPSH margin ratio (NPSHa / NPSHr) of at least 1.1 to 1.3 for
this kind of service, and more for continuous duty; the twin uses 1.3 as
its warning line until the standard is read.

**Tank pressure with temperature.** A closed membrane tank's gas follows
Boyle's law as the coolant expands: `p_abs = p_fill,abs · V_g / (V_g − ΔV)`
with `ΔV = V_loop β ΔT`. For a 150 L loop, β ≈ 5×10⁻⁴ /K and 25 L of gas
filled at 150 kPa gauge at 20 °C, the gauge pressure is 159 kPa at 32 °C,
168 at 42 °C and 180 at 55 °C; with 12 L of gas, 170, 190 and 220. So a
warmer loop gains pressure, which partly pays for its higher vapour
pressure, and an undersized tank gains too much (relief valve). (All
estimates.)

### Results of the first pass (all estimates)

| Case | p_atm | Tank, gauge | Suction loss | Return | NPSHa | NPSHr | Ratio |
|---|---|---|---|---|---|---|---|
| Design, sea level | 101.3 | 150 | 15 | 42 °C | 22.9 m | 2.0 | 11.5 |
| Warm water, 1,600 m | 83.5 | 150 | 15 | 55 °C | 20.5 m | 2.0 | 10.2 |
| Tank charge lost, 1,600 m, clean strainer | 83.5 | 0 | 15 | 55 °C | 5.4 m | 2.0 | 2.7 |
| Charge lost, 1,600 m, strainer loaded | 83.5 | 0 | 45 | 55 °C | 2.4 m | 2.0 | **1.22** |
| Same, one pump failed | 83.5 | 0 | 45 | 55 °C | 2.4 m | 4.5 | **0.54** |
| Charge lost, sea level, loaded, one failed | 101.3 | 0 | 45 | 55 °C | 4.2 m | 4.5 | **0.94** |
| Charge kept, 1,600 m, loaded, one failed | 83.5 | 150 | 45 | 55 °C | 17.5 m | 4.5 | 3.9 |

The tank's charge is worth about 15 m of suction head, more than every
other term together. A lost charge alone leaves margin; a lost charge
plus a loaded strainer plus altitude leaves the healthy pumps under the
1.3 line, and **the pump failure the twin already plays then pushes the
survivors into cavitation**, at sea level as well as at 1,600 m.

**Onset temperatures** (solve `p_v(T) = p_atm + p_tank − Δp − k·NPSHr·ρg`):
with the charge lost, a loaded strainer and three pumps at 1,600 m,
cavitation starts at a return of about 61 °C and the 1.3 margin is lost at
about 52 °C; with one pump failed there is no temperature low enough. With
the charge lost and a clean strainer, the 1.3 line moves to about 80 °C.

**Tank on the discharge side.** With 250 kPa of pump head (estimate) and
the same 150 kPa charge at sea level, the suction would sit at
101.3 + 150 − 250 − 15 = −13.7 kPa absolute: impossible, so the loop
flashes at the impeller at any temperature. Moving the same tank to the
suction side changes nothing else and gives the design row above. Raising
the discharge-side charge to 300 kPa gauge brings the suction back to
136 kPa absolute.

**High points with the pumps stopped.** With the rack's top manifold
2.5 m above the tank's tee: charged at sea level, 226 kPa absolute (125
above the room); charge lost, 76 kPa at sea level and 59 kPa at 1,600 m,
**25 kPa below the room in both cases**. Running, friction between the
top and the suction raises the top by the return path's loss, so the
problem appears when the pumps stop: during a ride-through, a CDU pump
failure on a no-spare build, or maintenance.

### What the full item must add (the deep part)

1. **A measured NPSHr curve** (one published small-pump curve, scaled)
   and a check of the `Q²` affinity assumption against it, including the
   rise near run-out; replace the quadratic if it fails.
2. **Variable speed.** The CDU's controller runs survivors faster. At
   higher speed `NPSHr ∝ n²` too; combine speed and flow along the system
   curve the manifold already solves, and prove the survivors' NPSHr is
   monotone in the number of failed pumps.
3. **Local cavitation away from the pump.** Quick disconnects and
   balancing valves accelerate the flow; compute the cavitation index
   `σ = (p_local − p_v) / (½ ρ v²)` at each fitting from the manifold's
   solved flows and its loss coefficients, and find whether a fitting
   cavitates before the pump does at the hottest branch.
4. **Air ingress and its cost.** With the pumps stopped, integrate the
   inflow through an air vent (orifice law with an estimated area) over
   the stop's duration from DCI-108's ride-through, and carry the
   entrained volume into restart: the pumps' head derate with air
   fraction (a published correlation, or an estimate with a range).
5. **Precharge loss as a forecast.** A membrane tank loses gas by
   permeation; with an estimated rate, project suction pressure at a fixed
   temperature over months, and give the date the margin ratio crosses
   1.3. This is the twin's failure-prediction feature: a trend on a
   pressure sensor most CDUs already have.
6. **Proofs and checks:** NPSHa is linear in charge and altitude pressure
   and monotone decreasing in temperature and strainer load (property
   tests); the table above reproduced within 1 % by
   `tools/cdu_npsh_tables.py`; the tank-placement result as a test that
   swaps the tee and changes nothing else.

### Data model

- `LoopPressureConfig` (on `CduConfig`): `site_altitude_m`,
  `tank_fill_kpa_g`, `tank_gas_l`, `loop_volume_l`, `tank_location`
  (`"suction"` / `"discharge"`), `strainer_dp_clean_kpa`,
  `strainer_load` (1.0 clean, 4.0 loaded), `high_point_m`.
- Constants (each `estimated=True` until read): `npshr0_m`,
  `npshr_flow_lpm`, `pump_head_kpa`, `npsh_margin_ratio` (1.3),
  `coolant_x_water`, `coolant_beta_per_k`, `vent_area_mm2`.
- New step fields: `suction_kpa_abs`, `vapour_kpa`, `npsha_m`,
  `npshr_m`, `npsh_ratio`, `high_point_kpa_abs`, `high_point_below_room`
  (bool), `cavitating` (bool).
- Events: `lose-tank-charge`, `load-strainer`, `clean-strainer`.

### Algorithm

Each step, after the existing flow solve: tank pressure from Boyle with
the current mean coolant temperature; suction pressure from the tank,
the strainer (∝ Q²) and the suction loss (or, for a discharge-side tank,
minus the pump head); vapour pressure at `sec_return_c`; NPSHa and the
survivors' NPSHr; the high point's pressure from the tank with or
without running friction. When the ratio falls below 1, derate the
survivors' head by a cavitation factor (an estimate, with its range) and
let the existing flow and heat solve carry the consequence.

## Implementation steps

1. Wait for (or commit) `twinkit/fluids.py` and
   `PhysicsCDU/backend/app/manifold.py`; with DCI-320, take `p_atm(h)`
   from `twinkit`.
2. Write `PhysicsCDU/spec_npsh.md` with the derivations above, the Raoult
   bound and the high-point argument, and `tools/cdu_npsh_tables.py`
   reproducing both tables and the onset temperatures.
3. Read ANSI/HI 9.6.1 (margin ratios), one published small-pump NPSHr
   curve and a propylene-glycol vapour-pressure table; replace estimates
   where they are found and record each source.
4. Write `PhysicsCDU/backend/app/npsh.py` (pure functions) with property
   tests and the pinned tables; then the config, step fields and events,
   with every existing golden unchanged when `LoopPressureConfig` is
   absent.
5. Add a `lost-charge-at-altitude` scenario (1,600 m, charge lost at
   t = 60, strainer loaded at t = 120, pump 1 fails at t = 300) and a
   `tank-on-discharge` lab.
6. Do the deep part (items 1 to 5 above) as a second commit, each with its
   own tests.

## Acceptance criteria

- `tools/cdu_npsh_tables.py` reproduces every NPSHa in the first table
  within 0.05 m and the onset temperatures within 0.5 K.
- The `lost-charge-at-altitude` golden shows the ratio above 1.3, then
  below it after the strainer loads, then below 1 after the pump fails,
  with the step text naming the cause.
- Swapping `tank_location` to `"discharge"` makes `cavitating` true at
  every running step, and nothing else in the config changes.
- With the pumps stopped and the charge lost, `high_point_below_room` is
  true at 2.5 m; with the charge kept, false.
- All existing PhysicsCDU goldens unchanged.

## Effort estimate

XL, **Deep reasoning** (~400k to 700k tokens): the first pass is algebra,
but the full item needs a pump-curve check of the affinity assumption,
a variable-speed solve on the existing manifold, local cavitation indices
at every fitting, an air-ingress integration that joins DCI-108's
ride-through, and a permeation forecast, each derived, bounded and tested
against hand calculations. Most of the tokens are verification.

## Risks

- Every pump and strainer figure here is an estimate; Dell publishes no
  CDU suction data. The twin must present the results as a mechanism with
  ranges, not as a property of a Dell product.
- Raoult's law for propylene glycol and water is an approximation; the
  error should be bounded with a measured table before any onset
  temperature is shown.
- The tank model ignores dissolved gas, which comes out of solution before
  vapour forms and makes real loops noisier earlier. Say so in the twin's
  copy.
- The work depends on two uncommitted modules (DCI-068, DCI-125).

## Status history

- 2026-12-14: Proposed (catalog run, sixty-fourth batch). Tables computed
  for this spec in a scratch script (not kept) from the formulas above;
  every input except the standard atmosphere and the Antoine constants is
  an estimate. PhysicsCDU read on `add-ai-factory-twins` (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
