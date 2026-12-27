# DCI-283 When the cooling stops in DellPowerEdgeR760Thermal's contained aisle: a lumped room model (air, server metal, rack steel, walls, chilled water) gives the minutes to 35 °C, about 1.7 min if only the air absorbed the heat, about 7 min with the metal, about 14 min with the coil's own water and about 51 min when the fans and pumps ride the UPS

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-13

## Summary

DellPowerEdgeR760Thermal treats the room as a boundary condition: in
aisle mode `inlet_c` is the cooling units' supply temperature, set by
the scenario or by a `set-inlet` event, and DCI-078's aisle balance
mixes exhaust back in when the supply falls short. Nothing in the twin
says what happens to that supply when the cooling plant itself stops,
which is the question every operator of an air-cooled room asks after a
power blip: **how long until the inlets cross the limit, and what has to
be on the UPS to cover a chiller restart?**

DCI-108 answers it for liquid (PhysicsCDU, where facility water is the
real buffer). This item answers it for air, where the answer is very
different because air holds almost no heat: a 72 m³ room holds 86.8 kJ
per kelvin, and a row of twenty 700 W servers (14 kW) heats that air
alone at 0.16 K/s, 13 K in under two minutes. What saves the room is
everything else that is the same temperature as the air: the servers'
own metal, the rack steel, the walls, and above all the chilled water
in the coils and pipes, but only if the fans and pumps that couple it to
the air are still running.

## Motivation

- The twin's `inlet_shutdown_c` (55 °C, estimate) and the ASHRAE lines
  it already draws (`ashrae_a2_recommended_c` and friends) are
  thresholds with no clock attached. A ride-through model gives each a
  time.
- The design choice it informs is concrete and costly: put the CRAH
  fans and chilled-water pumps on the UPS (more UPS kW, more batteries)
  or accept a shutdown on every chiller restart (typically several
  minutes; estimate, swept 3 to 15 min).
