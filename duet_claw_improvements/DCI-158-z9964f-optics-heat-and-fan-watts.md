# DCI-158 How hot the 64 optics run in DellPowerSwitchZ9964F, and what the fans pay for it: at 27 °C inlet about 105 W of fans with the ports facing the cold aisle against 328 W facing the hot one, an inlet ceiling of 45 °C against 35 °C, and why the liquid-cooled FL saves 780 W only at its worst case

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-09

## Summary

`DellPowerSwitchZ9964F` models the fabric arithmetic of a 102.4 Tb/s
switch (radix 512, two tiers to 131,072 endpoints) and quotes Dell's
maximum power: 4,987 W for the air-cooled 3U Z9964F-ON and 4,207 W for
the liquid-cooled 2U Z9964FL-ON (`anatomy.py` stats, Dell's networking
quick reference guide). Nothing in the twin says where that heat is,
how the 64 OSFP224 modules on the front panel stay inside their case
limit, or what the 780 W difference between the two models is made of.

This item adds a physically grounded thermal model of the air-cooled
switch, small enough to solve in closed form or by bisection, with the
two questions an operator actually faces:

1. **Which way should the switch face?** The catalog says the Z9964F
   takes "either airflow direction". With the ports facing the cold
   aisle (port-side intake) the optics breathe inlet air; facing the
   hot aisle (port-side exhaust) they breathe air the ASIC, the power
   supplies and the fans have already heated, about 10 K hotter.
2. **What does the fan wall cost, and when does liquid pay?** Fan power
   goes as the cube of speed, so the needed speed's dependence on inlet
   temperature and direction dominates the switch's overhead.

Worked numbers from a scratch script (every input except Dell's two
power figures and the port count is an estimate, listed below): at
27 °C inlet the fans need about 105 W with port-side intake and 328 W
with port-side exhaust; at 35 °C, 227 W and 772 W. The exhaust
orientation reaches full fan speed at 35.3 °C inlet and the intake
orientation at 45 °C. At 35 °C exhaust the model's fan draw, 772 W,
is close to the 780 W gap between Dell's two maximum figures, which is
consistent with that gap being the fan wall at its worst case. At a
typical 27 °C inlet with ports facing the cold aisle, the liquid model
saves about 105 W of fans, not 780 W.

## Motivation

The twin's lesson is "radix removes a tier". Its 131,072-endpoint
two-tier fabric is 768 switches. The same fabric's fan bill differs by
about 223 W a switch between the two orientations at 27 °C, which is
about 1.95 MWh a year per switch and about 1.5 GWh a year for the
fabric. That is a decision made once, at racking, and never revisited;
the twin is the place to show it. The item is also the first catalog
item on this twin, and no `TWIN_IMPROVEMENTS.md` entry or
`future_enhancements/` spec covers switch or optics thermals (searched
on 2026-12-09).

## Current state

- `backend/app/engine.py`: `SWITCH_MAX_WATTS = 4_987`,
  `CF_SWITCH_MAX_WATTS = 2_848` (the 51.2 Tb/s counterfactual), radix
  and tier functions, `max_kw(switches, watts_each)` for the fabric.
- `anatomy.py`: 64 OSFP224 cages on the front panel; stats give
  "4,987 W (F) · 4,207 W (FL)". `catalog.py` describes the F as 3U,
  air, either airflow direction, and the FL as 2U ORv3, 100 % direct
  liquid cooled, no fan wall.
- No per-component power, airflow, fan or temperature field exists.

## Proposed design

### Model

Symbols: inlet air T_in (°C); fan speed fraction s ∈ (0, 1]; volume
flow V̇(s) = V̇_max·s; fan power P_f(s) = P_fmax·s³ (fan affinity laws);
air heat capacity per volume ρc_p ≈ 1,168 J/(m³·K) at 30 °C; module
power P_m; module case-to-air resistance R(s) = R_1·s^(−n), with
n = 0.8 for turbulent forced convection over the module's riding heat
sink (n = 0.5 as the laminar bound); case limit T_max.

Heat upstream of the optics: none with port-side intake; with
port-side exhaust, the ASIC and board heat Q_a, the supply losses Q_p
and the fans' own heat P_f(s) (fans sit at the power end and push air
toward the ports in that orientation). The air the optics see is
T_in + (Q_a + Q_p + P_f(s)) / (ρc_p V̇(s)).

Case temperature of the hottest module:

- Intake: T_c(s) = T_in + P_m R_1 s^(−n).
- Exhaust: T_c(s) = T_in + (Q_a + Q_p)/(ρc_p V̇_max s)
  + P_fmax s² / (ρc_p V̇_max) + P_m R_1 s^(−n).

### Results to prove in the spec

1. **Intake has a closed form.** T_c is strictly decreasing in s, so
   the least speed meeting T_c ≤ T_max is
   s* = (P_m R_1 / (T_max − T_in))^(1/n), and the inlet ceiling is
   T_max − P_m R_1 (at s = 1).
2. **Exhaust is convex with an interior minimum.** The first and third
   terms decrease, the fan-heat term increases as s², and the sum is
   convex for s > 0. Its minimiser solves
   −(Q_a+Q_p)/(ρc_p V̇_max s²) + 2P_fmax s/(ρc_p V̇_max)
   − nP_mR_1 s^(−n−1) = 0. With the estimates below the minimiser is at
   s ≈ 1.88, outside the fans' range, so on (0, 1] T_c is decreasing
   and bisection finds the least feasible speed uniquely. The spec
   states the condition on the inputs for the minimiser to fall inside
   (0, 1] (derivative at s = 1 positive), because then running the
   fans faster makes the optics *hotter*, and the controller must cap
   speed instead of raising it.
