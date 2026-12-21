# DellIR7000 — liquid-cooling digital twin (eleventh component)

A digital twin of the **Dell Integrated Rack 7000 (IR7000)** and the
**PowerCool** liquid-cooling family that makes extreme density survivable:
an Open Compute ORv3 rack rated 33–264 kW today (roadmap to 480 kW), with
an in-rack coolant distribution unit (CDU), vertical manifolds, cold plates
on the payload, and an enclosed rear-door heat exchanger (eRDHx).

The repo's first **thermal** twin — nothing here boots. Same architecture as
the other twins: a pure-engine FastAPI `backend/`, a React/Vite `frontend/`
in the Dell clean-design skin, and `scripts/` to run both.

## What it shows

- **Thermal bring-up** (`/`) — commissioning a liquid-cooled rack: fill and
  degas, start pumps, per-branch leak and flow verification, rear door
  online, then IT load arrives and ramps to 264 kW. The signature invariant
  is **heat balance**: liquid + air heat removal equals the IT load exactly,
  on every step.
- **Inside the loop** (`/#anatomy`) — the rack drawn as a cooling loop: CDU,
  supply/return manifolds, four generic IT bays, rear-door heat exchanger,
  facility water, and the leak/flow instrumentation.
- **Components & options** (`/#components`) — rack platform (IR7000/IR5000),
  CDUs, rear-door options, cold plates, manifolds and quick disconnects,
  instrumentation, power, facility integration, payload, management.
- **Use cases** (`/#usecases`) — cooling a GB200 NVL72 row, retrofitting
  density into a legacy air-cooled building, and max-density HPC with heat
  reuse.

## When a branch leaks

`#scenario=branch-leak` (`GET /api/thermal?scenario=branch-leak&order=power-first|valve-first`,
`backend/app/scenarios.py`): a rope sensor under bay 3 gets wet at 264 kW.

| | power first | valves first |
|---|---|---|
| bay 3 plates | cool from 55 to 40.1 °C | 80 °C, trays trip after 10.8 s |
| coolant lost | 0.79 L | 0.54 L |
| after | 198 kW, 296 L/min | 198 kW, 296 L/min |

`liquidWatts + airWatts + storedWatts == itLoadWatts` on every step; stored heat is
negative while warm plates give it back.

**Estimates, none sourced:** plate heat capacity 26 kJ/K per bay, 25 K margin, 55 °C
running and 40 °C unheated temperature, 0.5 L/min leak, 60 s to detect, 5 s to act,
30 s cool-down, and a CDU that holds the other branches' flow. Flashing and two-phase
behaviour are not modelled.

