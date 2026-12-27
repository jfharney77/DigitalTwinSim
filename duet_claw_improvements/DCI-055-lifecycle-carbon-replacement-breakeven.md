# DCI-055 Keep or replace: the carbon break-even for swapping a working laptop for a more efficient one, in PhysicsLifecycle

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

PhysicsLifecycle's circular half reports carbon per useful-year and lets
the reader see a sealed design turn mid-life events into whole new devices.
It never answers the question its readers actually face: "my laptop still
works; a new one uses less power; is replacing it better for the climate?"
This item adds that answer as a closed form plus a small horizon sweep,
both driven by the twin's own sliders. The break-even efficiency saving is
`s* = E / (u · L)`: the new device's embodied carbon over the use-phase
carbon it could save in its life. With the twin's constants (280 kgCO2e
embodied, 0.05/0.35/0.85 kgCO2e/kWh grids, 20 to 200 kWh a year), `s*` is
above 100 % for every setting except heavy use on the average or coal grid:
on the average grid at 60 kWh a year, even a laptop that drew nothing
would not repay its manufacture in four years. On a coal grid at
200 kWh a year, a new laptop must use at least 41 % less to break even over
four years.

## Motivation

- It turns the twin's central identity (total = embodied + use) into a
  decision, which is what a reader carries away.
- The answer flips with the twin's existing grid and kWh sliders, so it
  teaches that "replace for efficiency" is a grid-and-usage question, not a
  product question.
- It is new: no twin, `future_enhancements` spec or catalog item computes a
  replacement break-even or a refresh interval. `PhysicsFleet` has
  amortized ownership cost, not carbon; `DellCircularDesign` narrates
  repairability.

## Current state

All paths on `add-ai-factory-twins` (head `bf67a14`).

- `PhysicsLifecycle/backend/app/engine.py`: `embodied = embodied_kg ×
  (1 − recycled_chassis_saving if chassis_recycled)`; `use_cum +=
  annual_kwh / 365 × grid_kg_kwh` per day; `carbon_per_useful_year =
  (embodied_cum + use_cum) / useful_years`.
- `constants.py`: `embodied_kg` 280 (estimate, with Dell Latitude PCF
  context of 209 to 364 kgCO2e), `recycled_chassis_saving` 0.12, grid
  constants 0.05, 0.35, 0.85 kgCO2e/kWh (estimates).
- `models.py`: `LifecycleConfig.annual_kwh` 20 to 200, `first_owner_years`
  3 to 5, `grid` clean / average / coal.

## Proposed design

### The break-even

Replacing a working device now, with a new one of life `L` years that uses
a fraction `s` less energy, costs its embodied carbon `E` and saves
`s · u · L`, where `u = annual_kwh × grid` is the old device's yearly use
carbon. Break-even:

```
s* = E / (u · L)
```

`s* ≥ 1` means no replacement can pay back on carbon. With `E = 280`:

| Grid | kWh/yr | u (kg/yr) | s*, L = 4 | s*, L = 5 |
|---|---|---|---|---|
| clean | 60 | 3.0 | 23.3 | 18.7 |
| clean | 200 | 10.0 | 7.0 | 5.6 |
| average | 60 | 21.0 | 3.33 | 2.67 |
| average | 200 | 70.0 | 1.00 | 0.80 |
| coal | 60 | 51.0 | 1.37 | 1.10 |
| coal | 200 | 170.0 | 0.41 | 0.33 |

The recycled chassis lowers `E` by 12 % and every `s*` with it.

If the old device goes to a second life (the twin's refurbish path) and
displaces another new purchase, the replacement is credited that purchase's
`E`, and `s*` becomes `(E − E_displaced) / (u · L)`; the spec shows this as
a second line, with the displacement assumption stated, because it is the
largest judgement in the calculation.

### The refresh interval over the twin's horizon

For a fleet policy ("replace every `T` years") over the twin's horizon `H`
(8 years), with the use energy of devices on sale falling by a fraction `γ`
per year (an estimate, flagged), the carbon is

```
C(T) = Σ_{k=0}^{⌈H/T⌉−1} [ E + u0 · (1 − γ)^{kT} · min(T, H − kT) ]
```

`best_refresh(E, u0, γ, H)` enumerates `T = 1..H` whole years and returns
the minimiser and the full curve, which the UI draws. Because `E` recurs
with every purchase and the use term shrinks, `T* = H` (never refresh
inside the horizon) wherever `s*` above exceeds 1, and the curve shows how
flat or steep that choice is.

### Data model and UI

- Pure `breakeven.py`: `use_carbon_per_year(cfg)`, `breakeven_saving(E, u,
  L, displaced=0)`, `refresh_curve(E, u0, gamma, H)`.
- New constant `device_efficiency_gain_per_year` (estimate, with the
  source search noted in the spec's step 1) used only by the curve.
- `Summary.breakeven_saving` and `Summary.refresh_curve` (list of
  `{years, kg}`), additive.
- In the twin's `ComparePanel` (circular product only): one sentence with
  `s*` in words ("A new laptop would have to use 41 % less to repay its
  manufacture in 4 years") or the impossibility ("No replacement can repay
  its manufacture on this grid at this usage"), and the refresh curve as a
  small chart with the minimum marked.

## Implementation steps

1. Look for a sourced figure for year-on-year laptop energy improvement
   (Dell product carbon footprints for successive Latitude generations are
   the first place to check); if none is found, keep `γ` an estimate and
   say so in the UI.
2. Write `breakeven.py` and its tests: the table above to two decimals;
   `s*` scales as `1/u` and `1/L`; `refresh_curve` returns `T* = H` when
   `γ = 0`; the curve's sum identity (every year of the horizon is covered
   by exactly one device).
3. Add the summary fields; mirror them in `types.ts`.
4. Add the sentence and the chart to `ComparePanel`.
5. A lab question, if the lab format takes it: "Find a grid and usage where
   replacing for efficiency can pay back."

## Acceptance criteria

- The six table rows reproduce exactly from the twin's constants.
- With the default config the UI says replacement cannot repay its
  manufacture, and with coal at 200 kWh it gives a percentage.
- The refresh curve covers each year of the horizon exactly once in tests.
- Existing traces are unchanged; the new data is in the summary only.

## Effort estimate with reasoning

M (3 to 5 hours). Two closed forms and an enumeration over at most eight
values, tests pinned to a table already computed, and one UI sentence and
chart. The source search for `γ` is the only open-ended part and has a
fallback.

## Risks

- `E` and the grid figures are estimates in the twin already; the
  break-even inherits them. Across the 209 to 364 kgCO2e range the
  constant's own source cites, every row keeps its verdict except average
  grid at 200 kWh over 4 years, where `s*` runs from 0.75 to 1.30; that
  row's answer rests on the guess, and the UI must say so. Tests check
  both ends of the range.
- Readers may read it as advice against ever buying a new laptop. The UI
  sentence must be about carbon only and say that performance, security
  support and repair costs are separate reasons.

## Status history

- 2026-12-05: Proposed. Table computed from the twin's constants on
  `add-ai-factory-twins` (head `bf67a14`).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsLifecycle/backend/app/breakeven.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: The efficiency gain and one embodied-carbon figure are estimates. No lab.
