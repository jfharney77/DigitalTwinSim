# DellPowerEdgeXR9700 — sealed outdoor server digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge XR9700**: a 15-litre, fully enclosed, IP66, closed-loop
liquid-cooled server that mounts on a pole, rooftop or wall at the cell site
and runs Cloud RAN / Open RAN and edge AI on an Intel Xeon 6 SoC with vRAN
Boost. Dell rates it from -40 to 46 °C and quotes up to 15 5G sectors per
server, depending on configuration. Dell announced it on February 25, 2026
and said it would be globally available in the second half of 2026. **This
twin could not confirm that it has shipped** (searched November 6, 2026: no
product page, spec sheet or shipping report found), so the copy says
"announced, shipment not confirmed" everywhere and the twin models the
announced design.

The one idea: **the box is sealed.** No outside air ever passes over the
electronics, so dust, rain and salt never get in. A closed coolant loop
carries every watt from a cold plate inside the enclosure to a heat
exchanger on its outer face. The hero counter is
`outsideAirThroughEnclosureCfm`, which exists to be 0, with the heat
identity `shellWatts == insideWatts` holding exactly whenever the pump runs.
The honest cost: with no cold aisle, the only heat sink is the weather, so
the hottest rated afternoon is the step with the least margin, and it is
the longest stage in the trace.

```
backend/   app/{models,anatomy,engine,coldstart,ridethrough,pumpstop,weather,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level,staircase}.ts, App.tsx, components/{BoxView,AnatomyPage,
           CatalogPage,UseCasePage,WeatherPanel,ColdStartPanel,PumpStopPanel,TemperatureStaircase,PowerOnControls,PowerOnCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8064 background, frontend :5237
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8064` (override with
  `API_TARGET=...`). Trace endpoint is `GET /api/poweron` returning
  `PowerOnResponse`. Pages: `/` (the trace), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` and
  `#step=N` deep links.

Phases: `off → standby → preheat → boot → onair → load → hotday → evening`.
The first five are one cold morning at -40 °C; the trace then skips ahead to
a mild working day, the hottest rated afternoon, and that evening
(`elapsedSeconds` jumps by months, and the copy says so). Fields on every
`PowerOnState`: `ambientC`, `sunOnShell`, `insideWatts`, `shellWatts`,
`warmingWatts`, `ventedWatts` (0), `outsideAirThroughEnclosureCfm` (0),
`heaterWatts`, `pumpPercent`, `coolantC`, `siliconC`, `headroomC`,
`sectorsOnAir` (0 or 15).

Key invariants (enforced in `backend/tests/`):

- **No outside air ever passes through the enclosure** —
  `outsideAirThroughEnclosureCfm == 0` and `ventedWatts == 0` on every step,
  across a trace that spans the whole rated range (-40 and 46 °C both
  appear).
- **The zero is computed, not asserted** — `heat_ledger()` routes each
  component's heat by where the map draws it. A heat source inside the
  enclosure goes to the shell (or to warming with the pump off); a load the
  map does not place inside the enclosure is vented and shows up as
  airflow. The test checks both halves.
- **The ledger closes exactly** — `insideWatts == shellWatts + warmingWatts
  + ventedWatts` on every step, and `shellWatts == insideWatts` whenever
  the pump runs. With the pump off nothing reaches the exchanger.
- **The host does not start cold** — the SoC is dark until the board
  reaches the start threshold; the heater runs only in `preheat`; heater
  and pump are never on together; the preheat's duration is heat capacity ×
  rise ÷ power, recomputed in the test. That duration is the
  **lossless floor** (1,075 s): it takes no leak from the warmed mass to the
  shell. See the section on the cold start below.
- **The loop runs whenever the host draws power** — plate, pump, exchanger
  and outside air are lit on every step where the SoC is.
- **The hot afternoon is the honest cost** — `hotday` holds the unique max
  `cycleCost` and the unique minimum `headroomC` of any powered step (still
  ≥ 0), with the pump at 100% and all 15 sectors on air.
- **The hot-day limit is real** — `max_ambient_c()` for full load in sun
  is the hottest design day whose worst quarter-hour stays within the limit
  (about 52.9 °C for the default box), one degree past it exceeds the
  silicon limit, and shade or a lighter load raises it.
- **The shell balance closes** — convection plus radiation equals the
  electrical load plus absorbed sunlight to 0.01 W at every quarter-hour of
  every paint, orientation and wind (`tests/test_weather.py`).
- **The margin comes back with the weather alone** — `evening` has the same
  load and pump speed as `hotday` and far more headroom.
- **The pump is the thermostat** — slowest in the cold, faster on a mild
  day, flat out in the heat; the coolant exceeds its target only when the
  pump is already at 100%.
