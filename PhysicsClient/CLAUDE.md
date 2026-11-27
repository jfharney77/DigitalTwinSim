# PhysicsClient — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsClient — client-device physics simulator (first physics-suite app)

First app of the eight-app physics suite (`physics_specs/BUILD_PLAN.md`; spec
`physics_specs/07-client-devices.md`): the R760Thermal engine generalized to
client devices, with **two product personalities in one process** — the
Alienware gaming machines (laptop or desktop tower) and the Dell Pro Max Plus
mobile workstation with its optional discrete NPU — because the spec's
flagship lessons are A/B comparisons (laptop vs tower, GPU vs NPU inference)
that need both live at once.

```
PhysicsClient/backend/   app/{models,constants,engine,validation,anatomy,brandmap,presets,leveling,main}.py + tests/
PhysicsClient/frontend/  src/{api,types,level}.ts, App.tsx, components/{DeviceView,BuildPanel,Instruments,StripCharts,BrandMapPage,LevelControl}.tsx
PhysicsClient/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsClient/scripts/start_all.sh` (backend :8031 background,
  frontend :5204 foreground — the BUILD_PLAN's reservations, continuing from
  R760Thermal's 8030/5203). Stop: `./PhysicsClient/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsClient/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsClient/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8031`. **Scenario-driven like
  R760Thermal**: `POST /api/simulate` takes a `Scenario` (DeviceConfig +
  Workload dials + Environment + timed events), returns `Validation[]` +
  1 s-timestep `SimState[]` + `LogEntry[]` + `Summary`; `GET /api/simulate`
  runs the default (Alienware laptop, AAA load). Other endpoints:
  `/api/anatomy` (three device maps, `?product=&formFactor=`),
  `/api/constants`, `/api/presets/{configs,workloads}`, `/api/scenarios`,
  `/api/explain`, `/api/brandmap`, `/api/levels`.

Key points beyond the R760Thermal pattern:

- **Client physics** (`engine.py`, pure — AST-checked, `random` banned): the
  mechanics servers never meet, each pinned in `tests/test_engine.py`. **The
  supply identity every tick** — adapter DC + battery discharge = system +
  charge (the DellAlienware twin's law carried into the physics suite; the
  undersized-charger scenario is its hybrid column, the pack draining while
  plugged in). **PL2 → PL1 burst-then-fade** (τ ≈ 28 s, re-armed per load
  step) — `fps_minute_1 > fps_minute_15` under stress is a test. **The shared
  thermal budget** — laptop CPU/GPU/NPU share heat pipes; the allocator
  favors the GPU and clips the CPU to a floor; the desktop tower is the
  control group (never budget- or skin-limited; its limits are the PSU curve
  and the overcurrent trip, inherited from R760Thermal). **The skin cap** — a
  slow (τ ≈ 120 s) human-contact zone whose 46 °C cap overrides fan logic;
  quiet mode trades dB(A) for FPS measurably. **Battery arithmetic** —
  runtime = Wh × health × 0.92 ÷ W live; exhaustion powers off. **Tokens per
  joule** (Pro Max Plus) — the LLM preset on CPU/GPU/NPU ranks rate
  GPU > NPU > CPU and efficiency NPU > GPU > CPU, the discrete-NPU argument
  as an experiment.
- **Device maps are backend data** (`anatomy.py` — three stylized interiors:
  laptop and Pro Max Plus service views with skin + battery zones, the tower
  side view with PSU and a deliberately non-binding "skin" panel; geometry
  and kind invariants in `test_model_data.py`; engine↔map contract in
  `test_region_temps_match_map`). Validation (`validation.py`) follows the
  warn-then-simulate house rule: undersized charger and PSU oversubscription
  warn and then demonstrate; promax-desktop and NPU-on-Alienware are errors.
- **The brand-map page** (`#brands`, from `physics_specs/10` §8): Dell's
  January 2025 client rebrand as a static leveled explainer served by
  `GET /api/brandmap` (`brandmap.py`) — Dell (absorbing XPS/Inspiron),
  Dell Pro (née Latitude/OptiPlex), Dell Pro Max (née Precision) with
  Base/Plus/Premium tiers, Alienware untouched, and "Pro Max Plus" placed on
  the map as this app's own subject. 2026 corrections carry sourcing labels:
  the XPS revival (CES 2026) as fact, the "Pro Max" → "Dell Pro
  Precision" rename as confirmed by Dell (March 25, 2026) — `tests/test_brandmap.py`
  (`test_2026_claims_are_labeled_by_sourcing_strength`) enforces the
  labeling, tiers, placement, and the DellAlienware/DellProMaxPlus
  cross-links.
- Reading levels 1/3/5 are authored on the three map overviews, all guided-
  scenario narration, and all Explain entries via the shared `leveling.py`;
  `test_leveling.py` guards the scale. Wattages/rates/timings are
  illustrative — every constant in `constants.py` carries units + source and
  estimates are flagged through to the UI.
