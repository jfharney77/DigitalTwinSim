# When the cooling stops: the room's ride-through (DCI-283)

The twin treats the room as a boundary condition: `inlet_c` is given. This
note derives the model behind `POST /api/ridethrough`, which answers what
the catalog item asks: when the room's cooling plant stops and the servers
keep running, how long until the inlets cross a line, and what has to be on
the UPS to cover a chiller restart.

Every table between `<!-- table:... -->` markers is written by
`tools/room_ridethrough_tables.py --write` and checked by `--check`, which
`backend/tests/test_ridethrough.py` runs.

## 1. Why air alone is no buffer

A 6 × 4 × 3 m room holds 72 m³ of air: `Ca = 1.2 × 1005 × 72 = 86.8 kJ/K`.
Twenty 700 W servers put 14 kW into it, so the air alone warms at
`14,000 / 86,832 = 0.16 K/s`: 13 K, from 22 to 35 °C, in 81 seconds. What
saves the room is everything else that is the same temperature as the air.

## 2. The nodes

| Node | Capacity | Coupled to | By | Only while |
|---|---|---|---|---|
| air | `Ca = ρ·cp·V` | everything | | |
| metal (servers, racks) | `Cs` | air | `Gs` | always (server fans) |
| coil water | `Cc` | air | `Gw` | the cooling units' fans run |
| loop water | `Cl` | coil water | `Gp = ṁ·cp` | the pumps run |
| envelope | slab of cells | air | film `h·A` | always |

In absolute temperatures (`twinkit/roomthermal.py`):

```
Ca dTa/dt = P − Gs(Ta − Ts) − [fans] Gw(Ta − Tc) − q_env
Cs dTs/dt = Gs(Ta − Ts)
Cc dTc/dt = [fans] Gw(Ta − Tc) − [pumps] Gp(Tc − Tl)
Cl dTl/dt = [pumps] Gp(Tc − Tl) − Q_chiller
```

Before the event the chiller removes exactly `P`, so `Tc = Ta − P/Gw` and
`Tl = Tc − P/Gp`. The coil and the pumps are taken as sized for this row:
`Gw = P / 12 K` and `Gp = P / 5 K` (22 °C air, coil water at 10 °C, loop at
5 °C). Both approaches are estimates and are in the sensitivity sweep.

The envelope is a slab cut into cells with an adiabatic far face (150 mm of
concrete in 30 cells by default). The first cell sees the air through the
film in series with half a cell. Explicit stepping at 1 s is stable: the
fastest time constant in the default room is about 32 s and the slab's
cell Fourier number is 0.03.

## 3. Where the lost heat goes in

The catalog spec writes one set of equations with `P` on the air node in
every case and calls `Gw` "large". Written in rises above the pre-event
state, the steady flows cancel and what remains is the heat the stopped
plant no longer removes, **entering at the node it used to be removed
from**:

```
nothing on the UPS   Ca a' = P − Gs(a−s) − q_env
fans                 Ca a' =   − Gs(a−s) − q_env − Gw(a−c);   Cc c' = Gw(a−c) + P
fans and pumps       as fans, with  Cc c' = Gw(a−c) − Gp(c−l);  Cl l' = Gp(c−l) + P
```

With the fans running the air is not heated by `P` at all: the coil goes on
taking `P` out of it and it is the *water* that warms, the air following it.
The independent tool integrates this form; the twin integrates the absolute
form; they agree to four figures (§5).

One consequence the one-lump model misses: as the metal and the envelope
take a share of the heat, the coil carries less than `P`, so the air sits
closer to the water than the 12 K it started at. The air therefore rises
*less* than the water does, and the water rows last longer than one lump
says (§6).

## 4. Three routes to each number

1. **Exact.** For a constant plant and a fixed-sink or absent envelope the
   equations are linear. `roomthermal.linear_response` symmetrises them
   (`y = C^½ x`), diagonalises the at-most 4 × 4 matrix by Jacobi rotations,
   and sums `g_i (1 − e^(−λ_i t)) / λ_i` over the modes (`g_i t` for a zero
   mode). `time_to` bisects it. The two-node air-and-metal room has time
   constants of 40 s and 22.4 min, as the catalog spec says.
2. **Explicit Euler at 1 s** (`roomthermal.step`), absolute temperatures,
   slab envelope: what the route serves.