- **Geometry carries the lesson** — no fan, vent or filter kind exists;
  every heat source lies strictly inside the enclosure; the outside air
  never touches the enclosure; the exchanger is the only region between
  them and spans the enclosure's full height; every hot part touches the
  cold plate; plate, pump and exchanger form one line out; besides the
  exchanger only the sealed cable entries touch the wall.
- **The tour's signature step `sealed-against-the-weather`** pins the trace
  step labelled "A working day: every watt leaves through the sealed
  shell"; the beat after it pins the longest stage.

## The cold start with a leak (TI-037)

`GET /api/coldstart?leak=&ambient=&heater=` (`app/coldstart.py`, panel under
the trace, `#scenario=coldstart`) treats the warmed mass as one node leaking
to the shell through `G` W/K: `C dT/dt = P - G (T - T_air)`. With C = 3600
J/K, P = 134 W and a 40 K rise the preheat is 1,075 s at G = 0, 1,636 s at 2,
2,711 s at 3, and never ends at 3.35 W/K (P/rise) or more. The trace keeps
G = 0. Dell publishes no heater power, warmed mass or internal resistance, so
C, P and G are estimates (3600 J/K is about 4 kg of aluminium; a trade report
puts the whole box at about 18 kg and names an "intelligent heater module").
Dell rates the box to -40 °C, so the real leak is small enough. One node
ignores the board warming faster than the plate and coolant.

## The sunlit afternoon (DCI-188)

The hot step used to add a flat 8 K for the sun. It now solves a two-node
energy balance on the shell for a clear-sky design day (`app/weather.py`)
and reports the worst quarter-hour: **headroom moved from 2.3 K to 7.1 K**
for a mid-gray box with its broad faces east and west in a 1 m/s breeze. No
other step's numbers moved; the evening and every shaded step still use the
0.05 K/W resistance the balance is calibrated to. In still air the same box
is over the model's limit, and a dark one holds only up to a 39.5 °C design
day, below Dell's 46 °C rating.

`GET /api/weather?paint=white|gray|dark&orientation=ew|ns&wind=calm|breeze|windy`
replays the hot step; the panel is under the trace (`#scenario=weather`).
Equations, calibration, tables and where they differ from DCI-188:
[`spec_shell_balance.md`](spec_shell_balance.md). Every figure is a
clear-sky estimate from textbook approximations and illustrative
dimensions; only the 46 °C rating is Dell's.

Sources for the formulas:

- Meinel clear-sky beam formula: https://en.wikipedia.org/wiki/Air_mass_%28solar_energy%29
- Swinbank sky temperature and McAdams wind coefficient (search summary of
  two papers that use both, not opened):
  https://arxiv.org/pdf/1312.1295 and
  https://jestec.taylors.edu.my/Vol%2018%20Issue%206%20December%202023/18_6_24.pdf
- ASHRAE hourly profile, as EnergyPlus hard-codes it:
  https://raw.githubusercontent.com/NREL/EnergyPlus/develop/src/EnergyPlus/WeatherManager.cc

## The temperature staircase (DCI-236)

