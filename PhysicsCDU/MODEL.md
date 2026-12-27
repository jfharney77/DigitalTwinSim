# PhysicsCDU: the heat-exchanger model (DCI-018, December 2026)

Until December 2026 the plate heat exchanger was a lump,
`approach = Q / (UA · (flow/nominal)^0.6)` with UA = 7 kW/K: a 31 K
approach at the rated 220 kW, where real CDU plate exchangers are rated at
2 to 5 K. Most of what the twin taught rested on that defect. This file is
the derivation of the replacement, the checks it passes, the lessons it
moved, and what it still leaves out. Code: `backend/app/hx.py` (pure
functions), `backend/app/engine.py` (the per-tick loop). Tests:
`backend/tests/test_hx.py`, `backend/tests/test_engine.py`.

## 1. Counterflow effectiveness-NTU

Capacity rates in kW/K: rack coolant `C_s = ṁ_s · cp_PG25` with
`ṁ_s = flow/60 · ρ_PG25`; facility water `C_p = ṁ_p · cp_water`.
With `C_min`, `C_max` the smaller and larger, `C_r = C_min/C_max` and
`NTU = UA / C_min`:

```
ε = (1 − e^(−NTU(1−C_r))) / (1 − C_r·e^(−NTU(1−C_r)))     C_r < 1
ε = NTU / (1 + NTU)                                      |1 − C_r| < 1e-6
```

Heat across the plates is `Q_hx = ε·C_min·(T_s,ret − T_p,sup)`. In steady
state `Q_hx = Q_IT` and `T_s,ret = T_s,sup + Q/C_s`, so the cold-end gap
(the approach) is, in closed form,

```
a = T_s,out − T_p,sup = Q · (1/(ε·C_min) − 1/C_s)
```

which is `ΔT_s·(1/ε − 1)` when the coolant is the smaller stream. It is
never negative, because `ε·C_min ≤ C_s`.

Limiting cases, all tested in `test_hx.py`: `C_r → 0` gives
`1 − e^(−NTU)`; `C_r = 1` gives `NTU/(1+NTU)` and the formula approaches
it continuously; ε rises monotonically with NTU and falls as `C_r` rises;
and for five operating points (design, one pump, starved branch, balanced,
a weak exchanger) `UA × LMTD` of the four resulting temperatures equals
the heat to 0.1%.

## 2. UA depends on both flows, and on fouling

Three resistances in series. Each film coefficient follows a plate
correlation `Nu ∝ Re^n·Pr^(1/3)`, so at fixed fluid properties the film
resistance goes like `flow^−n`:

```
1/UA = (1/UA₀)·[ s·(ṁ_s0/ṁ_s)^n + p·(ṁ_p0/ṁ_p)^n + w ] + R_f
```

`s, p, w = 0.55, 0.40, 0.05` (estimates: PG25 is more viscous and less
conductive than water, so its film is the larger share; thin stainless
plates are a small one), `n = 0.65` (estimate inside the 0.6 to 0.75 of
chevron-plate correlations), and `R_f` is fouling, entered as a percentage
of the clean resistance `1/UA₀` (0 by default; the `set-fouling` event and
the `hxFoulingPct` dial raise it). The design facility flow is the rated
heat at the design rise, `220 kW / 6 K = 36.7 kW/K` (526.6 L/min of water).

## 3. Calibration

`UA₀` is chosen so the design point (220 kW, 340 L/min of coolant, the
facility branch wide open at 36.7 kW/K, so a 20 °C supply on 17 °C water)
gives a 3.0 K approach, the middle of the 2 to 5 K range. Bisection gives
`UA₀ = 47.4 kW/K` (47.38; 2 K would need 61.6, 5 K 32.7). It was 47.3
(47.28) on the old coolant figures; section 10.

Hand check, worked in `test_one_operating_point_by_hand`, with the coolant
read from Dow's table at the 20 °C supply (1.02950 kg/L × 3.8482 kJ/(kg·K)
= 3.9617 kJ/(L·K)): `C_s = 340/60 × 3.9617 = 22.45`, `C_p = 36.67`,
`C_r = 0.612`, `NTU = 2.111`, `ε = 0.766`; `T_s,ret − T_p,sup =
220/(0.766 × 22.45) = 12.81 K`; rack-loop rise 9.81 K; approach 3.0 K.
LMTD cross-check: end gaps 3.0 and 6.8 K, `Q/LMTD = 47.4 kW/K`, within 1%
of UA₀.