3. **The tool** (`tools/room_ridethrough_tables.py`): the rises form of §3,
   classical Runge-Kutta, and for the conducting envelope a semi-infinite
   solid answered by Duhamel's integral over the surface flux,
   `θ(t) = 1/(e√π) ∫ q(τ)/√(t−τ) dτ` with `e = √(kρc)`. It imports
   nothing from routes 1 and 2.

The slab is also checked against Carslaw and Jaeger's convective step
solution, `1 − exp(β²) erfc(β)` with `β = h√(αt)/k`, within 1 % of the film
flux over an hour (`twinkit/tests/test_roomthermal.py`). After an hour a
concrete surface behind a 4 W/(m²·K) film has followed 14 % of a step in
air temperature, so for concrete a fixed sink is only mildly optimistic.
The catalog spec expected the envelope model to be the largest uncertainty;
the film coefficient is, and plasterboard instead of concrete is a small
change at these time scales because the film, not the solid, limits the
flux.

## 5. The catalog spec's room, recomputed

Fixed-sink envelope (108 m² at 4 W/(m²·K), 432 W/K), 14 kW, supply 22 °C.

<!-- table:fixed -->
| Case | Line | Spec prints | Exact (modal) | Euler 1 s | This file (RK4, rises) |
|---|---|---|---|---|---|
| Air only (no metal, no water) | 27 °C | 34 s | 34 s | 34 s | 34 s |
| Air only (no metal, no water) | 32 °C | 75 s | 74 s | 74 s | 74 s |
| Air only (no metal, no water) | 35 °C | 103 s | 103 s | 103 s | 103 s |
| Air and metal, fans off | 27 °C | 50 s | 50 s | 50 s | 50 s |
| Air and metal, fans off | 32 °C | 4.0 min | 4.0 min | 4.0 min | 4.0 min |
| Air and metal, fans off | 35 °C | 7.2 min | 7.2 min | 7.2 min | 7.2 min |
| Fans on the UPS, 50 L in the coil | 27 °C | 4.5 min | 4.8 min | 4.8 min | 4.8 min |
| Fans on the UPS, 50 L in the coil | 32 °C | 9.9 min | 10.6 min | 10.6 min | 10.6 min |
| Fans on the UPS, 50 L in the coil | 35 °C | 13.7 min | 14.9 min | 14.9 min | 14.9 min |
| Fans and pumps, 0.25 m³ loop | 27 °C | 9.9 min | 19.5 min | 19.5 min | 19.5 min |
| Fans and pumps, 0.25 m³ loop | 32 °C | 21.8 min | 37.3 min | 37.3 min | 37.3 min |
| Fans and pumps, 0.25 m³ loop | 35 °C | 30.3 min | 49.7 min | 49.7 min | 49.7 min |
| Fans and pumps, 0.5 m³ loop | 27 °C | 16.7 min | 30.9 min | 30.9 min | 30.9 min |
| Fans and pumps, 0.5 m³ loop | 32 °C | 36.7 min | 60.6 min | 60.6 min | 60.6 min |
| Fans and pumps, 0.5 m³ loop | 35 °C | 51.0 min | 81.7 min | 81.7 min | 81.7 min |
| Fans and pumps, 1.0 m³ loop | 27 °C | 30.2 min | 52.1 min | 52.1 min | 52.1 min |
| Fans and pumps, 1.0 m³ loop | 32 °C | 66.5 min | 106.3 min | 106.3 min | 106.3 min |
| Fans and pumps, 1.0 m³ loop | 35 °C | 92.4 min | 145.0 min | 145.0 min | 145.0 min |
<!-- /table -->

The same room behind 150 mm of concrete:

<!-- table:slab -->
| Case | Line | Twin (30 cells, Euler 1 s) | This file (semi-infinite, Duhamel) |
|---|---|---|---|
| Air only (no metal, no water) | 27 °C | 34 s | 34 s |
| Air only (no metal, no water) | 32 °C | 74 s | 74 s |
| Air only (no metal, no water) | 35 °C | 102 s | 102 s |
| Air and metal, fans off | 27 °C | 50 s | 50 s |
| Air and metal, fans off | 32 °C | 4.0 min | 4.0 min |
| Air and metal, fans off | 35 °C | 7.1 min | 7.1 min |
| Fans on the UPS, 50 L in the coil | 27 °C | 4.8 min | 4.8 min |
| Fans on the UPS, 50 L in the coil | 32 °C | 10.4 min | 10.5 min |
| Fans on the UPS, 50 L in the coil | 35 °C | 14.6 min | 14.6 min |
| Fans and pumps, 0.25 m³ loop | 27 °C | 19.3 min | 19.3 min |
| Fans and pumps, 0.25 m³ loop | 32 °C | 36.4 min | 36.4 min |
| Fans and pumps, 0.25 m³ loop | 35 °C | 48.0 min | 48.0 min |
<!-- /table -->