Beside the map on the trace page, the engine's chain of temperatures is drawn
as steps on one axis shared by every step of the trace: outside air, the sun's
rise, the loop, the cold plate, and the margin up to the dashed limit.
`PowerOnState` gained `sinkC` (outside air plus the sun's rise) and `limitC`.
The sun's rise is the sunlit shell's temperature less what the same shell
would reach unlit, at the same load, air and wind: **3.2 K** on the hot
afternoon, where the loop takes 19.5 K, the plate 19.2 K and 7.1 K is left. On
the cold morning the loop step is 85 K because the control slows the pump to
10% (boot) and 16% (on air) to hold the coolant at 45 °C. With the pump off
the board, plate and coolant are one lump and draw as one block.

- The four rises sum to `siliconC - ambientC`, and the margin is
  `limitC - siliconC`, on every pump-on step and every weather replay
  (`tests/test_staircase.py`, `frontend/src/staircase.test.ts`).
- No temperature is typed in TypeScript; the frontend tests read
  `src/fixtures/staircase.json`, which the backend suite keeps equal to the
  trace.
- On the hot step the staircase follows the weather panel, including the
  replays that run over the limit.

Only the -40 and 46 °C outside temperatures are Dell's. Every other height is
this twin's estimate.

## Seconds to the limit when the pump stops (DCI-240)

There is no fan to fall back on, so a stopped loop is a clock.
`app/ridethrough.py` solves two nodes with no flow: the coolant warms at
`P / C` and the silicon follows through the plate with a 12 s lag. `C` is
bracketed, 400 J/K (only the plate) to 3,600 J/K (the cold-start mass), and
every time is a pair. `pumpStopSeconds` carries it on each pump-on step.

| Step | Margin | Load | Throttle only | Cut to 110 W at once |
|---|---|---|---|---|
| hotday | 7.1 K | 390 W | 16 to 78 s | 38 to 254 s |
| evening | 26.3 K | 390 W | 39 to 255 s | 68 to 520 s |
| load | 30.8 K | 385 W | 44 to 300 s | 77 to 594 s |

DCI-240 quotes 8 to 33 s for the hot afternoon; that used the 2.3 K margin
from before DCI-188, and the tests still reproduce it.

`GET /api/pumpstop?phase=load|hotday|evening` (`app/pumpstop.py`, panel under
the trace, `#scenario=pump-stop`) runs two minutes second by second, with only
the throttle acting and with the controller cutting the processor to its boot
level at 5 s. Invariants (`tests/test_ridethrough.py`): the silicon never
passes 95 °C, sectors and processor watts only fall, and each run reaches the
limit when the closed form says. The throttle only buys time: at the 400 J/K
end the coolant itself reaches the limit at 36 s on the hot afternoon and the
box switches off.

- Assumptions: 150 J/K for the processor and plate base, 400 J/K for the plate
  alone, the 3,600 J/K estimate, the 5 s shed, the throttle and switch-off
  rules, and sectors in proportion to processor watts between the trace's boot
  level (110 W, none) and on-air level (170 W, all 15).
- Left out: heat reaching the shell through still coolant, which would
  lengthen the mild-day times, and the heat the silicon itself keeps.
- Dell publishes nothing about the pump's redundancy or failure behaviour.

What is sourced and what is not:

- Sourced (Dell's statements, as reported by the opened sources below):
  announced February 25, 2026; global availability stated for 2H 2026;
  closed-loop liquid-cooled, fully enclosed; 15-litre chassis; IP66;
  GR-3108 Class 4; -40 to 46 °C; Intel Xeon 6 SoC with vRAN Boost and AMX;
  up to 15 5G sectors per server; iDRAC with zero-touch provisioning; runs
  the Cloud RAN software validated on the XR8720t; pole, rooftop and
  building-exterior mounting ("zero-footprint").
- Sourced from one trade report (The Mobile Network): about 18 kg; an
  "intelligent heater module" alongside the loop; the rating described as
  including solar loading; a 10-year support window.
- The twin's reading, labelled as such in the copy: the cold-start sequence
  (iDRAC wakes alone, gates the host on temperature, heater with the pump
  off, then boot); the 0 °C start threshold; the pump acting as a
  thermostat; one cold plate serving every part; load shedding as the only
  lever above the rating.
- Not published in anything this twin opened, so not invented: the outer
  exchanger's design (including whether its outer side has its own air
  movers — the twin's claim is only that no outside air enters the
  enclosure), the pump and coolant, power input and draw, memory and drive
  configuration, port counts and speeds, core counts, software vendors,
  behaviour above 46 °C, any customer deployment.
- Illustrative: every wattage, temperature, thermal resistance, pump
  percentage and timing in the trace. The shaded resistance (0.05 K/W), the
  shell's dimensions, its paint and the design day are choices of this
  model; none is Dell data. All three use cases are representative.

Sources opened:

- StorageReview — https://www.storagereview.com/news/poweredge-xr9700-closed-loop-liquid-cooling-meets-outdoor-edge-compute
- Fierce Network — https://www.fierce-network.com/broadband/dell-debuts-ruggedized-outdoor-server-cloud-ran-and-edge-ai
- The Mobile Network — https://the-mobile-network.com/?p=24539
- ITdaily — https://itdaily.com/news/datacenter/dell-poweredge-xr9700-outdoor/

Leads not opened (unverified; none is cited in the app):

- Dell's press release on Business Wire (HTTP 403 to the fetcher) —
  https://www.businesswire.com/news/home/20260225863901/en
- Dell investor-relations copy of the release (HTTP 404) —
  https://investors.delltechnologies.com/node/19171
- TechFinitive, "one of the most impressive things I saw at MWC 2026"
  (HTTP 403) — https://www.techfinitive.com/reviews/dell-poweredge-xr9700-one-of-the-most-impressive-things-i-saw-at-mwc-2026/
- Data Centre Magazine (HTTP 403) —
  https://datacentremagazine.com/news/dell-poweredge-xr9700-conquers-harsh-edge-environments
- abit.ee, a secondary report said to give XR8720t-matching internals
  (DDR5 slots, M.2 drives, 2× 100 GbE + 8× 10/25 GbE); seen only as a
  search summary, not used.
- No Dell product page or spec sheet for the XR9700 was found.

Cross-references: `PhysicsXR/` (the air-cooled XR8000/XR4000, whose map
starts with a dust filter this box deletes), `DellPowerEdgeXE8812/` (the
fanless liquid rack this twin was templated on: every watt in liquid, with
facility water as the sink where this box has only the weather),
`DellTelecomBlocks/initial_spec.md` (Dell's telecom stacks),
`DellIDRAC/` (the controller that wakes first), `DellNativeEdge/`
(zero-touch onboarding of a fleet).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