- It complements DCI-078 (recirculation from a starved aisle), DCI-093
  (UPS runtime from the battery's side) and DCI-108 (the liquid case)
  without repeating them.

## Current state

- `DellPowerEdgeR760Thermal/backend/app/engine.py`: `aisle_supply_m3s`,
  `aisle_params` (row heat = `row_servers` × this server's heat),
  `aisle_steady_error`, the per-tick inlet `inlet_eff`, the
  `inlet_shutdown_c` check (line ~859), `DT = 1.0` s.
- `DellPowerEdgeR760Thermal/backend/app/models.py`: `Environment`
  (`inlet_c` 15 to 45, `row_servers` 1 to 80, `supply_ratio` 0.2 to 1.3,
  `leak_area_m2`).
- `DellPowerEdgeR760Thermal/backend/app/constants.py`:
  `inlet_shutdown_c` 55 (estimate), `aisle_row_servers` 20 (estimate).
- The engine imports `twinkit.aisle`, which is among the files missing
  from `15ddf9c5`; the engine does not import on the branch head until
  those files are committed (see DCI-234).
- No room air volume, no thermal mass, no cooling-plant state.

## Proposed design

### Physics

Write every temperature as a deviation from the pre-event supply `T0`.
Before the event the plant removes exactly the IT heat `P`, so the
deviations start at zero and stay linear in `P`. Four nodes:

- `Ta`, room and aisle air, capacity `Ca = ρ·cp·V`.
- `Ts`, server and rack metal, capacity `Cs`, coupled to the air by
  `Gs` (W/K; the server fans keep this coupling high).
- `Tw`, chilled water that the air can still reach, capacity `Cw`.
  `Cw = 0` when the CRAH fans stop; the coil's own water when fans run
  but pumps stop; the whole loop when both run.
- The envelope (slab, walls, ceiling): a semi-infinite solid behind a
  convective film. Its surface flux is
  `q(t) = (Ta − Tsurf) · h` with
  `Tsurf` from Duhamel's integral over `k / √(π·α·t)`. The first version
  may use a fixed sink with conductance `Gb = h·A`, flagged as
  optimistic beyond about 10 minutes.

Equations (explicit Euler at the engine's 1 s tick is stable: the
fastest time constant below is 40 s):

```
Ca dTa/dt = P − Gs(Ta − Ts) − Gb(Ta − Tsurf) − Gw(Ta − Tw)
Cs dTs/dt = Gs(Ta − Ts)
Cw dTw/dt = Gw(Ta − Tw)
```

With fans and pumps running, `Gw` is large (the coil's UA) and air and
water move together, so the effective capacity is `Ca + Cs + Cw`.

The servers keep running, so `P` stays at its pre-event value until the
twin's own throttling or `inlet_shutdown_c` acts. A refinement couples
the fan law: as inlet rises the server fans speed up, and their power
(cube of speed) adds to `P`; the twin already computes fan watts.

### Numbers (scratch script, every constant an estimate)

Room 6 × 4 × 3 m (72 m³, `Ca` 86.8 kJ/K); 20 servers at 700 W (14 kW);
server metal 28 kg each at 600 J/kg·K plus 120 kg of rack steel at
500 J/kg·K (`Cs` 396 kJ/K); `Gs` 75 W/K a server (1,500 W/K); envelope
108 m² at 4 W/m²·K (`Gb` 432 W/K) to a fixed sink. Supply 22 °C.

| Case | 27 °C | 32 °C | 35 °C |
|---|---|---|---|
| Air only (no metal, no water) | 34 s | 75 s | 103 s |
| Air and metal, fans off | 50 s | 4.0 min | 7.2 min |
| CRAH fans on the UPS, pumps off (50 L in the coil) | 4.5 min | 9.9 min | 13.7 min |
| Fans and pumps on the UPS, 0.25 m³ loop | 9.9 min | 21.8 min | 30.3 min |
| Fans and pumps on the UPS, 0.5 m³ loop | 16.7 min | 36.7 min | 51.0 min |
| Fans and pumps on the UPS, 1.0 m³ loop | 30.2 min | 66.5 min | 92.4 min |

The two-node air-and-metal system has time constants of 40 s (the air
and the fins) and 22.4 min (the room with its metal draining to the
envelope); the second one is why the curve bends after a minute. With
this envelope the room never reaches the twin's 55 °C at 700 W a server
(the final rise is `P / Gb` = 32.4 K), but at 900 W it does, after
30.9 min, and with no envelope at 700 W it does after 15.4 min.

Sensitivity of the 35 °C time, air and metal case: doubling the room
volume 9.3 min; half the metal 4.7 min; double the metal 12.4 min; half
`Gs` 4.2 min; double `Gb` 16.5 min; no envelope 3.9 min. The envelope
conductance is the largest uncertainty, which is why the design asks for
the semi-infinite wall rather than a fixed sink.

### Data model

- `Environment.room` (optional, default `None` keeps every trace
  byte-identical): `volume_m3`, `envelope_m2`, `envelope_h`,
  `envelope_material` (concrete, gypsum; `k`, `ρ`, `c`),
  `metal_kj_per_k_per_server`, `rack_kj_per_k`, `gs_w_per_k_per_server`,
  `coil_water_m3`, `loop_water_m3`, each with `estimated` flags and
  sources in `constants.py`.
- Events `cooling-stop` with `value` one of `all`, `chiller` (fans and
  pumps on UPS), `chiller-and-pumps` (fans on UPS), and `cooling-start`
  with a restart ramp.
- Trace fields `roomAirC`, `metalC`, `chilledWaterC`,
  `rideThroughS` (time left to the next ASHRAE line at the current rate).
- `twinkit/roomthermal.py`: pure `step(state, p_w, plant_mode, dt)` and
  closed-form `time_to(threshold, …)` for the fixed-sink case, used by
  tests to check the integrator.

### Algorithm

1. Each tick, `P` = row heat from the engine (already computed for the
   aisle), plus fan watts.
2. Advance the node temperatures with the plant mode's couplings.
3. In aisle mode the supply the aisle sees is `Tw + approach` when fans
   run (approach from the coil's effectiveness) and `Ta` mixed through
   the leak paths when they don't; DCI-078's balance does the mixing.
4. Report `rideThroughS` by the closed form on the current derivative.
5. `cooling-start` brings the plant back with a first-order ramp
   (estimate, swept).

## Implementation steps

1. Commit the missing `twinkit.aisle` (DCI-234's list) so the engine
   imports.
2. Write `twinkit/roomthermal.py` with the closed form and the
   integrator, and tests reproducing the table above within 2 %.
3. Add the semi-infinite envelope (Duhamel sum with a recursive
   approximation) and test it against the analytic constant-flux
   solution.
4. Add the room settings, events and trace fields; pin a new scenario
   "chiller trips at minute 2, restarts at minute 12" in three variants
   (fans off, fans on UPS, fans and pumps on UPS).
5. Draw a ride-through gauge on the thermal map (or beside DCI-010's
   heat field if built first), and add a lab: "what must be on the UPS
   for a 10-minute restart?".
6. Run DCI-050's sensitivity sweep over the new estimates.

## Acceptance criteria

- With `room` unset, every existing golden trace is unchanged.
- The integrator matches the closed form within 1 % for the fixed-sink
  case at every threshold in the table.
- The three-variant scenario shows the 35 °C crossing at about 7, 14
  and 51 minutes (the defaults above). The lab's answer: the
  fans-and-pumps variant holds the air below 27 °C through a 10-minute
  restart only with at least about 0.26 m³ of loop water (27 °C at
  609.5 s with 0.26 m³, at 593.5 s with 0.25 m³, from the script).
- Every constant in the new block is marked estimated with a reason, or
  cites a source.

## Effort estimate with reasoning

XL, deep reasoning: a new shared physics module, a transient conduction
model that has to be checked against analytic solutions, a four-node
coupled system whose couplings change with plant state, integration
with the existing aisle balance, three pinned scenarios, a lab and a
sensitivity sweep. Most of the cost is the verification: each number in
the table must be reproduced by two independent routes.

## Risks

- Every room constant is an estimate, and the envelope dominates the
  answer after a few minutes; the twin must show the range, not one
  number.
- The servers' own response (throttling, fans speeding up) changes `P`
  during the event; leaving it constant is conservative early and
  pessimistic late.
- Coupling to the aisle balance assumes the containment still holds
  when the cooling units stop; a door opened in a panic is a different
  scenario.
- Scope creep into a full room CFD; the point is the ordering of the
  buffers, which the lumped model gets right.

## Status history

- 2026-12-13: Proposed (16:00 ET slot). Engine, models and constants
  read on `add-ai-factory-twins` `5f368ec`; the engine could not be run
  there because `twinkit.aisle` is missing; every figure from a scratch
  script, all estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
