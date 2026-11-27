# PhysicsCDU — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsCDU — PowerCool CDU / PowerRack / IRC physics simulator

Interactive physics simulator of the facility layer under a liquid-cooled AI rack — the **PowerCool CDU C7000** (4U in-rack coolant distribution unit, 220+ kW class, announced DTW May 2026, shipping Q3 2026) with **PowerRack**/**Integrated Rack Controller** (the IRC was announced November 2025, with a new release at DTW 2026) as the policy plane. Product #5 of `physics_specs/10-additional-products.md`, built on the R760Thermal template (scenario → deterministic trace; pure engine; playback clock in the frontend). The CDU is the star: primary (facility water) loop ↔ plate heat exchanger ↔ secondary (rack coolant) loop, with the IRC deciding what gives when the loop can't keep up.

```
PhysicsCDU/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsCDU/frontend/  src/{api,types,level}.ts, App.tsx, components/{LoopView,ControlPanel,Instruments,StripCharts,LevelControl}.tsx
PhysicsCDU/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsCDU/scripts/start_all.sh` (backend :8043 background, frontend :5216 foreground). Stop: `./PhysicsCDU/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsCDU/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsCDU/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8043`. `POST /api/simulate` takes a `Scenario` (CDU config: tray banks / pumps N vs N+1 / flow setpoint / min-supply / IRC policy; utilization; facility supply + dew point; timed events — warm-water step, pump kills, bank adds) and returns `Validation[]` + `SimState[]` trace + `LogEntry[]` + `Summary`; `GET /api/simulate` runs the default. Other endpoints: `/api/anatomy`, `/api/constants`, `/api/presets/{configs,workloads}`, `/api/scenarios`, `/api/explain`, `/api/levels`.

Key points beyond the R760Thermal pattern:

- **The identity is two-loop heat balance** (`tests/test_engine.py`): IT heat == ṁ·cp·ΔT on the secondary loop == ṁ·cp·ΔT on the primary loop, every tick of every scenario — a CDU is a device for making three numbers equal. Supply can never fall below facility water (the approach is Q/(UA·flow^0.6)); silicon = supply + half the loop rise + cold-plate R_th·q — the additive chain the Explain mode substitutes live.
- **The IRC comparison is the twin's argument, and it's tested**: on a +6 °C warm-water day, coordinated policy caps all banks uniformly (zero trips, silicon held under the tray firmware's trip line) while `policy="uncoordinated"` produces a **staggered trip cascade that over-sheds** — the loop's 60 s lag keeps survivors above the trip line after the first bank drops, so ≥2 banks trip where the physics needed ~15% (`test_acceptance_warm_water_day_uncoordinated_cascades`), and `test_coordination_delivers_more_compute_than_panic` pins the delivered-kWh comparison. Tripped banks latch off (recovery is a service visit, not a sim event).
- **The dew-point floor is a hard per-tick constraint**, not a controller: supply = max(emergent, setpoint, dew + 2 K) with the mixing valve applied post-lag, so `test_condensation_floor_holds_on_every_tick` holds even while events move the dew point. Setpoint below dew+2 is a validation **error**; within 5 K a warning.
- **Pump hydraulics carry the N vs N+1 lesson**: parallel flow scales like k^0.65 (two pumps ≈ 1.6× one), power like speed³; on N+1 a pump death costs ~3% flow and no caps, on N the survivor delivers ~62% of setpoint and the IRC must cap — both pinned as acceptance tests. Sizing: five 40 kW banks run uncapped, the sixth binds the HX near the 220 kW nameplate (`test_acceptance_size_the_cdu`).
- **Anatomy is the loop drawn as a circuit** (`anatomy.py`, 100×60): facility plant → facility pipes → HX (pumps below, **IRC above** — `test_the_controller_sits_above_the_loop` pins the policy plane over the wet parts) → supply/return manifolds bracketing six identical tray banks; `test_the_loop_reads_left_to_right` pins the axis. `LoopView.tsx` paints regions on a fixed 10–80 °C scale, animates flow dashes with pump speed, and pumps are click-to-fail (fan idiom); per-bank status rides `SimState.bankStatus`.
- **Constants honesty, 2026-product edition** (`test_the_2026_products_keep_their_receipts`): the 220 kW class cites the DTW 2026 announcement; UA, pump curves, R_th, taus, and trip thresholds are estimates and the test enforces the labeling both directions. Six guided scenarios + five Explain entries carry reading levels 1/3/5 via the shared `leveling.py`.
- Cross-references: `DellIR7000/` (same loop, commissioning story, the inherited heat identity) and `DellPowerEdgeXE9712/` (the trays making the heat — its "liquid before silicon" pause is this twin's verify phase, one layer out).