**Source.** Dell publishes no approach for the C7000. Delta's SuperCDU-1200
specification page (cited in `constants.py` and `sources.json`, page opened
2026-12-05) rates a liquid-to-liquid CDU at 1200 kW with a 5 °C approach
(1200 L/min of 25% PG and 1200 L/min of 17 °C water), 1050 kW at 4.5 °C
(1260 L/min coolant) and 900 kW at 4 °C (1350 L/min). Calibrating this
model on Delta's first row and predicting the other two with the split and
exponent above gives 4.60 and 4.22 K against 4.5 and 4.0
(`test_the_flow_law_reproduces_a_published_cdu_rating_table`, tolerance
0.25 K). That is an independent check of the flow law, not of UA₀: the
C7000's 3 K design approach stays `estimated=True`.

## 4. The facility valve: supply-temperature control

The spec offered two valve rules. A fixed facility-ΔT rule makes the
approach rise at part load (the valve throttles until the water is the
small stream), which no real CDU does. The twin uses the other one, which
is how CDUs are controlled: the valve throttles facility water to hold the
coolant supply at `max(setpoint, dew point + 2 K)`. Each tick it finds the
facility capacity rate whose transfer rate moves the IT heat plus whatever
puts the inventory on target by the next tick (bisection on `C_p`;
`rate_at(C_p)` is monotone, including the flow's effect on UA). If even the
branch's full flow cannot, the valve is **saturated** and the supply floats
at `T_p,sup + a_open`. The branch's full flow is `facilityFlowPct` of design
(100 by default; the `set-facility-flow-cap` event models a starved shared
header or a stuck valve).

Consequences: on 17 °C water the approach you read is a choice (15 K, to
hold 32 °C), and the valve's position is the spare capacity. The facility
rise is not fixed: throttled, a trickle of water leaves 20 K or more warmer.

## 5. Cold plate and dynamics

Cold-plate resistance follows flow through its convective share:
`r(flow) = r₀·[f + (1 − f)·(340/flow)^0.8]`, `r₀ = 0.5 K/kW`, `f = 0.6`
(estimate; die, interface and plate base do not care about flow). One pump
at 210 L/min gives 0.594 K/kW.

The free `tau_loop_s` is gone. The engine integrates the stored heat:
`M·dT_s/dt = Q_IT − Q_hx`, with `M(T) = 200 L × ρc_p(T) + 40 kg × 0.5`
(coolant inventory plus plate pack): 812 kJ/K at a 20 °C supply, 815 kJ/K
at 32 °C, read each tick from the coolant table (section 10). With the
valve wide open at the design point the effective time constant is
`M/(ε·C_min) ≈ 47 s`; on a branch starved to 17% it is about two minutes. `tau_loop_s` survives in the
constants table as that derived figure, checked against the trace.

The ledger asserted every tick: `Q_IT = ṁ_s·cp·ΔT_s`,
`ṁ_p·cp·ΔT_p = Q_hx`, `Q_IT = Q_hx + storage`, and `Q_hx` equals the ε-NTU
relation evaluated on the trace's reported flows and inlet temperatures.

## 6. What the numbers became

(Figures as DCI-018 left them. DCI-125's move to the coolant table changed
each by under 0.1 K; section 10.)

Chip rise above facility water at 220 kW with the valve wide open
(`a + ΔT_s/2 + 40 kW × r(flow)`); "trip at" is the facility temperature
that puts silicon at 87 °C.

| Case | Old approach | Old rise | Old trip at | New approach | New rise | New trip at |
|---|---|---|---|---|---|---|
| Rated, two pumps | 31.4 K | 56.3 K | 30.7 °C | 3.0 K | 27.9 K | 59.1 °C |
| One pump left (210 L/min) | 42.0 K | 69.9 K | 17.1 °C | 2.0 K | 33.7 K | 53.3 °C |
| Facility flow capped at 40% | 31.4 K | 56.3 K | 30.7 °C | 9.1 K | 34.0 K | 53.0 °C |
| Facility flow capped at 30% | 31.4 K | 56.3 K | 30.7 °C | 13.2 K | 38.1 K | 48.9 °C |
| Facility flow capped at 18% | 31.4 K | 56.3 K | 30.7 °C | 25.1 K | 50.0 K | 37.0 °C |
| Fouled +340% | n/a | n/a | n/a | 18.6 K | 43.5 K | 43.5 °C |

Two reversals the copy now states rather than hides:

- **Losing a pump lowers the approach.** With less coolant crossing, ε
  rises (the coolant becomes the much smaller stream). The harm moves to the
  loop rise and the cold plate. The "No spare pump" scenario says so.
- **Nothing trips on warm water alone.** Within the model's 8 to 45 °C range
  a healthy branch carries a full rack (73.6 °C silicon on 45 °C water).

## 7. Where the lessons moved

| Lesson | Was | Is |
|---|---|---|
| Coordinated vs cascade (`warm-water-day`, `warm-water-panic`) | 17 → 23 → 30 °C water | 17 → 40 °C water (absorbed, 68.6 °C), then the facility branch starved to 17% at t=780: coordinated caps to about 83% (about 198 kW, zero trips); panic trips three banks at t=970/975/980 (120 kW shed against about 42 kW required); 127 against 103 kWh. (18%, 86%, 206 kW, 34 kW and t=989/994/999 until DCI-125; section 10 says why the starvation moved) |
| Size the CDU | six banks at 76.6 °C, 8.4 K margin | supply held at 32 °C; capacity shows as valve travel 17 → 21 → 25 → 29%; silicon 57.3 °C |
| No spare pump | 12 K of margin, caps from about 20 °C | 6.2 K of margin (56.8 → 63.0 °C); loop rise and cold plate take it, the exchanger gets better |
| A fouling exchanger (new) | none | valve 29 → 40 → 71% with supply pinned; at +300% it saturates and the supply drifts to 35.3 °C |
| Lab 2 | `ride-the-chiller-trip` (32 °C water) | `ride-the-flow-loss` (branch to 10% for 400 s): pre-cooling the loop's 815 kJ/K is the trick |
| Labs 1 and 3 | 27 °C / 30 °C water | 40 °C water through an exchanger fouled +340% |

The spec's other options were not taken: widening the facility range to
50 °C (W+) and a cold plate at the top of its published range. Either is a
one-line change for a future scenario. 40 °C is kept as the warm-water
ceiling because it is the figure Dell states for the C7000.

## 8. What the model does not capture

- The exchanger is one counterflow pass with constant fluid properties.
  PG25 viscosity falls steeply with temperature, so its film resistance at
  60 °C is smaller than at 30 °C; that is not modelled.
- The resistance split, film exponent, design approach, loop volume and
  plate mass are estimates. `test_the_cascade_ordering_survives_the_estimates`
  sweeps the design approach 2 to 5 K, the exponent 0.5 to 0.8 and the
  conduction share 0.3 to 0.8 and asserts only the lessons' ordering.
- The valve controller is ideal: it takes whatever position puts the supply
  on target at the next tick. Real valves have travel time and a PID loop.
- One well-mixed inventory at the supply temperature; transport around the
  loop is instant. The coolant leaving the plates (`hx_out_c`) and the
  supply differ only while the inventory is catching up.
- Fouling is a percentage of clean resistance, stepped by events; there is
  no fouling-rate model.
- Pump heat, glycol ageing, filters and CFD are absent, as before. Leaks
  have their own day-scale bench (DCI-123, `spec_leak.md`), outside this
  1 s engine.
- The rack's coolant is one stream unless the scenario carries a manifold
  (DCI-068, `spec_manifold.md`).

## 9. Ride-through (DCI-108)

With the chillers stopped the facility supply is no longer an input: the
water still circulating is a second heat capacity joined to the coolant by
this same exchanger and valve. The two-node equations, their exact
solution, the stratified tank and the flat-cap policy are derived in
[`spec_ride_through.md`](spec_ride_through.md). Nothing in sections 1 to 8
changes, and no trace changes without a `chiller-trip` or `utility-loss`
event.

## 10. The coolant's properties (DCI-125)

**The rack coolant reads a table, every tick.** Until December 2026 the twin
typed 1.04 kg/L and 3.8 kJ/(kg·K), from no table. It now reads Dow's typical
properties for DOWFROST at 30 % propylene glycol by volume (Technical Data
Sheet, Form No. 180-01314-1019, page 3, rows at 10, 40, 65, 90 and 120 °C;
[a distributor's copy](https://cdn.shopify.com/s/files/1/0299/3356/8138/files/DOWFROST_Inhibited_Food_Grade_Propylene_Glycol_Heat_Transfer_Fluid_Technical_Data_Sheet.pdf),
opened 2026-12-10) through `twinkit/fluids.py`. It is a 30 % table and the
coolant here is called PG25: no 25 % table could be read (a second search
on 2026-12-10 found Dow's sheets tabulating 30, 40 and 50 % only, Dow's
DOWFROST LC 25 page giving no density or specific heat, and distributor
figures for LC 25 that disagree with each other; `twinkit/fluids.py` lists
what was opened).

`engine.coolant_properties(T)` gives ρ and c_p at the inventory's lumped
temperature each tick. The model holds the inventory as one well-mixed
volume at the supply temperature (section 5), so the table is read at the
supply the tick reports, after the condensation guard. Reading it at the
loop's mean temperature (supply plus half the rise) instead would change
ρ·c_p by under 0.1 % at the default point. `rho_pg25` and `cp_pg25` in
`constants.py` are the same table at `coolant_design_c` = 32 °C (the
default setpoint), for the hand checks, `tau_loop_s` and the ride-through
closed forms, which hold the properties at their outage-moment value.

| | Old figures | Dow 30 % at 15 °C | at 20 °C | at 32 °C | at 60 °C |
|---|---|---|---|---|---|
| Density, kg/L | 1.04 | 1.0317 | 1.0295 | 1.0238 | 1.0076 |
| Specific heat, kJ/(kg·K) | 3.8 | 3.835 | 3.848 | 3.881 | 3.958 |
| Per litre, kJ/(L·K) | 3.952 | 3.956 | 3.962 | 3.973 | 3.988 |

The old density was above every Dow row and the specific heat below every
one; their product, which every loop rise depends on, was 0.1 % low at
15 °C and 0.9 % low at 60 °C. So the move shifts every rise by under 1 %.
What it changed:

| | Old | Now |
|---|---|---|
| `UA₀` for a 3.0 K approach at the rated point | 47.3 (47.28) | 47.4 (47.38) |
| `C_s` at 340 L/min, kW/K | 22.39 | 22.45 at 20 °C, 22.52 at 32 °C |
| Loop heat capacity `M`, kJ/K | 810.4 | 812.3 at 20 °C, 814.7 at 32 °C |
| `M/(ε·C_min)` at the rated point, s | 47.2 | 47.3 |
| Default run: return, silicon, °C | 40.93, 56.47 | 40.88, 56.44 |
| Six banks on 17 °C water, silicon, °C | 57.36 | 57.33 |
| Coolant alone to the 85 °C target after a chiller trip, s | 116 | 117 (closed form 116.3) |
| 1 m³ mixed: rated inlet, silicon target, min | 8.60, 16.79 | 8.61, 16.81 |
| Flat cap over 600 s, kW and full-load s | 61.4, 376 | 61.7, 377 |

The ride-through closed forms (section 9, `ridethrough.py`) hold the
coolant's heat capacity at its value when the chillers stop, and the engine
reads it every tick, so the trace now reaches each limit 0.9 to 1.5 s after
the closed form (it was under one tick), and a flat cap leaves about 0.1 K
of its budget unspent.

**Two lessons sat on a few hundredths of a kelvin, and one had to move.**

- *The cascade* (`warm-water-panic`). With the facility branch starved to
  18 %, the third bank's trip timer ran out with the silicon 0.06 K over
  the 87 °C line on the old figures. Dow's table gives the coolant 0.9 %
  more heat capacity near 60 °C, the silicon reads 87.00 °C the
  second the timer would expire, and only two banks trip: exactly the two
  whole banks steady state needs (five banks settle at 87.05 °C), so the
  claim that stored heat makes independent protection over-correct was no
  longer shown. Both coolants give three trips at 16 and 17 % and two at
  19 %, so the guided pair (and the tests) now starve the branch to
  17 %, where the third trip has 0.2 K to spare on either coolant. The
  numbers that moved with it: coordinated caps about 83 % (198 kW, about
  42 kW shed, was 86 %, 206 and 34), trips at t=970/975/980 (was
  989/994/999), 127 against 103 kWh (was 130 against 103). Retuning a model
  constant to keep 18 % was not an option the item allows.
- *The labs.* No lab changed its pass or fail. In `full-rack-lean-pumps`
  the leanest passing flow moved from 370 to 366 L/min; the attempt "one
  notch too lean" (365 L/min) still fails, at 85.02 °C, and the hints now
  say so. In `ride-the-flow-loss` the largest fixed derate that stays under
  the silicon ceiling moved from 96 % to 97 % (232.8 kW-compute, still under
  the 237 floor), so the two static-derate attempts moved up one notch each
  (97 % inside the ceiling, 98 % over it); the reference passes with 96 s of
  capping instead of 98.

The facility water still uses the typed 4.186 kJ/(kg·K) and 0.998 kg/L
(`tools/fluid_audit.py` allows them, with the reason): the ride-through
tables are built on them, and `fluids.WATER` is there when they move.
