# DCI-125 One coolant property table in twinkit: the six liquid-cooled twins carry four different PG25 figures, none from a cited table, and Dow's own rows say their heat capacity per litre is right while their density and specific heat are each off

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

Six twins move heat into a propylene-glycol coolant and each writes its
own constants: PhysicsCDU uses 1.04 kg/L and 3.8 kJ/(kg·K), PowerEdge
M9825 and XE8812 use 1.02 and 3,800 J/(kg·K), PowerEdge XE9685L and
PowerSwitch SN6600 use 1.02 and 3,900, and DellIR7000's page copy says
"about 66 W per L/min for each kelvin". Every one is labelled an estimate
or "illustrative", and none cites a table.

Dow's DOWFROST technical data sheet (form 180-01587 0413, 30 % propylene
glycol by volume, typical properties) gives density 1033.71, 1019.56 and
1004.26 kg/m³ and specific heat 3.821, 3.903 and 3.972 kJ/(kg·K) at 10,
40 and 65 °C. Two things follow. The volumetric heat capacity ρ·c_p, which
sets every loop rise, barely moves with temperature (3.950, 3.979 and
3.989 kJ/(L·K)), and four of the six twins are within 0.7 % of it at
40 °C; M9825 and XE8812 are 2.6 % low. But the separate figures are not
right: PhysicsCDU's 1.04 kg/L is above every Dow row, and the 3.8 used by
three twins is below every one. Anything that needs density alone, like
DCI-123's leak detector, which needs how density changes with
temperature, has nothing to read.

This item adds `twinkit/fluids.py`: a cited, temperature-dependent
property table for water and propylene-glycol mixtures, and moves the six
twins onto it behind a test that their traces stay within tolerance.

## Motivation

