# DellPowerEdgeR760Thermal — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPowerEdgeR760Thermal — interactive power & thermal simulator (twenty-fifth component)

The R760's **second twin**: same machine as `DellPowerEdgeR760/`, the other question — not what happens when it turns on but what happens while it runs. An interactive, simplified physics model of **configuration → load → power → heat → fan response → feedback**, built from the user-supplied spec at `DellPowerEdgeR760/r760-interactive-simulator-spec.md` (its §11 records the repo adaptations). Explicitly not CFD and not telemetry-fed: correct relationships and orders of magnitude, with every constant in `backend/app/constants.py` carrying units + a `source` field and estimates flagged through to the UI.

```
DellPowerEdgeR760Thermal/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
DellPowerEdgeR760Thermal/frontend/  src/{api,types,level}.ts, App.tsx, components/{ThermalChassisView,BuildPanel,Instruments,StripCharts,LevelControl}.tsx
DellPowerEdgeR760Thermal/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerEdgeR760Thermal/scripts/start_all.sh` (backend :8030 background, frontend :5203 foreground). Stop: `./DellPowerEdgeR760Thermal/scripts/stop_all.sh`.
- Backend tests: `cd DellPowerEdgeR760Thermal/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPowerEdgeR760Thermal/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8030`. **The trace is scenario-driven**: `POST /api/simulate` takes a `Scenario` (config, workload dials, environment, timed events) and returns the deterministic trace — the Alienware twin's pattern generalized; `GET /api/simulate` runs the default scenario (CustomerSetup's chip enrichment expects a GET). Other endpoints: `/api/anatomy`, `/api/constants`, `/api/presets/{configs,workloads}`, `/api/scenarios`, `/api/explain`.

Key points beyond the twin pattern:

- **Scenario model shapes** (`models.py`): `Scenario` (`ServerConfig` + `Workload` + `Environment` + `SimEvent[]`) in; `SimResponse` (`Validation[]` + `SimState[]` trace + `LogEntry[]` + `Summary`) out. `SimState` carries the full instrument set per tick — component powers, DC/AC, PSU efficiency point, fan rpm/CFM, zone and component temperatures, throttle state, and `regionTemps` keyed to the chassis map. Interactive mid-run actions (kill a fan, raise the inlet) are **timed events**, keeping the engine pure and every run reproducible.
- **Physics engine** (`engine.py`, pure — AST-checked, `random` also banned): 1 s timestep; CPU power `idle + (TDP−idle)·util^1.4` with 60 s boost; cubic fan law; serial thermal zones with a lane split; first-order thermal masses (τ 20 s silicon / 300 s drives); proportional fan controller; protective behaviors (stepped throttling, overtemp/inlet power-off, PSU overcurrent trip, fan/PSU failures). Two conservation identities are asserted in `test_engine.py`, house style: **power balance every tick** (Σ component powers = DC; AC = DC ÷ η(load) — the fan-feedback loop as asserted fact) and **heat balance at steady state** (ΔT = DC/(ṁ·cp) — the IR7000 identity inside one server). The spec's §9 acceptance criteria are pytest cases (idle envelope, max-config power band, ramp-then-throttle-in-order-with-lag).
- **The chassis map reuses the R760 power-on twin's floorplan geometry** (100×46, front at x=0), repainted by temperature on a fixed 20–110 °C color-blind-safe scale; `test_region_temps_match_anatomy` pins the engine↔map contract and `test_airflow_axis_is_drawn` pins drives-fans-PSUs front-to-back. Clicking a fan kills it (an event at the current cursor); airflow arrows animate with rpm.
- **Validation rules engine** (`validation.py`, spec §6): heatsink >165 W and Gold-fans (≥300 W or any double-wide GPU) are errors; max-TDP × hot inlet, PSU oversubscription (warn, don't block — then simulate the trip), and altitude derating are warnings; every rule carries a source; presets must pass their own hard rules (`test_model_data.py`).
- **Teaching layer** (`presets.py`): Explain mode serves each key readout's equation with live-value substitution in the UI (spec §9.6's four required equations covered); seven guided scenarios (idle-to-full, fan-power feedback, kill-a-fan, the 350 W problem, recirculation death spiral, PSU sweet spot, altitude) set the scenario and narrate what to watch. Explain/scenario prose and the anatomy overview carry reading levels (1/3/5 authored; trace states are numbers, so leveling attaches to the teaching prose — `test_leveling.py` adapted accordingly).
- Copy spells out platform vocabulary (TDP, HBM-less here — DVFS, ASHRAE A2, Titanium efficiency, ΔT, Tjmax proxy, incast-free — this is a one-box twin) on first use; the honest "what we don't model" footnote lists CFD, per-core DVFS, VR losses, humidity, acoustics. Cross-references: R760 (bring-up + floorplan), IR7000 (the facility side of this heat), Alienware (scenario→trace + energy identity precedents), GPU (roofline behind the AI preset), iDRAC (whose policies the fan loop models).
