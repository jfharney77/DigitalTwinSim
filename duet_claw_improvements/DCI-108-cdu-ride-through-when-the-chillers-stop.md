# DCI-108 Ride-through in PhysicsCDU when the chillers stop: two minutes of coolant, the facility water's volume as the real buffer, 23 seconds if the CDU pumps are not on the UPS, and why a flat cap from the first second beats holding 85 °C

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-08

## Summary

When a utility feed drops, the UPS carries the IT load, but chillers are
usually not on the UPS and take minutes to restart. A liquid-cooled rack
then has only stored heat capacity between it and a thermal trip. PhysicsCDU
already integrates the coolant loop's stored heat, but it has no event for
"the facility side stops cooling" and no notion of how much facility water
there is. This item adds a physically grounded ride-through model: the
coolant loop and the facility loop as two lumped capacities coupled by the
existing counterflow exchanger, the CDU valve that holds the supply setpoint
until it cannot, and the silicon limit. It derives exact closed forms
(checked against a time-stepped simulation to 0.01 min), answers four design
questions with numbers from the twin's own constants, and proves that a
constant power cap chosen at the moment of the outage delivers more work than
the coordinated controller's current "hold 85 °C" behaviour.

On the twin's `standard` rack (five 40 kW banks, 200 kW at full load), with
its own constants:

- Coolant alone (facility pumps stopped): **116 s** to the 85 °C silicon
  target.
- CDU pumps stopped too: **21 s** to target, **23 s** to the 87 °C trip.
- Facility water still circulating, no chiller: 1 m³ of facility water buys
  **16.8 min**; 2 m³ buys **31.1 min**. But the facility water passes the
  C7000's stated 40 °C inlet limit at **8.6 min** and **16.7 min**: the
  equipment's rating runs out first.
- With 10 minutes to cover and no facility circulation, a flat cap at a
  clock of 0.63 survives with **376 full-load seconds** of work; holding
  85 °C (full speed, then the cap floor) trips at **471 s** with 305.

## Motivation

- "How long do we have when the chillers stop?" is the first question a
  facility engineer asks about a liquid-cooled rack, and the answer decides
  whether the CDU pumps, the facility pumps or a buffer tank go on the UPS.
  The twin can answer it from first principles with constants it already has.
- The twin's argument for the Integrated Rack Controller is that coordinated
  capping beats panicked trips. A ride-through adds the time dimension: the
  question is no longer "what cap holds 85 °C" but "what cap spends a fixed
  heat budget best over an outage of known length". That is a different
  optimisation, and the answer is not the current controller's.
