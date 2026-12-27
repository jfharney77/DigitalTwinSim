# DellIDRAC — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellIDRAC — service-processor digital twin (fifth component)

Same architecture, applied to the **iDRAC9** (integrated Dell Remote Access Controller) — the always-on baseboard management controller (BMC) embedded in every PowerEdge server. The twist: the subject is a *subsystem*, not a chassis, so the shared "anatomy" is a **functional block diagram** of the BMC (host-facing sideband buses on the left, the SoC core in the middle, the outside world on the right), and the "power-on" trace becomes iDRAC's **own firmware bring-up** — from AC-applied standby to a ready, watching controller, **with the host powered off the whole time**. It is the companion to the R760 power-on twin: iDRAC is the "brain" that R760 twin boots first. See `DellIDRAC/README.md`.

```
DellIDRAC/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellIDRAC/frontend/  src/{api,types}.ts, App.tsx, components/{BlockView,AnatomyPage,CatalogPage,UseCasePage,BringUpControls,BringUpCounters}.tsx
DellIDRAC/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellIDRAC/scripts/start_all.sh` (backend :8004 background, frontend :5177 foreground — ports offset from GPU 8000/5173, R760 8001/5174, PowerStore 8002/5175, Alienware 8003/5176 so all five apps run together). Stop: `./DellIDRAC/scripts/stop_all.sh`.
- Backend tests: `cd DellIDRAC/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellIDRAC/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8004`. Endpoint names differ from the chassis twins: the trace is `GET /api/bringup` (not `/api/poweron`), returning `BringUpResponse`.

Key points beyond the R760 pattern:

- **Renamed model shapes** (`models.py`): the anatomy container is `SubsystemMap` (not `ChassisAnatomy`) and its blocks are `Block` (not `ChassisRegion`), though the wire shape and camelCase rules are identical; `RegionKind` is a BMC-specific set (`soc`, `memory`, `network`, `sideband`, `io`, `power`, `security`, `sensor`) — `test_anatomy.py` asserts every kind is exercised (`kinds == EXPECTED_KINDS`), exactly one `soc`, and three `sideband` buses.
- **Bring-up trace** (`engine.py`, pure — AST-checked): phase order `off→standby→reset→bootldr→kernel→services→ready` never regresses; the host never powers on, so BMC-domain draw stays ≤20 W throughout (`test_host_never_powers_on`); `progressPercent` is monotonic 0→100; **Lifecycle Controller init is the single longest stage** (`cycleCost` max, UI dwells). `BringUpState` carries `progressPercent` (iDRAC init %, replaces the chassis twins' `fanPercent`) and `powerWatts` (standby BMC draw, single/low-double-digit watts).
- **Capabilities are unlocked by license, not bolted in** (`catalog.py`): the first category is the **license tier** (Basic/Express/Enterprise/Datacenter) — the same SoC/flash hardware does more as the tier rises. Categories map to blocks via `regionIds`; use-case configs are sets of *enabled capabilities* (license + interfaces + features), and `test_catalog.py` enforces every config line resolves to a real option.
- Copy spells out systems-management vocabulary (BMC, Redfish, RACADM, NC-SI, Lifecycle Controller, Root of Trust, SCP, ZTP, telemetry streaming) on first use; the anatomy page carries Dell doc `sources`. The only visual asset is a self-contained, honestly-credited illustration `frontend/public/idrac9-console.svg` (not a Dell product image). Timings/wattages are illustrative.
- **Telemetry budget (DCI-284, `telemetry.py`, pure).** `GET /api/telemetry` and a panel on `#components`. The sliders are worked in the browser by `frontend/src/telemetry.ts`; `tests/test_telemetry.py` keeps `frontend/test/fixtures/telemetry.json` equal to the backend, so change both together and regenerate the fixture with `_fixture()` from that test. Dell's minimum interval is 10 s in one paper and 5 s in an earlier one; the panel shows both. Everything else is an estimate listed as an input.
