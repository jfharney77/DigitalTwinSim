# DCI-123 A slow leak found before it reaches the floor in PhysicsCDU: the expansion tank's pressure as a coolant inventory, corrected for warm coolant and a warm room, so a 0.2 mL/min weep is caught in about an hour instead of two days

- **Category:** Intelligence, **Deep reasoning**
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL (~400k to 700k tokens)
- **Added:** 2026-12-08

## Summary

Dell's headline claim for the Integrated Rack Controller is leak detection
and response (PhysicsCDU's own constants and anatomy quote it). Leak
sensors find liquid where it has already landed. A sealed loop also keeps
a running count of its own coolant: the gas cushion in its expansion tank.
Lose 100 mL of coolant and the tank's pressure falls by a measurable
amount. The catch is that warming the 200 L loop by 1 K moves the same
pressure by as much as losing about 100 mL, and the room warming the tank's
gas by 1 K moves it by as much as losing about 27 mL. A detector that
watches pressure alone must ignore swings of half a litre a day, and a
0.2 mL/min weep (about 0.3 L a day) takes it a median of 55 hours to
flag; one that corrects for coolant and gas temperature, with the loop's
supply and return split calibrated, flags the same weep in about 0.9 hours
at the same false-alarm rate.

This item adds a day-scale inventory model to PhysicsCDU (coolant density
from a published table, an isothermal gas cushion, an orifice leak) and a
leak detector that estimates lost volume from the tank's pressure, the
supply and return temperatures and the tank's own temperature. It reports
the residual, the alarm, the minimum detectable leak rate, and how long
the loop can run before the leak trips low pressure, which happens first
on a cold restart, not at full load.

This item and the repo's IR7000 "leak-response scenario"
(`TWIN_IMPROVEMENTS.md`, a sensor trips and a branch is isolated) are two
halves of one story: this one is the detection before any sensor is wet.

## Motivation

- PhysicsCDU says plainly that "pump heat, glycol ageing, filters, leaks
  and CFD are absent" (`MODEL.md` line 176). Leaks are the visceral
  objection to liquid cooling, and the twin can show the physics behind
  "we'd know" instead of asserting it.
- It is a real estimation problem with a clean lesson: the measured
  quantity (pressure) responds to three things at once (lost coolant,
  coolant temperature and gas temperature), and only one of them is the
  leak. The order in which the corrections pay off is the lesson.
- It brings in a temperature-dependent coolant density, which no twin has
  (DCI-125 puts that table in `twinkit`).

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsCDU/backend/app/constants.py`: `loop_volume_l` 200 L (estimate),
  `rho_pg25` 1.04 kg/L and `cp_pg25` 3.8 kJ/(kg·K) (both constant,
  estimates), `flow_nominal_lpm` 340, `pump_single_flow_lpm` 210. There is
  no expansion tank, no loop pressure and no tank or room temperature.
- `PhysicsCDU/backend/app/engine.py`: fixed `DT = 1.0` s, scenario
  `duration_s` capped at 7,200 s (`models.py`). The engine integrates the
  loop's stored heat, so it has a lumped mean coolant temperature. Supply
  is held at `min_supply_c` (default 32 °C) by the mixing valve while the
  exchanger can.
- `PhysicsCDU/MODEL.md` documents the exchanger model (DCI-018) and lists
  leaks as absent. `README.md` line 182 and `anatomy.py` lines 180 and
  235 quote Dell's leak-detection claim.
- Two hours is too short for slow leaks; this item runs at one-minute
  resolution over days, outside the 1 s per-tick engine, like DCI-079's
  weather-bin year.

## The physics

### Coolant volume from a density table

The loop holds a fixed mass `m` of coolant filled at `T_fill`. Its volume
at mean temperature `T_m` is `V_L(T_m) = m / ρ(T_m)`. Dow's DOWFROST data
sheet (form 180-01587 0413, 30 % propylene glycol by volume, "typical
properties") gives ρ = 1033.71 kg/m³ at 10 °C, 1019.56 at 40 °C and
1004.26 at 65 °C. A quadratic through the three rows,

```
ρ(T) = 1037.406 − 0.344091·T − 0.00255152·T²   (kg/m³, T in °C)
β(T) = −(1/ρ)·dρ/dT
```

gives β = 4.33 × 10⁻⁴ /K at 20 °C, 4.96 × 10⁻⁴ at 32 °C and
5.38 × 10⁻⁴ at 40 °C. Near the twin's operating point (33.5 to 34.5 °C)
200 L of coolant grows by **0.102 L per K**. (PG25 by mass from a secondary
table, Engineering ToolBox, interpolates to similar slopes; DCI-125 makes
the table shared and cited.)

### The gas cushion

A diaphragm expansion tank of volume `V_t` holds the liquid the loop
pushes out and a gas charge on the other side. With `n·R` fixed at fill
and the gas at the tank's temperature `T_g` (it sits in the room, not in
the coolant stream):

```
V_tank,liquid = V_L(T_m) − V_leaked − V_rigid
V_gas        = V_t − V_tank,liquid
P            = n·R·(T_g + 273.15) / V_gas            (absolute)
```

`V_rigid` (pipes, manifolds, cold plates) is constant here; hose
compliance is a refinement in the risks. Estimated tank (Dell publishes no
C7000 or IRC tank data): `V_t` = 12 L, precharge 1.0 bar(g), filled at
20 °C coolant and 24 °C room to 1.5 bar(g). Then

| State | Mean coolant | Pressure | Liquid in tank | dV/dP |
|---|---|---|---|---|
| Cold, 24 °C | 24.00 °C | 1.60 bar(g) | 2.74 L | 3.55 L/bar |
| Idle (8 %) | 32.43 °C | 1.85 bar(g) | 3.55 L | 2.96 L/bar |
| Full (220 kW) | 37.35 °C | 2.03 bar(g) | 4.05 L | 2.61 L/bar |

(mean coolant = 32 °C supply + 0.55 × the loop rise; the rise is
220 kW / 22.64 kW/K = 9.72 K at full load and 0.78 K at idle.)

A 1 K change in the tank's gas temperature moves the full-load pressure by
0.0102 bar, the same as losing **27 mL**.

### The leak

A pinhole of diameter `d` with discharge coefficient 0.6 at gauge
pressure `p`: `q = C_d·A·√(2p/ρ)`. At 2.0 bar(g): 0.02 mm gives 0.225
mL/min (0.32 L/day), 0.05 mm 1.41 mL/min, 0.1 mm 5.62 mL/min (8.1 L/day),
0.2 mm 22.5 mL/min. The rate falls as √p as the tank empties; the tables
below use the starting rate, so their times are slightly short.

### When the leak becomes a fault

Low-pressure alarm at an estimated 1.2 bar(g), which leaves 1.084 L of
liquid in the tank. The margin to the alarm is 2.97 L at full load but
only **1.66 L when the rack is cold**: shutting down contracts the coolant
by 1.31 L. A leak therefore trips first on the next cold restart.

| Leak (start) | Hours to cold-restart trip | Hours to full-load trip |
|---|---|---|
| 0.2 mL/min | 138 | 248 |
| 1.4 mL/min | 19.8 | 35.4 |
| 5.6 mL/min | 4.9 | 8.8 |
| 22.5 mL/min | 1.2 | 2.2 |

## Data model

```python
class InventoryConstants:     # every field sourced or marked estimate
    tank_volume_l: float = 12.0          # estimate
    precharge_barg: float = 1.0          # estimate
    fill_barg: float = 1.5               # estimate
    fill_temp_c: float = 20.0            # estimate
    low_pressure_alarm_barg: float = 1.2 # estimate
    return_volume_fraction: float = 0.55 # estimate; the detector must learn it
    sensor_sigma_bar: float = 0.003      # estimate, 1-min average
    sensor_sigma_k: float = 0.05         # estimate, coolant RTDs
    tank_sigma_k: float = 0.1            # estimate

class InventorySample:        # one minute
    t_min: int
    pressure_barg: float
    supply_c: float
    return_c: float
    tank_c: float
    leaked_l: float            # truth, hidden from the detector
    leaked_est_l: float        # the detector's residual
    stat_l: float              # windowed statistic D
    alarm: bool
    margin_to_alarm_l: float   # truth, at the current temperature
    margin_cold_l: float       # truth, if the rack cooled to ambient now
```

## The algorithm

Residual, every minute, from measurements only:

```
T̂_m       = T_s + f̂·(T_r − T_s)
V̂_gas     = n·R·(T̂_g + 273.15) / P
leaked_est = V_L(T̂_m) − V_rigid − (V_t − V̂_gas)
```

Statistic: the mean of the last 60 minutes minus the mean of a 24-hour
baseline ending one hour earlier,

```
D(t) = mean(leaked_est[t−60, t)) − mean(leaked_est[t−60−60−1440, t−120))
alarm when D(t) > h
```

A constant leak of rate q raises D by q × (the lag between the windows'
centres, t − 30 and t − 840 minutes), about q × 13.5 h once the leak is
older than the baseline, so the minimum leak this detector can see is
about h / 810 min. Slower weeps
need the inventory against its commissioning value, which brings sensor
drift and degassing into the residual (see risks).

`f̂`, the supply and return split of the loop's volume, is calibrated by
regressing `leaked_est` on the loop rise over load steps during a
leak-free week, since a wrong `f̂` turns every load change into an
apparent leak of β·V·(f − f̂)·Δrise.

## Results (seeded script, one-minute steps)

Method: a year of jobs drawn at 8, 60, 90 and 100 % utilisation
(probabilities 0.15, 0.2, 0.3, 0.35, exponential durations, mean 3 h), a
room swinging ±1 K a day, and the sensor noise above. h is set to the
median of eight seeded yearly maxima of D on leak-free years (about one
false alarm in 1.4 years). Detection delays are over 20 seeded leaks
started at a random time on day 4.

| Detector | Residual σ | h | Min. rate h/810 | 0.2 mL/min | 1.4 | 5.6 | 22.5 |
|---|---|---|---|---|---|---|---|
| A: pressure only | 174 mL | 530 mL | 0.65 mL/min | 55 h median, 134 h worst | 7.0 h | 2.0 h | 0.90 h |
| B: coolant mid-point, no gas temperature | 26.5 mL | 75 mL | 0.093 | 6.4 h | 1.3 h | 0.68 h | 0.34 h |
| C: mid-point and gas temperature | 18.7 mL | 50 mL | 0.061 | 4.5 h | 1.1 h | 0.57 h | 0.30 h |
| D: calibrated split and gas temperature | 9.3 mL | 5.4 mL | 0.007 | 0.91 h | 0.35 h | 0.20 h | 0.10 h |

Reading the table:

- **A** sees load. Its residual swings by the coolant expansion between
  idle and full load, 0.102 L/K × 4.9 K = 0.50 L, which is its threshold.
  Its 0.2 mL/min "detections" are below its own minimum rate: they happen
  when a load swing lines up with the leak, which is luck, not detection.
- **B** removes most of that; what is left is the room (±27 mL per K of
  gas) and the 5 % error in the assumed split.
- **C** removes the room; D removes the split error and is left with the
  pressure sensor's own noise (0.003 bar × 2.6 to 3.0 L/bar = 8 to 9 mL).
- Every detector catches a 22.5 mL/min leak before it trips on a cold
  restart (1.2 h), but only C and D do it with an hour to spare; only D
  catches a 0.2 mL/min weep within the hour.

D is a lower bound: the simulated truth uses exactly the detector's model,
with instantaneous load steps and no compliance, degassing or drift. The
spec must re-run the table with those terms in.

## Proposed design

1. **`PhysicsCDU/backend/app/inventory.py`** (pure): `rho(t)`, `volume(t)`,
   `tank_state(t_m, t_g, leaked)`, `orifice_ml_min(d_mm, p_barg)`,
   `residual(sample, f_hat)`, `window_stat(series)`, `margins(...)`, all
   with units checked by `twinkit/units.py`.
2. **`tools/cdu_leak_tables.py`**: the seeded year and detection-delay
   simulation above, writing `PhysicsCDU/backend/tests/leak_tables.json`
   that tests pin to tolerance.
3. **A `leak` lab** in `labs.py` with its own day-scale run: choose a leak
   size, a detector (A to D) and a load pattern, and watch the residual,
   the threshold, the alarm and the two margins. Today's 1 s trace and
   every existing digest stay unchanged.
4. **Instruments**: a "coolant inventory" gauge (litres in the tank against
   the cold and full-load alarm lines) on the lab page.

## Implementation steps

1. Write `PhysicsCDU/spec_leak.md`: the derivation above, the closed forms
   (dV/dP = nRT/P²; residual gain of a split error β·V·Δf·Δrise; D's
   saturation at q × the 810-minute window lag) and both tables re-computed
   independently.
2. Land DCI-125's fluid table first, or vendor the Dow rows locally with
   their source.
3. Write `inventory.py` with tests: volume grows with temperature; P is
   monotone in leaked volume; `tank_state` at fill returns the fill
   pressure; the margin table reproduces to 0.01 L; the orifice formula
   at 0.1 mm and 2.0 bar(g) gives 5.62 mL/min.
4. Write the tables script and pin its outputs; add compliance (an
   estimated 0.05 L/bar), a 35 s transit lag in the mean temperature, a
   ±0.1 %/year pressure-sensor drift and a post-fill degassing term, and
   re-run.
5. Add the lab and the gauge; add a tour beat ("the tank is a ledger").

## Acceptance criteria

- `inventory.py` reproduces the three-row state table and the four-row
  margin table to 0.01 L and 0.01 bar.
- The seeded tables reproduce to ±10 % (delays) and ±5 % (thresholds),
  and the ordering A > B > C > D in thresholds and delays holds on every
  seed.
- The lab shows a 0.2 mL/min leak flagged by D and not by A within six
  hours on the default seed, and shows the cold-restart margin reaching
  zero before the full-load margin.
- No existing PhysicsCDU trace or digest changes.

## Effort estimate

XL, deep reasoning (~400k to 700k tokens): a new physical sub-model, a
statistical detector with seeded Monte Carlo tables, four unmodelled terms
to add and re-check, and a careful write-up. The code is moderate; the
verification and the honest bounds on what the detector can claim are the
work.

## Risks

- **No Dell data for the tank.** Every tank and alarm figure is an
  estimate. The lesson (ordering of corrections, cold restart first)
  survives a wide range; the minutes do not. Sweep `V_t` 6 to 25 L in the
  sensitivity tool (DCI-050).
- **Degassing looks like a leak.** Free air trapped at fill and vented over
  the first days removes "liquid" from the inventory. The detector needs a
  commissioning hold and should report it, not hide it.
- **The density source is 30 % by volume and "typical".** PG25 differs
  slightly; β to two figures is what the lesson needs.
- **Pump head.** The leak's local pressure includes pump head where it
  sits; using tank pressure understates the rate on the pump's discharge
  side.

## Status history

- 2026-12-08: Proposed (catalog update 2026-12-08 08:00 ET).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing inventory.py, LeakBench.tsx, spec_leak.md and leak_tables.json. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