## 6. Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| Water rows: 13.7, 30.3, 51.0, 92.4 min to 35 °C | 14.9, 49.7, 81.7, 145.0 min (fixed sink) | The spec's figures are one lump of air, metal and water, `τ = (Ca + Cs + Cw)/Gb`, reproduced to the printed digit in `test_the_specs_water_rows_are_the_one_lump_limit`, where the node model also reaches them as `Gw`, `Gp`, `Gs → ∞`. With a 12 K coil approach the air rises less than the water (§3). The spec's loop rows also leave out the 50 L in the coil. |
| "about 7, 14 and 51 minutes" for the three variants | 6.8, 14.2 and 75.8 min in the guided scenario | Same reason for the third; the first two agree. The guided row is 14.25 kW (the engine's 712.6 W a server), not 14 kW, behind concrete, not a fixed sink. |
| Lab answer: at least about 0.26 m³ of loop for a 10-minute restart under 27 °C | 0.12 m³ | One lump again (27 °C at 609.5 s with 0.26 m³ is the lumped crossing). The route's figure includes the chiller's 60 s ramp after the restart, during which the air is still rising. |
| Sensitivity: half the metal gives 4.7 min | 4.6 min | 4.645 min by the exact solution; the spec rounded up. The other six figures match. |
| `P` on the air node in every mode | at the node the plant stopped serving | §3. |
| Envelope "may use a fixed sink, flagged as optimistic beyond about 10 minutes" | conducting slab by default, fixed sink and plasterboard in the sweep | For concrete the fixed sink is about 3 % optimistic at 7 minutes and 5 % at 76. |
| `Environment.room` settings and `cooling-stop` / `cooling-start` events inside the engine's tick; trace fields on `SimState` | Built on 2026-12-26 as an opt-in path (§10): the events exist, the room ticks inside the engine only in a run that has a `cooling-stop`, and the fields are on `RoomSimState` (and its seven combinations), not on `SimState`. `stop_at_s` / `restart_after_s` stay the route's alone. | Every run without the event, the default, every guided scenario and every earlier lab, is byte-identical (golden digests unchanged). |
| Event `value` one of `all`, `chiller`, `chiller-and-pumps` | `index` 0, 1, 2: nothing, the cooling units' fans, or fans and pumps on the UPS; absent reads `room.on_ups` | `SimEvent.value` is a number; `index` is the field the twin already uses for a choice. The spec's names describe what stops, the twin's what keeps running. |
| Trace fields `roomAirC`, `metalC`, `chilledWaterC`, `rideThroughS` | `roomAirC`, `metalC`, `coilWaterC`, `loopWaterC`, `cooling`, `coolingOnUps`, `rideThroughS` | The water is two nodes, coil and loop, as in the route. |
| Row heat "from the engine (already computed for the aisle), plus fan watts" | wall watts × row | The aisle's figure is the heat in the air stream. The wall figure adds the supply losses and already contains the fans; all of it ends up in the room. |
| `twinkit.roomthermal.step(state, p_w, plant_mode, dt)` | `step(state, p_w, plant, room, dt)` | The room is an argument, not module state. |
| A graded lab, "what must be on the UPS for a 10-minute restart?" | `ride-out-the-restart` (difficulty 3, §11), graded from the engine's own room | Built on 2026-12-26, once the events put the room in the trace. Its answer is 0.12 m³ with fans and pumps on the UPS, not 0.26 m³ (the one-lump figure above). |
| Supply through DCI-078's aisle balance (step 3: `Tw + approach` when fans run, `Ta` through the leak paths when they do not) | fans running: the aisle balance as before with the room's air as its supply temperature; fans stopped: no supply, the servers' flow is what the leak paths let in and their inlet the room's air | Built on 2026-12-26 (§10). The room has one air node, so the supply is `Ta`, not `Tw + approach`: the coil's approach is already the `Gw` between air and water. With no supply `twinkit.aisle.point` divides by zero, so `engine.aisle_point_no_supply` takes the pressure from `aisle.solve_pressure` and the flows from its two laws. |
| DCI-050's sensitivity sweep | a one-at-a-time sweep in the route (nine estimates, halved and doubled or swapped) | Kept inside the route so the panel can show the range beside the number. |

## 7. Coupling to the engine without changing it

The servers answer back: as the inlet rises their fans speed up (fan power
goes with the cube of speed), they may throttle, and at `inlet_shutdown_c`
they power off. The route runs the room and the engine in turn:

1. the engine on the bare scenario gives the row's heat at the stop;
2. the room at that constant heat gives the air;
3. the air becomes `set-inlet` events (one per 0.25 K of change) and the
   engine runs again, giving wall watts per tick;
4. the room runs on those watts; repeat from 3 until the air moves less
   than 0.05 K between passes (six passes at most).

The system is causal, so each pass is right for longer than the last. A
power-off takes one pass to find and one to confirm. The residual is served
as `couplingResidualK`. In the guided scenario the row's fans add up to
0.9 kW to the 14.25 kW; left with no restart and nothing on the UPS the row
powers off 39 minutes after the stop.

`coupledScenario` in the response is the selected variant as an ordinary
scenario, so the simulator can play it.

After a restart the fans and pumps are back at once and the chiller returns
to 1.25 × the row's heat on a 60 s first-order ramp, removing no more than
brings the loop back to its starting temperature. All three are estimates.

## 8. The guided scenario against the tool

Unbroken times (no restart, heat held at its pre-event value):

<!-- table:guided -->
Row heat 14.25 kW (20 × 712.6 W).

| On the UPS | Line | Twin's route | This file |
|---|---|---|---|
| none | 27 °C | 48 s | 48 s |
| none | 32 °C | 3.8 min | 3.8 min |
| none | 35 °C | 6.8 min | 6.8 min |
| fans | 27 °C | 4.6 min | 4.6 min |
| fans | 32 °C | 10.2 min | 10.2 min |
| fans | 35 °C | 14.2 min | 14.2 min |
| fans-and-pumps | 27 °C | 29.7 min | 29.7 min |
| fans-and-pumps | 32 °C | 57.2 min | 57.2 min |
| fans-and-pumps | 35 °C | 75.8 min | 75.8 min |
<!-- /table -->

<!-- table:loop -->
| | Smallest loop holding the air under 27 °C through a 10-minute restart |
|---|---|
| Spec prints (one lump, restart instant) | about 0.26 m³ |
| Twin's route | 0.12 m³ |
| This file | 0.12 m³ |
<!-- /table -->

## 9. Limits

- One well-mixed air node. A real room has a hot and a cold side, and when
  the cooling units' fans stop the servers breathe their own exhaust sooner
  than the mean air temperature says. The fans-off times are an upper bound.
- Containment is assumed intact; a door opened in a panic is another model.
- Coil water is coupled by the same `Gw` whether or not it is flowing, and
  the loop is one mixed volume with no transport delay.
- The coil and pumps are sized for the row's heat at the stop, so a lightly
  loaded row gets a small coil.
- No humidity, no latent load, no lights or people.
- Every room constant is an estimate (`backend/app/room_constants.py`); the only cited figure is the ASHRAE A1 line.
- With the cooling units' fans stopped in aisle mode no air comes back
  through the stopped units (estimate: their dampers shut), so the row
  breathes through the containment's gaps alone. Units that leave an open
  path would starve it less; at a free-air flow the same run would peak at
  38.5 °C of room air without throttling, as in fixed mode.
- The route (`POST /api/ridethrough`) keeps the aisle's supply flowing in
  aisle mode; only the engine's events stop it.
- A loop of 0 m³ gives the restarted chiller nothing to act on, so the room
  never recovers.
- The water sits a fixed 12 K and 17 K below the supply (estimates), so a
  supply under 17 °C puts the loop water below 0 °C.

## 10. The room inside the engine (opt-in)

A scenario with a `cooling-stop` event runs the same room inside the
engine's 1 s tick. Nothing else does: the run is selected by the event, not
by `Environment.room`, so every existing scenario (the `cooling-stops`
guided scenario included, which carries a room and no event) simulates
byte-for-byte as before.

- **Before the stop** the plant holds the room at `steady()` for this
  tick's row heat. The fields show it; the inlet is the supply as always.
- **At the stop** the room is built for the row heat at that tick (the coil
  and pumps sized for it, as in the route) and starts from its steady state.
  The event's `index` (or `room.on_ups`) says what stays on the UPS.
- **Each tick after it** `env.inlet_c` is the room's air, so fixed-mode
  recirculation, the aisle balance, the fan controller and the inlet
  power-off all see it; then the row's heat (`ac_power_w × row_servers`)
  steps the room by one explicit-Euler second. A `set-inlet` event is logged
  and ignored once the room sets the inlet.
- **Aisle mode.** With the cooling units' fans running the aisle balance is
  unchanged except that its supply temperature is the room's air. With them
  stopped there is no supply: `aisleSupplyM3S` is 0 and every cubic metre
  the servers pull (`aisleServerM3S`, `recircPct` 100) comes in from the
  room through the gaps. With `Q_c = 0` the two flow laws give the share of
  the free-air flow in closed form, `K/√(K² + Q²/a)` with `K = C_d A √(2/ρ)`,
  `Q` the row's free flow and `a` its shut-off pressure, at any fan speed:
  23.5 % at the default 0.03 m². In a pressurised aisle that is a second
  effect of the stop beside the warming: BALANCED under HPC, 20 servers,
  supply ratio 1, goes from the 15 % fan floor to 100 % within ten seconds
  and throttles for 608 of the 1,500 s, where the fixed-mode run does not
  throttle at all; giving off less heat, its room peaks at 34.2 °C, not
  38.5 °C. With no gaps at all the flow is held at 1 % of free air
  (`room.SEALED_FLOW_FLOOR`, a numerical guard). The bistable-speed search
  rests while there is no supply.
- **`cooling-start`** brings back fans, pumps and the chiller on the same
  60 s ramp the route uses (`room.restart_plant`).
- **`rideThroughS`** is the time to the next line at this tick's rate of
  rise, as in the route.

The engine's room and the route's coupled run agree to 0.02 K of room air
at every tick in fixed mode (`test_the_engine_room_is_the_routes_room`): the
route feeds the air in steps of 0.25 K, the engine every tick. In aisle mode
with nothing on the UPS they differ by up to 3.3 K, which is the aisle
coupling: the route keeps the cooling units' supply flowing.

The tool drives its own room (rises above the pre-event state, explicit
Euler at 1 s, a semi-infinite wall by Duhamel's integral) with the row heat the engine
reported, tick by tick, and compares the air:

<!-- table:events -->
| On the UPS | Loop | Engine's peak | This file's peak | Engine: 27 °C after | This file: 27 °C after |
|---|---|---|---|---|---|
| none | 0.5 m³ | 38.50 °C | 38.49 °C | 47 s | 47 s |
| fans | 0.5 m³ | 32.11 °C | 32.11 °C | 4.6 min | 4.6 min |
| fans-and-pumps | 0.5 m³ | 23.84 °C | 23.84 °C | never | never |
| fans-and-pumps | 0.12 m³ | 26.90 °C | 26.90 °C | never | never |
| fans-and-pumps | 0.11 m³ | 27.14 °C | 27.14 °C | 12.2 min | 12.2 min |
<!-- /table -->

## 11. The lab: ride out the restart

`ride-out-the-restart` (difficulty 3). Twenty Balanced servers under HPC,
the default room, the chiller off from 120 s to 720 s. The start puts the
fans on the UPS with 0.5 m³ of loop water and peaks at 32.1 °C: water behind
stopped pumps is no buffer, and 5 m³ gives the same 32.1 °C. Fans and pumps
on the UPS pass, and the objective (least loop water, par 0.12 m³, worst
0.5 m³) asks for the smallest loop: 0.12 m³ peaks at 26.90 °C, 0.11 m³ at
27.14 °C. The engine's answer is the route's `min_loop_m3` (0.12 m³).

Every constraint is measured from the trace or the scenario: the longest
unbroken outage (≥ 600 s, starting by 180 s), the row's least heat from the
stop to the end (≥ 14 kW), the row (≥ 20), the room's volume, envelope area
and kind, the coil water, the supply temperature, no throttling and a valid
build. The least heat matters: 90 % load while the cooling is off averages
472 W-TDP, over the work floor, and holds 26.55 °C on 0.1 m³, less than the
par. Fifteen gaming attempts are pinned as failing, that one included.
