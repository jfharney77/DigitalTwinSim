# DellPowerEdgeR760Thermal — interactive power & thermal simulator

The R760's **second twin**: same machine as `DellPowerEdgeR760/`, the other
question. That twin shows what happens when the server turns on; this one
shows what happens while it runs — an interactive, simplified physics model
of the causal chain **configuration → load → power → heat → fan response →
feedback**. Built from the spec at
`DellPowerEdgeR760/r760-interactive-simulator-spec.md` (with the repo
adaptations recorded in its §11).

Not CFD and not a telemetry-fed digital twin: a "flight simulator" for
understanding the platform, where correct *relationships and orders of
magnitude* matter more than exact numbers. Every model constant lives in
`backend/app/constants.py` with units and a `source` field; estimates are
flagged and surfaced in the UI, per the repo's no-invented-specs rule.

The architectural twist versus the fixed-trace twins: `POST /api/simulate`
takes a **Scenario** — server configuration, workload dials, environment,
and a list of timed events (kill fan 3 at t=180, raise the inlet to 40 °C)
— and the pure engine returns the whole deterministic trace, which the
frontend animates at ×1/×10/×60. This is the `DellAlienware/` twin's
scenario→trace pattern generalized; interactive mid-run actions become
events at the current cursor, so the engine stays pure and reproducible.

```
backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ThermalChassisView,BuildPanel,
           Instruments,StripCharts,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8030 background, frontend :5203
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8030`. `POST /api/simulate` runs
  a scenario; `GET /api/simulate` runs the default one (for zero-click
  first paint and the CustomerSetup chip enrichment, which expects a GET).
  `POST /api/airfield` takes the same scenario and returns the illustrative
  air temperature field drawn under the map (DCI-010); its model, its tested
  identities and its limits are in [`MODEL.md`](MODEL.md). It never feeds
  back into the engine, and `/api/simulate` is unchanged by it.

Key invariants (enforced in `backend/tests/` — the spec's §9 acceptance
criteria as pytest, plus the house-style conservation identities):

- **Power balance, every tick** — CPU + GPU + DIMM + drives + I/O +
  platform + fans equals total DC exactly, and wall AC = DC ÷ efficiency
  at the load point. The fan-feedback loop is an asserted fact.
- **Heat balance at steady state** — exhaust ΔT = DC ÷ (ṁ·cp), the
  IR7000 twin's identity from inside one server.
- **Acceptance §9.1–9.3** — modest config idles at 90–140 W wall with
  fans at the floor; the max config peaks in the 1.2–1.9 kW band and
  holds below throttle at 22 °C; raising inlet to 40 °C at full load
  produces fan ramp, then higher wall power, then throttling — in that
  order, with lag.
- **Protective behaviors** — throttling clamps power in steps and is
  logged; sustained overtemp or hot inlet powers the server off; a killed
  fan makes the survivors ramp; a killed PSU in 1+1 shifts the survivor's
  efficiency point, in 1+0 it is lights-out; sustained overcurrent trips.
- **Constants honesty** — every constant carries a source; the
  estimate-flag and the source text must agree.
- **Validation rules** (spec §6) — heatsink (Dell rates the standard
  heatsink to 165 W; above that the high-performance one is required) and
  Gold-fan requirements (Dell allows GPU builds only on HPR Gold fans)
  error, ambient/altitude/PSU-oversubscription warn; presets must pass
  their own hard rules.
- **Engine ↔ anatomy contract** — the engine's `regionTemps` keys equal
  the chassis map's region ids (geometry reused from the R760 power-on
  twin, temperature-painted on a fixed 20–110 °C scale).

Teaching layer: Explain mode renders each key readout's governing equation
with live values substituted; nine guided scenarios (idle-to-full, the
fan-power feedback loop, kill-a-fan, the 350 W problem, the recirculation
death spiral, the starved aisle, the PSU sweet spot, PSU hot spare, altitude) set the scenario and narrate
what to watch, each ending in a question the simulator can answer. The
Explain and scenario prose is authored at reading levels 1/3/5.

