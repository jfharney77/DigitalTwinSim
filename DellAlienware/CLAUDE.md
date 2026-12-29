# DellAlienware — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellAlienware — gaming-laptop digital twin (fourth component)

Same architecture, applied to the Alienware m18 gaming laptop — a digital twin of the AC power path answering "what happens inside when you plug it in" (adapter conversion, 1-Wire PSID handshake, power budgeting, Li-ion charge ramp, hybrid battery supplement under load). See `DellAlienware/initial_spec.md` for the full spec.

```
DellAlienware/backend/   app/{models,catalog,anatomy,engine,usecases,main}.py + tests/
DellAlienware/frontend/  src/{api,types}.ts, App.tsx, components/{PowerPathView,AnatomyPage,AnatomyView,UseCasePage,PowerControls,PowerCounters}.tsx
DellAlienware/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellAlienware/scripts/start_all.sh` (backend :8003 background, frontend :5176 foreground — ports offset from GPU's 8000/5173, the R760's 8001/5174, and PowerStore's 8002/5175 so all four apps run together). Stop: `./DellAlienware/scripts/stop_all.sh`.
- Backend tests: `cd DellAlienware/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellAlienware/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8003`.

Key points beyond the R760 pattern:

- **Phase order** is `off→detect→handshake→budget→charge→boot→load→steady`; `POST /api/simulate` takes a `Scenario` (profile, adapter, start charge, thermal mode, workload) and returns profile + adapter + `Summary` + `PowerState[]` trace. The PSID handshake stage is `stalled` with the dwell `cycleCost`.
- **Energy-conservation invariant** (`tests/test_engine.py`): every state satisfies `acW + batteryW == systemW + chargeW` (±0.5 W); never charging and discharging at once; `acW <= adapter.watts`; `hybrid` is true exactly while the battery supplements the adapter (demand above the adapter budget, pack above 20%). An `AdapterOption` with `recognized: false` models a failed handshake — `regime "throttled"`, `chargeW == 0`, capped CPU/GPU, but the phase machine still completes.
- **Catalog, anatomy, and use cases are backend data** (`catalog.py` — laptops with adapter options, every profile keeps one unrecognized adapter so the throttled path stays reachable; `anatomy.py` — stylized 100×62 interior floorplan traced from the service photo `frontend/public/alienware-interior.jpg`, geometry + required-region-id invariants in `tests/test_anatomy.py`; `usecases.py` — step `regionIds` must resolve against the anatomy, enforced in `tests/test_catalog.py`). Trace `activeRegions` ids must exist in the profile's anatomy.
- Copy spells out laptop-power vocabulary (EC, PSID, ExpressCharge, TGP, AWCC, hybrid power, UVP) on first use; wattages/timings are illustrative, anchored to Dell KB sources carried in the API's `sources` fields.
- **The 16 Aurora (DCI-342).** `aurora-16` and `aurora-16-60wh` are profiles on Dell's small adapters (130 W, 180 W); `engine.COMBINED_CAP_W` holds their two chips to Dell's 115 W together and applies to no other profile. `GET /api/coverage` (`engine.coverage_table`) is the which-adapter read-out, shown under the drawing for the Aurora family; `#profile=<id>` opens the sim on a machine. Adapter volts, amps and plug come from Dell's owner's manual (read 2026-12-29); the ID pin, the 60 Wh pack's 11.4 V (the manual says 11.7 V), the charge rate, per-build graphics power and the 20 W rest-of-machine figure are labelled estimates, and the `aurora-16` anatomy is a schematic on the 18-inch floorplan. The plug-in digest in `test_diagnostics.py` covers the two original profiles only; `tests/test_aurora.py` pins the new ones. See the README section.
- **Shared charge rule (DCI-305).** `Scenario.charge_rule: "shared"` opts one run into `twinkit/charge.py` through `_cc_rate`; the default `"fixed"` keeps `CC_EXPRESS_W` / `CC_STANDARD_W` and is left off the wire, so served traces are unchanged. `tests/test_shared_charge.py` pins the gap (90 W reaches 80 % in 51.7 min on 97 Wh; the shared rule gives 60). Making it the default changes the golden store and needs the owner's decision.