- DCI-093 asks whether the UPS lasts until the generator starts. This item
  asks the matching thermal question; together they say whether a site
  survives a utility outage, not just whether the lights stay on.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsCDU/backend/app/engine.py`: one coolant loop with heat capacity
  `loop_heat_capacity()` = 200 L × 1.04 kg/L × 3.8 kJ/(kg·K) plus 40 kg ×
  0.5 kJ/(kg·K) of exchanger steel = **810.4 kJ/K**, integrated every tick;
  a counterflow ε-NTU exchanger (`hx_ua0_kw_per_k` 47.3 kW/K clean); a
  facility valve that throttles to hold `min_supply_c` (32 °C default);
  facility supply 17 °C default; facility branch design rate 220 kW ÷ 6 K =
  36.7 kW/K; events `set-facility-supply`, `set-facility-flow-cap`,
  `fail-pump`, `set-fouling` and others. The facility supply temperature is
  an input; nothing makes it rise when the plant stops.
- Silicon: `supply + ½·rise + R_chip·q_bank`, with `r_chip_k_per_kw` 0.5 K/kW
  at nominal flow, `tau_chip_s` 15 s, `chip_target_c` 85 °C,
  `chip_trip_c` 87 °C; the coordinated policy caps banks with `cap_kp`
  toward the target, floor `cap_floor` 0.15.
- `group_kw` 40 kW, `group_idle_fraction` 0.08; `flow_nominal_lpm` 340.
- `c7000_max_facility_c` 40 °C (Dell PowerRack blog, May 2026: "warmer
  facility water inlet temperatures up to 40 degrees Celsius").
- No "outage" event, no facility loop volume, no buffer tank, no notion of
  which pumps are on the UPS. A search of both branches for ride-through,
  buffer tank and chiller restart finds nothing in any cooling twin.

## The model

### 1. State and parameters

Symbols (values for the `standard` rack at full load):

| Symbol | Meaning | Value |
|---|---|---|
| Q | IT heat into the coolant | 200 kW |
| C_s | coolant loop + exchanger heat capacity | 810.4 kJ/K |
| ṁc_s | coolant capacity rate, 340 L/min PG25 | 22.39 kW/K |
| ṁc_f | facility capacity rate, valve wide open | 36.67 kW/K |
| ε | exchanger effectiveness at those rates, UA 47.3 kW/K | 0.766 |
| V_f | facility water volume that keeps circulating (new) | 0 to 5 m³ |
| C_f | V_f × 4.178 kJ/(L·K) | 0 to 20,890 kJ/K |
| T_set | coolant supply setpoint | 32 °C |
| T_f0 | facility water at the moment of the outage | 17 °C |
| R | per-bank package resistance | 0.5 K/kW |
| T* | silicon target | 85 °C |

The coolant node is the loop's mean temperature T_c; the supply is
`T_sup = T_c − Q/(2·ṁc_s)` and the return `T_ret = T_sup + Q/ṁc_s`
(cold plates are fast against the loop, `tau_chip` 15 s against minutes).
The facility node is one well-mixed volume at T_f (the "mixed tank"
assumption; section 6 treats a stratified tank).

With the chillers stopped and the facility pumps running:

```
C_s · dT_c/dt = Q − q
C_f · dT_f/dt = q
q = min( ṁc_s·(T_ret − T_set),  ε·C_min·(T_ret − T_f) )
```

The first term of the `min` is what the valve asks for to hold the setpoint;
the second is the most the exchanger can carry with the valve wide open
(C_min = ṁc_s here). Silicon is `T_si = T_sup + Q/(2·ṁc_s) + R·Q/n_banks`.

### 2. The silicon budget

At full load the rise is Q/ṁc_s = 8.93 K and R·q_bank = 20 K, so silicon
starts at 32 + 4.47 + 20 = **56.47 °C**, and the supply may rise to
T_sup,max = 85 − 4.47 − 20 = **60.53 °C** before silicon reaches its target:
28.53 K of supply headroom.

### 3. Phase A: the valve opens

While the valve can still hold 32 °C, q = Q exactly and all heat goes into
the facility water: T_f rises at Q/C_f. The valve is wide open when
ε·C_min·(T_ret − T_f) = Q, i.e. at

```
T_f,A = T_set + Q/ṁc_s − Q/(ε·C_min) = 32 + 8.93 − 11.66 = 29.27 °C
```

(the approach at full load is 2.73 K). Phase A lasts
`t_A = C_f·(T_f,A − T_f0)/Q`.

### 4. Phase B: both loops warm, and the approach shrinks

After the valve is wide open, both nodes warm. A naive closed form assumes
the approach stays at its full-load value, giving
`t_B = (C_f + C_s)·(T_sup,max − T_set)/Q`. That underestimates the time by
0.4 to 0.8 min, because in phase B the exchanger carries less than Q (the
coolant stores the rest), so the facility water finishes closer to the
coolant. In the quasi-steady state both nodes rise at the same rate, so the
exchanger carries `q_B = φ·Q` with `φ = C_f/(C_f + C_s)`, and the approach is

```
approach_B = φ·Q/(ε·C_min) − Q/ṁc_s
```

The total heat stored when silicon reaches T* is then

```
E = C_f·(T_f,end − T_f0) + C_s·(T_sup,max − T_set),
T_f,end = T_sup,max − approach_B,
t* = E / Q.
```

This matches a 50 ms Euler simulation of the full equations (section 1) to
the second decimal of a minute at every volume tested:

| V_f (m³) | naive closed form | corrected closed form | simulation | T_f at the end |
|---|---|---|---|---|
| 0 | 1.93 min | 1.93 min | 1.93 min | — |
| 0.25 | 5.48 | 5.92 | 5.92 | 62.9 °C |
| 0.5 | 9.03 | 9.60 | 9.60 | 61.1 °C |
| 1 | 16.13 | 16.79 | 16.79 | 59.7 °C |
| 2 | 30.34 | 31.06 | 31.06 | 58.8 °C |
| 5 | 72.96 | 73.72 | 73.72 | 58.2 °C |

(The simulation's script is to be checked in as
`tools/cdu_ridethrough_tables.py`; the table must be regenerated, not
copied.)

### 5. The equipment's own limit comes first

The facility water in the table ends near 60 °C. Dell states the C7000
supports facility inlet water up to 40 °C. Simulating until T_f = 40 °C:

| V_f (m³) | time to 40 °C facility water | coolant supply then |
|---|---|---|
| 0.25 | 2.4 min | 37.9 °C |
| 0.5 | 4.5 | 39.5 |
| 1 | 8.6 | 40.8 |
| 2 | 16.7 | 41.7 |
| 5 | 40.7 | 42.3 |

So the honest ride-through answer has two numbers: when the facility water
leaves the CDU's rated range, and when silicon reaches its target. The twin
should show both and not claim that operation between them is supported.

Rule of thumb from the closed form, per kilowatt and per minute, with the
40 °C limit binding and phase A dominating: each minute at 1 kW stores
60 kJ, and 1 L of facility water between 17 and about 40 °C holds about
96 kJ, so roughly **0.6 L of circulating facility water per kW per minute**.
For 200 kW and 10 minutes that is about 1.2 m³, against the table's 1 m³ ≈
8.6 min. The rule is a planning check, not a replacement for the table.

### 6. A stratified tank

A tank that stays stratified returns water at T_f0 until the thermocline
reaches the outlet, then fails quickly. With a perfect plug, the supply stays
at the setpoint for `V_tank·ρc_p·(T_ret,f − T_f0)/Q` and the valve never
opens wide, so the silicon budget is untouched until the plug arrives. For
the same volume, a stratified tank holds the CDU in its rated range for
longer than a mixed one (all stored water leaves at 17 °C instead of
warming the supply), and ends abruptly. The model offers `tank = "mixed" |
"stratified"` and treats real tanks as mixed by default, because mixing
depends on diffusers the twin cannot see.

### 7. Pumps not on the UPS

If the CDU pumps stop, the coolant stops and each bank has only its cold
plates and silicon: C_bank = tau_chip/R = 15 s ÷ 0.5 K/kW = 30 kJ/K. At
40 kW per bank the silicon rises 1.33 K/s from 56.5 °C: **21 s** to 85 °C,
**23 s** to the 87 °C trip. No buffer volume anywhere in the building helps
if the pumps that move it are dark. The lesson's first slide is "pumps on the
UPS", in numbers.

### 8. Spending a fixed heat budget: flat cap against "hold 85 °C"

With a known restart time T_r and no facility circulation (the hardest case),
the rack has a heat budget: the coolant may warm until silicon reaches T*.
Power at cap c per bank is `P(c) = G·(f_idle + (1 − f_idle)·c)` with G =
200 kW, f_idle = 0.08. Work rate is the clock fraction. Under DVFS, dynamic
power scales roughly with f·V² and V with f, so the dynamic share goes as
the cube of the clock and the clock as the cube root of the dynamic share
(an estimate to be replaced by `twinkit/dvfs.py` once DCI-084 lands).

Claim: for any feasible cap trajectory, the constant cap that exactly
exhausts the budget at T_r delivers at least as much work. Proof sketch:
work over the outage is ∫ w(P(t)) dt with w concave in P (cube root of an
affine function). Heat stored is ∫ P dt, and the budget's limit depends on
P only through the silicon offset at the end, which a constant P minimises
for a given mean. By Jensen's inequality ∫ w(P) dt ≤ T_r · w(mean P), and the
constant trajectory meets the budget with the largest admissible mean. The
spec must write this out in full, including the end-point dependence of the
budget on P (the supply limit is T* − P/(2ṁc_s) − R·P/n, which rises as P
falls).

Numbers (the constant cap solved by bisection so that `P·T_r` equals the
budget at that P; "reactive" is full speed until silicon reaches 85 °C, then
the 0.15 cap floor, an approximation of today's controller that the engine
run will replace):

| Restart time | Flat cap: heat | dynamic share | clock | work (full-load s) | Reactive: work | Reactive outcome |
|---|---|---|---|---|---|---|
| 300 s | 107.6 kW | 0.498 | 0.793 | 238 | 214 | survives |
| 600 s | 61.4 kW | 0.247 | 0.627 | 376 | 305 | trips at 471 s |
| 900 s | 43.0 kW | 0.147 | 0.527 | 475* | 305 | trips at 471 s |

\* Below the 0.15 floor; at the floor (43.6 kW) the budget lasts 886 s, so
nothing survives a 15-minute restart without facility circulation unless the
floor is lowered or volume is added. The reactive policy fails because it
spends the budget at full speed in the first 116 s, then can only slow the
rise, never reverse it.

The engine should offer `outage_policy = "hold-target" | "flat-cap"`, with
the flat cap computed once at the outage from the restart estimate and
re-solved if the estimate changes.

## Proposed design

### Data model

- `Environment.facility_volume_l: float = 0` (circulating facility water
  shared with this rack; for a hall serving N racks, the rack's share).
- `Environment.tank: Literal["mixed", "stratified"] = "mixed"`.
- `Environment.ups: set of {"cdu_pumps", "facility_pumps"}`, default both.
- Events: `chiller-trip` (value = restart estimate in s), `chiller-restore`,
  `utility-loss` (applies the UPS set: anything not on it stops).
- `SimState`: `facility_water_c`, `facility_cooling: bool`,
  `ride_through_s` (closed-form time left to the silicon target),
  `rated_left_s` (time to 40 °C facility water), `heat_budget_kj`.
- `Summary`: `ride_through_min`, `rated_min`, `work_full_s`, `tripped`.

### Algorithm

1. Without `chiller-trip`, nothing changes: the facility supply stays an
   input. Every existing trace and golden digest is byte-identical.
2. After `chiller-trip`, the facility node integrates `C_f·dT_f/dt = q`
   (mixed) or advances a plug front (stratified) and supplies T_f as the
   exchanger's facility inlet. With `V_f = 0` and facility pumps on the
   UPS, the facility branch carries nothing.
3. Every tick, compute `ride_through_s` and `rated_left_s` from the closed
   forms of sections 3 to 5 at the current state (a read-out, not the
   integration).
4. `flat-cap` policy: at the trip, bisect for the constant cap that uses
   the budget by the restart estimate; apply it to every bank together.
5. `utility-loss` with CDU pumps off: coolant flow zero, each bank uses its
   own `tau_chip` capacity; trips follow the existing trip logic.

### Tests

- Closed form against the engine: for V_f in {0.25, 0.5, 1, 2, 5} m³ the
  traced time to the silicon target matches the corrected closed form to
  within one tick.
- Energy ledger every tick: IT heat = d(stored coolant)/dt +
  d(stored facility)/dt (no chiller).
- Monotonicity: ride-through time is non-decreasing in V_f and
  non-increasing in Q.
- Pumps off: trip within 20 to 26 s on `standard`.
- Policy: on V_f = 0, T_r = 600 s, `flat-cap` survives and does more work
  than `hold-target`, which trips.

## Implementation steps

1. Write `PhysicsCDU/spec_ride_through.md` with sections 1 to 8 derived in
   full, including the Jensen proof with the end-point term, and re-compute
   every table independently with `tools/cdu_ridethrough_tables.py`.
2. Find one chiller vendor's published restart time (from a datasheet, not
   a blog) to set the default restart estimate; until then the default is
   600 s, marked estimated.
3. Add the fields, events and the facility node to the engine behind
   `chiller-trip`; extend the heat-ledger test.
4. Add the read-outs and the `flat-cap` policy.
5. Guided scenario "The chillers stop": the same outage on V_f = 0, 1 and
   2 m³, then with CDU pumps off the UPS, then the two policies.
6. LoopView: a facility-water level gauge with the 40 °C line, and a
   countdown pair (rated, silicon).

## Acceptance criteria

- The five-row volume table, the 40 °C table and the policy table come out
  of the engine to the stated precision on the `standard` preset.
- No existing trace changes without a `chiller-trip` or `utility-loss`
  event.
- The guided scenario's log states both countdowns and names which limit
  ends the ride-through.

## Effort estimate with reasoning

XL, deep reasoning (about 400k to 700k tokens): two coupled ODEs with a
switching valve, a closed form that needed a non-obvious correction to match
the simulation, an optimisation proof with an end-point dependence, a
stratified-tank variant and three tables that must be re-derived
independently before any code. The engine work itself is about a day; the
reasoning and verification are the rest.

## Risks

- Lumped facility water is a simplification: a real hall's piping has
  transport delay, and the first minutes deliver water at T_f0 regardless.
  That makes the mixed model conservative, which is the right direction for
  a safety answer, but the spec should say so.
- The cube-root work model is an estimate; DCI-084's clock model should
  replace it, and the policy table will move.
- The C7000's 40 °C figure is from a vendor blog, as the twin already
  records. If Dell publishes a datasheet limit, use that.
- Readers may take ride-through times as design numbers. The lesson must
  say they are for this twin's estimated loop volume and resistances.

## Status history

- 2026-12-08: Proposed. `engine.py`, `constants.py`, `models.py` and
  `presets.py` read on `8a5be8a`; all tables computed with a short two-node
  script using the twin's own constants and checked against a 50 ms Euler
  simulation of the same equations.
- 2026-12-08: Approved. John wrote "Approve DCI-106, 107 108 109 110" in
  the channel at 23:31 UTC; moved to P1 at the top of the build list.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing ridethrough.py and spec_ride_through.md. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