Cross-references: `DellPowerEdgeR760/` (the same chassis's bring-up — and
the floorplan this twin repaints), `DellIR7000/` (this server's heat, seen
from the facility side), `DellAlienware/` (the scenario→trace and
energy-identity precedents), `GPU/` (the roofline behind the AI-training
preset), `DellIDRAC/` (the controller whose policies the fan loop and
protective behaviors model).

## PSU hot spare (DCI-065)

A 1+1 pair normally shares the load, which halves the load on each supply.
At light load that is the less efficient point: 400 W DC on two 1400 W
supplies is 14.3% each and 91.7%, 436.1 W at the wall; one supply at 28.6%
is 94.6%, 423.0 W. Hot spare (`psuMode: "hot-spare"`, off by default) puts
one supply to sleep and lets the other carry everything.

- **Opt-in, and shared mode is untouched.** A build that leaves `psuMode`,
  `primaryPsu` and `psuSleepW` at their defaults serializes without them, and
  its trace is plain `SimState`. Every pre-existing answer of `/api/simulate`,
  `/api/airfield` and `/api/presets/configs` kept its golden digest. A
  hot-spare build's ticks are `SpareSimState`: the same fields plus
  `spareAwake`, `psuLoadsPct` and `psuStatus` (`[PSU 1, PSU 2]`).
- **State machine.** Asleep, the active supply carries the whole DC load;
  the spare wakes when that passes 50% of one rating. Awake, each carries
  half; one sleeps again when each falls below 20%, which is 40% of one
  rating in total. Between 40% and 50% (560 to 700 W for 1400 W supplies)
  the state depends on which way the load came from. Each wake and sleep is
  logged. `ac = dc / η + sleep draw` every tick; DC, temperatures and fans do
  not depend on the mode.
- **Failure.** `kill-psu` under hot spare fails the active (primary) supply
  unless the event's `index` (0 or 1) names one; the sleeper wakes in the same
  tick and nothing goes dark. The overcurrent trip budget is one supply, as
  in any 1+1 build.
- **Seen in the UI.** Each supply on the map carries its own load bar; a
  sleeping one is drawn dark and dashed with "asleep (hot spare)". The build
  panel has the mode, the primary supply and the sleeping supply's draw; the
  instruments show the state and the wall watts saved against sharing. In
  shared mode the engine's `kill-psu` names no supply, and the map shows PSU 2
  as the failed one: a drawing convention, not an engine fact.
- **Guided scenario `hot-spare`** steps the load 20% → 90% → 100% → 90% → 20%:
  about 618 W DC twice, asleep on the way up (645.9 W wall) and awake on the
  way down (655.9 W).
- **Lab `share-or-spare`** (the fourth lab, difficulty 2): a quiet run with
  one busy spell. 1400 W supplies never wake the spare; 1100 W supplies wake
  and sleep it and save about 4.8 W on average against sharing with a 3 W
  sleeper. Its margin criterion reports the lightest load minus the load at
  which the chosen sleep draw cancels the saving.

**Sourced / estimate split.**

| Figure | Value | Basis |
|---|---|---|
| Wake threshold | load on the active PSU above 50% of its rated power | Dell R760 Installation and Service Manual, "Hot spare feature", default PSU settings; read 2026-12-09 |
| Sleep threshold | load on the active PSU below 20% of its rated power | same page |
| Reading "active PSU" as each of the two awake supplies, so sleep is at 40% of one rating in total | — | this model's reading of Dell's sentence |
| Sleeping supply's own draw | 0 W default, 0–20 W in the build panel | estimate: neither the manual page nor Dell KB 000202926 gives a figure. 0 is a placeholder |
| The 3 W floor in the lab | 3 W | the lab's assumption, not a Dell figure |
| Efficiency curve | 80 PLUS Titanium minimums for every size | the existing labelled simplification; Dell's 800/1400/2400 W supplies are Platinum, which shifts the watts and not the lesson |
| Whether hot spare is on by default | not modelled as a claim | the manual page does not say; the twin's default is shared |

