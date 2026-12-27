# PhysicsMX7000 — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsMX7000 — MX7000 shared-infrastructure simulator (physics suite)

Interactive physics model of the **Dell PowerEdge MX7000** 7U modular
chassis, built from product #1 of `physics_specs/10-additional-products.md`
on the R760Thermal template. The one idea: **nothing in the chassis
belongs to a sled** — nine fans and up to six pooled 3000 W PSUs serve
all eight bays, so the physics of sharing is the curriculum.

```
PhysicsMX7000/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsMX7000/frontend/  src/{api,types,level}.ts, App.tsx, components/{ChassisView,BuildPanel,Instruments,StripCharts,LevelControl}.tsx
PhysicsMX7000/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsMX7000/scripts/start_all.sh` (backend :8039 background, frontend :5212 foreground). Stop: `./PhysicsMX7000/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsMX7000/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsMX7000/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8039`. **Scenario-driven**: `POST /api/simulate` takes a `Scenario` (8-slot sled config + PSU pool/redundancy policy/power cap, per-sled workload dials, environment, timed events), returns `Validation[]` + `SimState[]` trace + `LogEntry[]` + `Summary`; `GET /api/simulate` runs the default. Other endpoints: `/api/anatomy`, `/api/constants`, `/api/presets/{configs,workloads}`, `/api/scenarios`, `/api/explain`, `/api/levels`.

Key points beyond the R760Thermal pattern:

- **The fan controller targets the hottest sled** — `test_noisy_neighbor_taxes_the_shared_fans` pins the spec's "noisy neighbor, thermally" scenario: seven idle sleds' power unchanged, chassis fan power up, `hottestSlot` naming the culprit. Fan watts are inside the per-tick power balance (Σ sled powers + fabric + mgmt + fans = DC; AC = DC ÷ η), so the tax is an asserted identity, not a UI claim.
- **Pooled redundancy is policy arithmetic** (`psu_feed` in `engine.py`): grid puts PSU slots 1–3 on feed A and 4–6 on feed B and `test_grid_redundancy_survives_a_whole_feed_loss` rides through a feed loss on the surviving half; `test_nplus1_does_not_survive_a_feed_loss` pins the opposite outcome for the same event — N+1 covers a PSU dying, not a feed dying. `lose-feed`/`restore-feed`/`kill-psu` are timed events.
- **Composability**: storage sleds (MX5016s-class, 16 drives) carry an `owner_slot`; their draw follows the owner's storage dial and `reassign-storage` is a runtime event (`test_storage_sled_follows_its_owner`). Unowned storage sleds are a validation error.
- **Chassis power budget** (`power_cap_w`): a global clamp walks every compute sled down together until DC fits (`test_power_cap_throttles_the_whole_chassis`) — the modular version of a rack power cap.
- **Geometry carries the lesson** (`anatomy.py`, 100×62 front elevation): eight bay columns on top, then the fan wall, then the PSU row — `test_shared_plant_is_drawn_chassis_wide` pins the fan and PSU rows spanning ≥90% of the chassis width, because they belong to nobody's bay. Chassis facts (8 bays, 9 fans, 6× 3000 W) are sourced from Dell's spec sheet and pinned non-estimated by `test_chassis_facts_are_sourced_not_estimated`; the rest of the constants are labeled estimates.
- **Open bays** (TI-128): `engine.slot_shares` splits the wall's air by bay conductance (1 for a sled or a blank, `open_bay_conductance` = 2.5, an estimate, for a hole). `SledConfig.blank` and `SimState.bypass_pct` are left off the wire at their defaults, and the `blanks` rule is emitted only when warning, so earlier answers are byte-identical. `pull-sled` (value 1 fits a blank; on an empty bay it only fits or removes it) and `insert-sled`. `frontend/src/bays.ts` replays the two events for the map. `tests/test_open_bay.py`; derivation in `MODEL.md` section 7.
- Reading levels: anatomy overview, all five explain entries, and all five guided-scenario narrations authored at levels 1/3/5 via the shared `leveling.py` (copied byte-for-byte).
- **The fan bill** (`backend/app/fanbill.py`, derivation in `MODEL.md`): each sled's standalone fan need, the Shapley value of the airport game on those needs, scaled to the tick's fan watts. Additive only: `sled_fan_need_pct`, `sled_fan_bill_w`, `sled_fan_bill_by_power_w` on `SimState`, `fan_bill_wh` and `fan_bill_by_power_wh` on `Summary`. `tests/test_trace_pin.py` pins every older field by digest, so a change to the bill must not move them. `Σ bill == fan_power_w` is checked on every tick in `test_fanbill.py` and `test_properties.py`. Guided scenario `fan-bill`; the UI says it is the simulator's allocation, not a Dell billing method. `ChassisConfig.sleds` is bounded at eight (a ninth sled is a 422).
- **The bill and the pool on the map** (DCI-076, frontend only): `frontend/src/ribbons.ts` is the pure layout (`ribbonLayout`, `liveRuns`, `sparkline`), tested by `npm test` in `frontend/` (`node --test`, `test/ribbons.test.ts`) against `test/fixtures/fan_bill.json`, which `backend/tests/test_frontend_fixture.py` keeps equal to the engine and the anatomy (`REGEN_FIXTURES=1` rewrites it). `ChassisView` draws each bay 8 units shorter than its anatomy region to make room for the ribbons; the regions themselves are unchanged. `billMode` lives in `App` and is shared by the Instruments toggle and the ribbons. `#scenario=<id>&t=<seconds>` opens a guided scenario paused at that second (the smoke route for "157 W" uses it). Ribbon and tick marks that a smoke selector must find are `<rect>`/`<polygon>`, because Playwright counts a horizontal `<line>` as hidden.
