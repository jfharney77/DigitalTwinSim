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
- **Watts on the map (DCI-101).** `DeviceView` draws the supply bar, a watt
  label in each engine zone and the PL2 boost window, all from the pure
  `frontend/src/powerGlyphs.ts` (which reuses twin-ui's
  `ledgerflow/layout.ts` by relative import so it runs under `node --test`;
  `npm test`). The trace gained one field, `boost_left_s`, and the response
  `boost_window_s`. If the engine's numbers change, regenerate
  `frontend/test/fixtures/supply-traces.json` (see
  `backend/tests/test_frontend_fixture.py`).
- **Fan noise (DCI-064).** `engine.fan_noise_dba(speed_fraction, room_dba)`:
  `52 + 50·log10(s)` for the fan, added to the room as energy. All three
  constants are estimates and no acoustics reference was opened. The room is
  `environment.room_dba` (None takes the constant, 20) and is echoed as the
  response's `room_dba`. A machine that is off reads the room, not 0.
- **What the hand feels (DCI-105).** `engine.contact_temp_c` and the material
  table in `constants.py` (`SHELL_MATERIALS`; only aluminium's row was read
  from a source). `DeviceConfig.shell` defaults to `not-stated` for both
  surfaces and `skin_cap_mode` to `surface`; in that default the trace differs
  from before only by the three added fields (`skin_contact_c`,
  `skin_contact_long_c`, `on_lap`). No product preset may name a material Dell
  has not stated (`test_no_product_preset_assumes_a_shell_material`). The
  touch-limit table from the UL brief is served for reference and enforced
  nowhere. The two readouts' Explain entries live in `READOUT_EXPLAINS`,
  because every entry in `EXPLAINS` must be a lab criterion's equation.
  `frontend/src/feel.ts` words both readouts (pure, `npm test`);
  `backend/tests/test_feel_fixture.py` keeps its small fixture current.

## All-in-one and Pro Max 18 Plus (DCI-162, DCI-212)

- `form_factor="aio"` (product `pro`) is neither laptop nor desktop: branch on
  `== "laptop"`, not `== "desktop"`, when adding a mechanic. Its supply heat
  stays in the shell; its panel is `panel_w`, on the wire as `panelPowerW` only
  where modeled.
- `DeviceConfig` and `SimState` omit the new fields while unset, so older
  digests are unchanged. Keep it that way.
- The empty-pack rule (plugged in, short, pack at `battery_shutdown_pct`) is
  the model's, not Dell's. Facts and sources: `app/pm18.py`, `app/pro24.py`.

## Device rows (DCI-317, DCI-292, DCI-287)

- A new product is a fact module exporting `SHEET` (`app/d16p.py`,
  `app/pmp14.py`, `app/pv14.py`), a row in `app/devices.py`, and a block
  appended to `CONFIG_PRESETS` / `GUIDED_SCENARIOS`. `GET /api/devices` serves
  the sheets; `DevicePanel` draws the selected preset's.
- Posture rules are rows of `POSTURE_RULES` in `constants.py`; all shares are
  estimates. A posture run reports `governing_limit` every tick.
- `sink_min_w` / `sink_max_w` are the USB-C charging window; under the floor the
  model takes nothing (its rule, not Dell's).
- Add any new scenario id to `NOT_SAVED` in `tests/test_frontend_fixture.py`,
  and a preset that names a shell material to `STATED_SHELLS` with its source.

## Charge curve, adapter heat, T1, engine bars (DCI-305, DCI-282, DCI-297, DCI-286)

- `charge_curve`, `adapter_id` and `adapter_placement` are left out of the wire
  while unset, as are the trace's `charge_stage` and three `adapter_*` fields.
  Only the presets that name an adapter use it. The charge rule itself is every
  laptop's since 2026-12-30: an unset `charge_curve` means `express`, and there
  is no watt constant for the charge rate to go back to.
- The engine hands plain numbers to `twinkit/charge.py` and `app/adapter.py`
  through `ONE_W`, `ONE_WH`, `ONE_K` and `ONE_S` (declared in the units `SPEC`),
  because `float()` does not strip a unit in quantity mode.
- A figure a vendor's page refused on the build day is a `Fact` whose source
  starts `quoted, not re-read`; the UI words it that way and
  `test_device_rows.py` checks it never claims to have been read.
- A guided scenario costs about 7.5 bytes of golden store per second of run.
  Keep new ones short.
- The T1 row lives here only because `DellProMaxTowerT2` could not be edited
  when it was built; its ledger is `app/pw7t1.py`, and the engine applies none
  of it.