With this curve the break-even loads for 1400 W supplies are 115 W DC for a
3 W sleeper, 152 W for 5 W and 236 W for 10 W; a 20 W sleeper never pays
below the wake load. Tests: `backend/tests/test_hot_spare.py`,
`backend/tests/test_frontend_fixture.py`, `frontend/test/hotSpare.test.ts`.

## The power cap (TI-104)

A cap on wall watts (`Scenario.powerCapW`, or a `set-power-cap` event; absent
by default, and then every answer is what it was). While the wall is over the
cap a clamp on **processor and GPU power only** steps down, never below their
idle draw. Fans, drives and memory are never clamped, so the fans are paid
first: at one cap, a warm aisle leaves the processors less. If the parts are
already at idle and the wall is still over, the log says the cap cannot be met
and by how much.

- **Guided scenario `capped-in-july`** (Max CPU, HPC, cap 1,200 W, inlet
  22 to 35 °C at t=300): processors 679 W to 595 W, fans 56 W to 150 W, wall
  about 1,166 W and 1,176 W. Uncapped, the same run ends at 700 W of CPU and
  1,286 W at the wall.
- **UI.** A checkbox and slider in the Environment panel, a dashed cap line on
  the wall-power chart, a bar of what the cap is spent on, and an Explain card.
- **Labs** count the watts the cap takes as work not delivered.
- How it works, what Dell says and what is assumed: [`MODEL.md`](MODEL.md).