3. **Feasible set.** For each orientation, the set of speeds that keep
   every module under T_max is an interval [s_lo, s_hi] ∩ (0, 1]; it
   is empty above the inlet ceiling. The fan controller picks s_lo.
4. **Energy.** Annual fan energy is Σ over inlet bins of
   P_fmax s_lo(T_in)³ × hours, with the bin data from DCI-079's climate
   bins once they exist, and a single 27 °C bin until then.

### Inputs (all estimates unless marked)

| Input | Value | Basis |
|---|---|---|
| Maximum power, F | 4,987 W | Dell quick reference guide (in the twin) |
| Maximum power, FL | 4,207 W | Dell (in the twin) |
| Modules | 64 | Dell (in the twin) |
| P_m, 1.6T module | 25 W | estimate; range 16 (linear-drive) to 30 W |
| P_fmax | 800 W | estimate, anchored on the 780 W F−FL gap |
| Supply losses Q_p | 5 % of 4,987 W = 249 W | estimate |
| ASIC and board Q_a | 4,987 − 780 − 1,600 − 249 = 2,358 W | by difference |
| V̇_max | 0.30 m³/s (about 635 CFM) | estimate for a 3U fan wall |
| R_1 | 1.0 K/W (case 60 °C at 35 °C inlet, full speed, intake) | estimate |
| T_max | 70 °C case | typical module datasheet; to confirm against the OSFP MSA and one 1.6T module's datasheet |

### Worked table (scratch script, n = 0.8)

| T_in | Intake s, fan W | Exhaust s, fan W | Exhaust preheat |
|---|---|---|---|
| 20 °C | 0.42, 59 | 0.61, 184 | 13.0 K |
| 25 °C | 0.48, 88 | 0.70, 274 | 11.7 K |
| 27 °C | 0.51, 105 | 0.74, 328 | 11.3 K |
| 30 °C | 0.56, 137 | 0.82, 437 | 10.6 K |
| 35 °C | 0.66, 227 | 0.99, 772 | 9.8 K |
| 40 °C | 0.80, 404 | infeasible | — |
| 45 °C | 1.00, 800 | infeasible | — |

With n = 0.5 the intake fans need less (31 W at 27 °C, 106 W at
35 °C) and exhaust stays close (231 and 758 W): the preheat, not the
convection law, decides the orientation result. Module power moves the
intake fan bill strongly: at 35 °C, 16 W modules need 42 W of fans,
20 W need 98 W, 30 W need 449 W.

### Data model

- `twinkit`-free module `DellPowerSwitchZ9964F/backend/app/thermal.py`:
  `ThermalInputs` (the table above, each with a `source` string),
  `case_temp(s, t_in, orientation, inputs)`, `fan_speed_for(t_in,
  orientation, inputs) -> float | None`, `inlet_ceiling(orientation,
  inputs)`, `annual_fan_kwh(bins, orientation, inputs)`.
- New response block `thermal` on `/api/fabric` (not in the trace
  states, so the trace digest is unchanged): the table rows, both
  ceilings and the fleet figure for the endpoint count in force
  (`switches × (exhaust − intake) × 8,760 h`).
- A `ThermalPanel` in the frontend: an inlet slider, the two
  orientations side by side with fan watts and hottest-module
  temperature, and the FL's fan bill drawn as zero beside them with its
  coolant-side cost left as an open question.

## Implementation steps

1. Write `DellPowerSwitchZ9964F/spec_thermal.md` with the model, the
   three results proved, and the input table with sources.
2. Read Dell's Z9964F installation guide or spec sheet for fan count,
   airflow and operating range; read the OSFP MSA's thermal section and
   one vendor's 1.6T DR8 datasheet for module power and case limit;
   replace estimates where a source exists.
3. Write `tools/z9964f_thermal_tables.py`, an independent
   re-computation (a fine grid search, not bisection) that reproduces
   every table cell to 1 W and 0.01 in s.
4. Write `thermal.py` with tests: the intake closed form against
   bisection; monotonicity on (0, 1] for the default inputs; the convex
   minimiser's location; empty feasible set above each ceiling; the
   735 to 800 W band for exhaust at 35 °C as a consistency check
   against Dell's gap, not as a calibration target.
5. Add the `thermal` block and `ThermalPanel`; keep the trace and every
   existing test unchanged.

## Acceptance criteria

- The spec's tables are reproduced by two independent scripts.
- `fan_speed_for` returns the least feasible speed, or None above the
  ceiling, for both orientations over 15 to 50 °C in 0.5 K steps.
- The panel shows, at 27 °C, a larger fan bill for port-side exhaust
  than for intake, and states the FL comparison as "fans only".
- Every input has a source string; estimated ones say so in the UI.

## Effort estimate

XL, deep reasoning (~400k to 700k tokens). The equations are short;
the work is the convexity and feasibility proofs, the second,
independent table script, finding real module and fan figures, and
writing the result so that a reader does not take the 780 W gap as
the everyday saving.

## Risks

- Every physical input except Dell's two power figures is an estimate.
  The orientation result is robust (it comes from the preheat term);
  the absolute fan watts are not. The panel must show the inputs.
- Real switches spread modules over two rows and route air unevenly;
  the hottest-module model takes one representative cage. A per-row
  refinement is a follow-up once a fan-and-cage layout is published.
- The FL's coolant side (pump share at the CDU, facility water
  temperature) is outside this item; it is named, not modelled.

## Status history

- 2026-12-09: Proposed (12:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing thermal.py, ThermalPanel, spec_thermal.md and tools/z9964f_thermal_tables.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