- Same physics, same number (DCI-015's principle) for material properties,
  not just product figures. Today a reader comparing PhysicsCDU with the
  M9825 sees two different coolants called the same name.
- DCI-123 needs ρ(T) and β(T); DCI-068 (manifold flow) and DCI-108
  (ride-through) would use viscosity and ρ·c_p. One table serves them all.
- The finding is a good lesson in its own right: errors that cancel in a
  product (high density times low specific heat) are invisible until a
  model uses one factor alone.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

| Twin | Where | Density | Specific heat | ρ·c_p kJ/(L·K) | vs Dow 30 % at 40 °C |
|---|---|---|---|---|---|
| PhysicsCDU | `backend/app/constants.py` `rho_pg25`, `cp_pg25` | 1.04 kg/L | 3.8 kJ/(kg·K) | 3.952 | −0.7 % |
| DellPowerEdgeM9825 | `engine.py` lines 51 to 52 | 1.02 | 3,800 J/(kg·K) | 3.876 | −2.6 % |
| DellPowerEdgeXE8812 | `engine.py` lines 28 to 29 | 1.02 | 3,800 | 3.876 | −2.6 % |
| DellPowerEdgeXE9685L | `engine.py` lines 55 to 56 | 1.02 | 3,900 | 3.978 | 0.0 % |
| DellPowerSwitchSN6600 | `engine.py` lines 63 to 64 | 1.02 | 3,900 | 3.978 | 0.0 % |
| DellIR7000 | `pagecopy.py` lines 95 and 102 (text) | — | — | 3.96 (66 W per L/min·K) | −0.5 % |

Dow reference at 40 °C: 1.01956 kg/L × 3.903 = 3.979 kJ/(L·K).

- PhysicsCDU reads both constants in `loop_heat_capacity()` (line 92) and
  in the per-tick mass flow (lines 130 to 131). Its exchanger
  calibration `hx_ua0_kw_per_k` = 47.3 kW/K was found by bisection at the
  current ρ·c_p, so any change re-runs that calibration.
- `twinkit` has `units.py`, `unit_vocab.py`, `flow.py` and others, but no
  material property module.
- A secondary table (Engineering ToolBox, "Propylene Glycol based
  Heat-Transfer Fluids", by mass fraction) gives density 1014, 1004, 992
  kg/m³ at 20, 40, 60 °C for 20 % and 1022, 1010, 997 for 30 %, and
  specific heat 0.960 and 0.935 Btu/(lb·°F) (4.019 and 3.915 kJ/(kg·K))
  with no temperature dependence. It is a cross-check, not the source.

## Proposed design

1. **`twinkit/fluids.py`**:
   - `Fluid` records with `name`, `basis` ("30 % PG by volume"), `source`
     (form number and page), and rows `(t_c, rho_kg_m3, cp_kj_kg_k,
     mu_mpa_s | None)`;
   - `DOWFROST_30V` from the three Dow rows, `WATER` from a cited
     steam-table source (IAPWS-95 values at 10, 40, 65 °C), and room for
     more rows when a wider table is read;
   - `rho(fluid, t)`, `cp(fluid, t)`, `rho_cp(fluid, t)`, `beta(fluid, t)`
     with quadratic interpolation through the rows and a `ValueError`
     outside the table's range (10 to 65 °C), so no twin silently
     extrapolates;
   - every function unit-checked with `twinkit/units.py`.
2. **One named coolant per twin**: each of the five engines replaces its
   two literals with `fluids.DOWFROST_30V` read at the twin's own design
   temperature (a named constant, sourced), and says in its README that
   the coolant is "PG30 (Dow typical properties), the PG25 class's
   nearest published table".
3. **PhysicsCDU** reads ρ and c_p at the lumped mean coolant temperature
   each tick (they vary by under 1 % over its range), re-runs the UA₀
   bisection, and records the new value and the unchanged 3.0 K approach
   in `MODEL.md`.
4. **DellIR7000's** text figure is generated from `rho_cp` at its stated
   temperature rather than typed.

## Implementation steps

1. Read Dow's full engineering guide (not just the three-row data sheet)
   for a 25 or 30 % volume table with more temperatures and viscosity;
   record which rows came from where.
2. Write `twinkit/fluids.py` and its tests: interpolation passes through
   every row exactly; ρ falls and c_p rises with temperature; ρ·c_p
   varies by under 1.1 % from 10 to 65 °C; out-of-range raises; β at
   40 °C is 5.4 × 10⁻⁴ /K to two figures.
3. Add `tools/fluid_audit.py`: grep every engine for coolant density and
   specific heat literals and fail CI on a new one outside `twinkit`
   (the same pattern as DCI-030's units check).
4. Move the five engines one at a time, each with its golden digest
   updated and a note of the largest trace change (M9825 and XE8812 loop
   rises fall by about 2.5 %; the others move under 1 %).
5. Re-run the estimate-sensitivity sweep (DCI-050) so ρ and c_p drop off
   its list of guessed constants.

## Acceptance criteria

- No engine in the repo holds a coolant density or specific-heat literal;
  `tools/fluid_audit.py` enforces it.
- Every twin's loop rise at its design point is within 3 % of today's,
  and each digest change is noted with its cause.
- PhysicsCDU's design approach stays 3.0 K after recalibration, and its
  `MODEL.md` hand check is redone with the new figures.
- The table's source, basis and range appear in each twin's sources list.

## Effort estimate

M (4 to 6 hours): a small module with tests, a lint tool, and five
mechanical engine changes with digest notes, plus one recalibration.

## Risks

- The Dow sheet is for 30 % by volume and is "typical", not a
  specification; PG25 differs slightly. Saying "PG30 table, nearest
  published" is more honest than calling it PG25.
- Golden digests in five twins change at once; do them one twin per
  commit so each change is reviewable.
- PhysicsCDU's tests pin figures derived from the old ρ·c_p (the 47 s
  time constant, the 810 kJ/K heat capacity); each needs its expected
  value recomputed, not loosened.

## Status history

- 2026-12-08: Proposed (catalog update 2026-12-08 08:00 ET).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/fluids.py, which five other twins also import. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