**Sequencing on real hardware** (read 2026-12-12). [TechTarget](https://www.techtarget.com/searchdatacenter/news/366643254/Dell-AI-Factory-gets-rack-scale-infrastructure-refresh)
quotes Dell saying the rack controller isolates faulty components and shuts down
impacted nodes. A [Dell spec sheet](https://www.delltechnologies.com/asset/ja-jp/products/servers/technical-support/smart-cooling-spec-sheet.pdf),
seen only as a search excerpt, says iDRAC can be set to power a server down on a leak.
Nothing read gives the order of power and valves, so both orders are the twin's
comparison.

## When the load steps

`#loadstep` (`GET /api/transient?strategy=&telemetryDelay=&case=`, `GET /api/loadstep`,
`backend/app/transient.py`, DCI-248): the load goes from 60 to 264 kW in one second and
five pump strategies are played through it on a one-lump model of the rack loop. The
derivation, the tuning rule and every table are in [`spec_transient.md`](spec_transient.md).

| | peak rise | above 15 K | within 0.5 K of 10 K after |
|---|---|---|---|
| flow held at 90 L/min | heads for 44.23 K | 284.8 s of 290 | never |
| return-temperature PI, tuned at 60 kW | 18.81 K | 19.1 s | 175.4 s |
| return-temperature PI, tuned at 264 kW | 17.22 K | 6.9 s | 30.1 s; rings on a 60 to 75 kW step |
| feedforward from rack power (1 s late) + PI trim | 12.31 K | never | 11.2 s |
| full flow, 395 L/min always | 10.08 K | never | 18.4 s, climbing from 2.29 K |

The four that follow the load run the pumps at about 1/84 of full-flow pump power before
the step, by the cube law; full flow spends all of it.

Invariants (`backend/tests/test_transient.py`): heat in equals heat carried away plus heat
stored over every run; the held-flow run follows its closed form; both PI runs are the same
run until warm coolant reaches the sensor, by which time the rise is at 15 K; the
feedforward overshoot with instant telemetry is under ΔQ·τ_p/C; the peak grows with the
telemetry delay and crosses 15 K between 2 and 5 s; the full-load tuning never settles on
the small step. A second implementation with no shared code, `tools/ir7000_step_tables.py`,
writes the document's tables and the tests compare the two (peaks within 0.01 K, times
within 0.05 s). The same tool, run with the delay rule the DCI-248 spec wrote down,
returns the spec's own peaks (18.34 and 16.70 K); the half kelvin between those and this
table is that rule, not arithmetic.

**From the twin:** the 60 and 264 kW loads and the 90 and 395 L/min flows. **From a
table:** 66.32 W per L/min per K (Dow, through `twinkit/fluids.py`). **Read 2026-12-19:**
the SIMC PI rule and the half rule
([Skogestad 2003](https://folk.ntnu.no/skoge/publications/2003/tuningPID/finalpaper.pdf)),
pump power as the cube of speed
([affinity laws](https://en.wikipedia.org/wiki/Affinity_laws)) and copper's 385 J/(kg·K)
([table of specific heat capacities](https://en.wikipedia.org/wiki/Table_of_specific_heat_capacities)).
**Estimates, none sourced:** 40 L of hot coolant and 55 kg of copper (180.35 kJ/K), 8 L of
pipe to the return sensor, a 2 s pump lag, a 40 to 450 L/min flow range, the 10 K set
point, the 15 K limit, the 1 s ramp and the telemetry delays. Dell publishes no loop
volume, sensor position, pump dynamics or control law for the IR7000, and nothing here
describes Dell's controller. The supply temperature is held fixed and the rack is one
lump; both make the peaks look better than they would be. In six sensitivity runs,
feedback tuned at 60 kW crosses 15 K in all six, tuned at 264 kW in four, and feedforward
in none. The order of the strategies survives the estimates; the exact peaks do not.

## Run

```
./DellIR7000/scripts/start_all.sh   # backend :8009, frontend :5182
./DellIR7000/scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`
Frontend unit tests: `cd frontend && npm test`

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order `off→fill→pump→verify→airdoor→load→balance→steady` never
  regresses.
- **Heat balance**: `liquidWatts + airWatts == itLoadWatts` on every step,
  no tolerance; liquid carries ≥85% whenever there is load.
- **Flow before heat**: coolant flows strictly before the first watt of IT
  load; flow and load are both monotonic through the ramp.
- **Coolant rise** (`tests/test_heat_ledger.py`): `riseK` stays between 9.5
  and 10.5 K on every loaded step and is 0 before the first watt.
- Per-branch leak/flow verification is the single longest stage (max
  `cycleCost`); the four IT bays always light together.

This twin is the other side of the XE9712 twin's cold plate — that twin's
power-on pauses at "liquid before silicon", and this twin's verify phase is
what it waits for. Wattages, flows, and timings are illustrative, anchored
to Dell's OCP-2024 announcement and PowerCool material (see anatomy
`sources`).

## The heat ledger under the map

The thermal page's map carries a strip that draws the heat balance (DCI-246).
One ribbon drops from below the cold plates and one from below the rear door,
and they land side by side on the IT load bar. All three use one scale
(264 kW is 66 map units), so the widths add: 55 + 5, 137 + 13 and 240 + 24 kW.
A mark on the bar shows the 85% the liquid must carry; it carries 91.7, 91.3
and 90.9%. On `pump`, `verify` and `airdoor` the map's flow markers run at
80 L/min and the strip says there is no heat yet.

- `frontend/src/heatRibbons.ts` is the pure geometry, tested by `npm test`
  against steps saved from the engine (`REGEN_FIXTURES=1` on
  `backend/tests/test_heat_ledger.py` rewrites them).
- `riseK` on each step is computed in `backend/app/looprise.py` as heat
  reaching the coolant ÷ (flow × heat capacity), and reads 10.05, 10.05 and
  10.08 K. The watts and flows are illustrative. The heat capacity is the
  sourced table value below, at one illustrative temperature, so this is a
  design-point rise and not a measurement.
- The strip is not drawn on the branch-leak trace, where heat held in the
  plates is a third term, or on the tour and anatomy pages.

## Coolant properties

The coolant's density and specific heat are not typed in this twin. They are
read from the shared table in `twinkit/fluids.py` (`DOWFROST_30V`): Dow's
typical properties for DOWFROST heat transfer fluid at 30 % propylene glycol
by volume (Technical Data Sheet, Form No. 180-01314-1019, page 3, five rows
from 10 to 120 °C; [a distributor's copy of the sheet](https://cdn.shopify.com/s/files/1/0299/3356/8138/files/DOWFROST_Inhibited_Food_Grade_Propylene_Glycol_Heat_Transfer_Fluid_Technical_Data_Sheet.pdf),
opened 2026-12-10). The table is not extrapolated outside 10 to 120 °C.

- Read at 40 °C, a printed row: 1,019.56 kg/m³ and 3.903 kJ/(kg·K), which is
  3.979 kJ per litre per kelvin, or about 66 W per L/min per kelvin. The
  40 °C is illustrative, a mid-loop temperature.
- The coolant is of the PG25 class and this is Dow's 30 % table, the nearest
  one that was opened. No 25 % table was read, so the figures are Dow's
  typical PG30 values standing in for PG25, not a measurement of it.
- This twin's steps carry typed flows, so the table feeds two figures: each
  step's computed `riseK`, and the "about 66 W per L/min for each kelvin" in
  the page copy (`backend/app/pagecopy.py`), which is the same value rounded.
- `python3 tools/fluid_audit.py --check` fails if a density or specific heat
  is typed into a backend again.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
