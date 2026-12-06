# PhysicsRackPower — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsRackPower — rack PDU & UPS physics simulator

The physics-suite treatment of product #6 in `physics_specs/10-additional-products.md`: Dell's rack power accessories (resold APC NetShelter metered/switched PDUs + rack UPS), built in the `DellPowerEdgeR760Thermal/` mold — the natural home of module M11 (three-phase balancing, per-outlet metering, breaker limits) plus battery aging.

```
PhysicsRackPower/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsRackPower/frontend/  src/{api,types,level}.ts, App.tsx, components/{RackView,ConfigPanel,PhaseMeters,UpsPanel,StripCharts,LevelControl}.tsx
PhysicsRackPower/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsRackPower/scripts/start_all.sh` (backend :8044 background, frontend :5217 foreground). Stop: `./PhysicsRackPower/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsRackPower/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsRackPower/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8044`. **The trace is scenario-driven**: `POST /api/simulate` takes a `Scenario` (eight rack loads on A/B/C phase feeds, per-phase breaker rating, UPS chemistry/nameplate-Wh/age, room temperature, timed events — utility-fail/restore, move-load, set-load, self-test) and returns the deterministic trace; `GET /api/simulate` runs the default scenario. Other endpoints: `/api/anatomy`, `/api/constants`, `/api/presets/configs`, `/api/scenarios`, `/api/explain`, `/api/levels`.

Key points beyond the R760Thermal pattern:

- **Scenario model shapes** (`models.py`): `RackConfig` (8 fixed `RackLoad` slots, 0 W = empty) + `Environment` (room temp) in; `SimResponse` out. `SimState` carries per-phase W/A/% and `trippedPhases`, UPS state (`chargePct`, `batteryWhRemaining`), and the two hero fields — **`predictedRuntimeMin` (what the front panel believes, from nameplate Wh until a self-test) and `actualRuntimeMin` (what the faded pack delivers)**. `regionWatts` keys the rack elevation (engine↔anatomy contract pinned in tests).
- **Conservation identities as pytest**, house style: live outlet W = per-phase W = PDU input W on every tick; on utility, wall = PDU ÷ pass-through η + charger; on battery, battery W × inverter η (0.93, estimate) = PDU input. Moving a load between phases changes imbalance, never the total — asserted across the guided scenario's moves.
- **The runtime gap is arithmetic**: fade = max(floor, 1 − rate × age × 2^((T−25)/ΔT_double)) — VRLA 6%/yr doubling per +10 °C, lithium 2%/yr per +20 °C, all estimates. `test_old_batteries_runtime_gap_is_the_capacity_fraction` pins actual/predicted = capacity fraction; a prior `self-test` event corrects the prediction and the test asserts agreement.
- **Breaker model**: NEC 80% continuous-load rule as a validation warning (warn, don't block); a simplified I²t curve — heat += (overload²−1)/s, trip at threshold, magnetic at 5× — trips the phase and drops every load on it; the acceptance test pins trip-lags-overload ordering and that other phases are untouched.
- **Geometry carries the lesson** (`anatomy.py`, stylized 100×64 elevation): eight uniform load slots in one column, three uniform phase strips beside them, the UPS layer across the bottom underlying everything — pinned by `test_the_geometry_tells_the_power_story`. `RackView.tsx` paints loads by phase (click to cycle A→B→C), strips by live watts, TRIPPED in red.
- Reading levels 1/3/5 authored on the anatomy overview, all five guided scenarios, and all six Explain entries (phase current, imbalance, breaker curve, runtime, fade, wall power) via the shared `leveling.py`; resolution in `main.py` only.
- Copy spells out electrical vocabulary (phase, power factor, continuous load, I²t, VRLA, inverter, self-test) on first use; the honest footnote lists transfer-time gaps, harmonics, vector math, metering electronics, internal resistance, and DoD limits as unmodeled. Feeds every rack-scale sim as an optional layer (spec's framing); the R760Thermal twin's PSUs are what these phases feed.
- **Neutral current (DCI-026)**: `SimState.neutralAmps` is the fundamental phasor sum of the three phase currents, `engine.neutral_current`, from the unrounded amps, rounded to 0.01 A. `frontend/src/components/PhasorRose.tsx` draws it beside the bars and the field is optional in `types.ts`, so an old response draws no rose. Derivation, worked table and limits are in the README. `tests/test_neutral.py` checks it against a `cmath` sum on every tick of every shipped scenario and pins every other field of those traces by digest. A fourth lab (`NEUTRAL_ARROW`, in `HELD_LABS`) is graded and tested and not served.