Read for it: Dell's iDRAC9 User's Guide, version 3.00.00.00, on a third-party
mirror (https://www.forescout.com/wp-content/uploads/2019/02/iDRAC9-user-guide.pdf), and KB 000202926 (https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings). Neither says what is throttled, how
fast, or whether fans are touched.

## Where recirculation comes from (DCI-078)

The Recirculation control has a second setting, **from a contained aisle**
(`recirculationMode: "aisle"`, off by default). The server then stands for a
row of identical servers in one contained cold aisle, and recirculation is
no longer a dial: `twinkit/aisle.py` solves the aisle pressure from the
cooling units' supply, the servers' fan curve and the containment's gaps,
and the inlet, the recirculation and the server's actual airflow follow
from it. Inlet becomes the supply temperature; the controls add the row's
size, the supply (as a percentage of what the row's fans move flat out in
free air) and the gaps' area. The instruments show the aisle pressure,
recirculation and what leaks, with a "not CFD" note beside them.

- **Opt-in.** A fixed-mode run is byte-identical: the four settings are left
  out of the request while all are default, and the trace stays `SimState`.
- **Guided scenario `starved-aisle`**: supply 60% → 42% at t=300 with leaky
  containment. Recirculation is 20% at the old fan speed and 34% once the
  fans have answered (55% → 73% rpm, 15 W → 34 W per server). Sealing the
  gaps at t=600 cuts recirculation to 14% but pins the fans at 100% against
  a −111 Pa aisle; restoring the supply at t=900 drops them to the floor.
- **Lab `seal-or-supply`** (difficulty 2): hold the inlet at or below 27 °C
  with the least fan power, supply capped at 60% and gaps no smaller than
  0.01 m². Sealing alone pins the fans; the reference feeds and seals
  (about 2 W mean fan power).
- Derivation, proofs and the recomputed worked table: [`spec_aisle.md`](spec_aisle.md).
  How the engine couples it, the tests, and the sourced/estimate split:
  [`MODEL.md`](MODEL.md). Tests: `backend/tests/test_aisle_mode.py`,
  `twinkit/tests/test_aisle.py`, `frontend/test/aisle.test.ts`.

## Why the fans hunt (DCI-098)

The fan law every earlier trace used, `rpm += fan_kp × error` each second,
was called proportional. It adds to the last speed, so it is an integral
controller, and around the CPU's 20 s thermal mass its ringing decays by
√(1 − 1/20) = 0.975 per second whatever `fan_kp` is: about 152 s to settle
after any disturbance, for every gain that rings. The derivation, the
margins and the scheduling rule are in
[`docs/spec_fan_loop.md`](../docs/spec_fan_loop.md); the shared code is
`twinkit/fancontrol.py`.

- **Opt-in.** `ServerConfig.fan_controller` is `"integral"` (default),
  `"pi"` (a PI whose gain is scheduled on the plant) or `"pi-fixed"` (one
  fixed gain, no plant model). `sensor_lag_s` and `fan_lag_s` (default 0)
  add first-order lags. While all three are default they are left out of
  the request and the trace is byte-identical. The build panel has a
  selector and two lag sliders.
- **The PI.** Velocity form, `u += Kc·(e − e_prev) + Kc·(DT/τ)·e`, clamped
  each tick so it cannot wind up. `Kc = λ / ĝ` with λ = 2, where ĝ is the
  engine's own `∂T_ss/∂rpm` read where the loop will settle. Unlike the
  spec, ĝ is not read at the current speed: that made the 350 W problem
  throttle for 79 s instead of 18 s (see the spec page, section 4).
- **Guided scenario `fans-hunt`**: `kill-a-fan`'s run, with a comparison
  panel from `POST /api/fanloop` that draws fan speed under all three laws
  and lists reversals (44 → 2), fan energy (13.77 → 12.86 kJ), peak CPU and
  throttling, the predicted ring (19.5 s period, 152 s envelope, from ĝ =
  0.67 K per point at 67.1% on five fans; the trace rings at 19.5 s) and the
  phase margins with and without an illustrative 2 s sensor and 3 s fan lag
  (integral −55°, PIs above 60°). Explain mode has a `fan-loop` card.
- **All of it is a model.** Every PI constant (λ, the gain clamps, the
  fixed gain, the difference step) and both lag values are estimates.
  iDRAC's real fan control uses tables, PID settings, per-sensor offsets
  and slew limits that Dell does not publish; nothing here describes it.
- Tests: `backend/tests/test_fan_loop.py`, `twinkit/tests/test_fancontrol.py`,
  `frontend/test/fanLoop.test.ts`.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.

## When the cooling stops (DCI-283)

The guided scenario `cooling-stops` and `POST /api/ridethrough` answer what
an air-cooled room's operator asks after a power blip: how long until the
inlets cross a line, and what has to be on the UPS to cover a chiller
restart. A scenario may carry `environment.room` (volume, envelope, coil and
loop water, what is on the UPS, when the cooling stops and restarts); without
a `cooling-stop` event the engine ignores it and simulates exactly as it does
without one.

**Engine events (opt-in).** A run with a `cooling-stop` event (`index` 0, 1
or 2: nothing, the cooling units' fans, or fans and pumps on the UPS; absent
reads `room.on_ups`) and optionally a `cooling-start` ticks the same room
inside the engine. Every tick then carries `roomAirC`, `metalC`,
`coilWaterC`, `loopWaterC`, `cooling`, `coolingOnUps` and `rideThroughS`
(`RoomSimState` and its seven combinations; never on `SimState`). From the
stop the room's air is the inlet. In aisle mode the cooling units' fans
stopping also stops the supply (`aisle_point_no_supply`): the row pulls all
its air through the containment's gaps, at the default 0.03 m² 23.5 % of its
free-air flow at any fan speed, so its fans go flat out and it throttles for
608 of the lab run's 1,500 s, where the same outage in fixed mode throttles
nothing. The engine's room matches the route's coupled run to
0.05 K of air. The `ride-out-the-restart` lab (difficulty 3) grades it:
fans only peaks at 32.1 °C whatever the loop (water behind stopped pumps is
no buffer); fans and pumps with 0.12 m³ peaks at 26.90 °C and passes, 0.11
m³ reaches 27.14 °C. While a run has a `cooling-stop`, the environment
settings show what is on the UPS and the loop's water; the ride-through
panel stays with the guided scenario, because it shows the outcome of every
choice before a run.

The room is five lumps (`twinkit/roomthermal.py`): air, server and rack
metal, the water in the coils (coupled only while the cooling units' fans
run), the water in the rest of the loop (only while the pumps run) and a
conducting envelope. The row's heat is the engine's own wall watts times
`row_servers`. The route runs it for nothing, fans, and fans and pumps on
the UPS, feeds the room's air back to the engine as `set-inlet` events until
the two agree, and serves the times to 27, 32, 35 and 55 °C, the servers'
response, a one-at-a-time sensitivity sweep and the smallest loop that
holds 27 °C through the restart.

Balanced build under HPC, twenty servers (14.3 kW), 72 m³, cooling off for
ten minutes:

| On the UPS | 27 °C | 35 °C | Peak | 35 °C with no restart |
|---|---|---|---|---|
| nothing | 48 s | 6.4 min | 38.5 °C | 6.8 min |
| cooling-unit fans | 4.6 min | not reached | 32.1 °C | 14.2 min |
| fans and pumps (0.5 m³ loop) | not reached | not reached | 23.8 °C | 75.8 min |

Invariants (`backend/tests/test_ridethrough.py`,
`twinkit/tests/test_roomthermal.py`):

- an environment with no room serializes as before, and the engine's trace
  for a scenario with a room equals the trace without it;
- the explicit step matches the exact modal solution within 1 % at every
  line, and an independent integration (`tools/room_ridethrough_tables.py`:
  rises instead of absolute temperatures, Runge-Kutta, a semi-infinite wall
  by Duhamel's integral) matches both within 1 %;
- energy is conserved when nothing leaves the room; the pre-event state is
  a fixed point while the chiller removes the load;
- each thing added to the UPS lengthens every time;
- the room and the engine agree to 0.05 K when the passes stop;
- (`backend/tests/test_room_events.py`) only a `cooling-stop` puts the room
  in the trace; the engine's room is the route's room within 0.05 K in every
  variant; energy balances; with the cooling units' fans stopped the aisle's
  point solves `twinkit.aisle`'s own residual and the row breathes the
  room's air; the lab's start fails only on the inlet, 0.12 m³
  passes and 0.11 m³ fails only on the inlet, the route's `min_loop_m3`.

Sourced, estimated, not modelled:

| | |
|---|---|
| Sourced | Nothing new was read for this block. The 27 and 35 °C lines are the twin's existing ASHRAE constants; the 32 °C A1 line is quoted, not re-read. |
| Estimates | Every room figure (`backend/app/room_constants.py`): volume, surface, film coefficient, metal per server, rack steel, metal-to-air coupling, coil and loop water, both water approaches, chiller capacity and ramp, concrete and plasterboard properties. The panel shows the range one moved estimate gives. |
| Not modelled | Hot and cold sides of the room (one mixed air node, so fans-off times are an upper bound), a containment door opening, water transport delay, humidity. With the cooling units' fans stopped in aisle mode no air is taken to come back through the stopped units (estimate: dampers shut), the starved end of the range; `POST /api/ridethrough` keeps the aisle's supply flowing. The water sits a fixed 12 K and 17 K under the supply, so a supply under 17 °C puts the loop below 0 °C; a loop of 0 m³ gives the restarted chiller nothing to act on. |

Derivation, the three routes to each number and the deviations from the
catalog spec (its water rows are a one-lump limit; this model gives 75.8
minutes where it prints 51, and 0.12 m³ where it prints 0.26):
`spec_room_ride_through.md`.

## Air density (DCI-320)

`Environment.airModel: "ideal-gas"` (the checkbox under Altitude) takes the
fans' air density from the site's standard pressure and the temperature the
server breathes, recirculation included (`twinkit.air.density`). The default,
`"constant"`, is 1.2 kg/m³ less 9% per 1,000 m at every inlet, and nothing
served by default moves. At a 35 °C inlet the constant's exhaust rise is 4.5%
low at sea level and 9.2% low at 2,500 m. The heat a room's own air stores
(the ride-through) stays on the constant.

The standard atmosphere's pressure formula (https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html) and
the gas constant of dry air (https://en.wikipedia.org/wiki/Density_of_air) are as
`twinkit/air.py` read them on 2026-12-19.
