# DellPowerSwitchE3200 — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPowerSwitchE3200 — network-switch digital twin (seventh component)

Same architecture as the R760/PowerStore chassis twins, applied to the **Dell PowerSwitch E3200-ON Series** — a 1RU open-networking edge switch (Layer 3 distribution for enterprise/campus/branch). The "anatomy" is a top-down floorplan of the switch and the "power-on" trace is the switch **booting from AC to line-rate forwarding** — distinctively via the `-ON` (Open Networking) path: standby → CPU → **ONIE** (Open Network Install Environment; it runs only when no network OS is installed yet) → disaggregated **network OS** (SmartFabric OS10 on the E3224F, Enterprise SONiC on the E3248 models) → **switching ASIC** programmed → ports/PoE up → line rate. See `DellPowerSwitchE3200/README.md`. Grounded in the E3200-ON spec sheet (Aug 2024) + Dell OS10/SONiC/ONIE docs.

```
DellPowerSwitchE3200/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellPowerSwitchE3200/frontend/  src/{api,types}.ts, App.tsx, components/{ChassisView,AnatomyPage,CatalogPage,UseCasePage,BootControls,BootCounters}.tsx
DellPowerSwitchE3200/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerSwitchE3200/scripts/start_all.sh` (backend :8159 background, frontend :5332 foreground — moved off 8005/5178 on 2026-12-19 (DCI-310), which it used to share with `DellPowerMax`; no twin shares a port now). Stop: `./DellPowerSwitchE3200/scripts/stop_all.sh`.
- `?scenario=reload` (`app/reload.py`, TI-058) is its own 13-step trace with its own clock (t = 0 at the reload). **PoE dropping on reload is an assumption**, and so are the timings and device boot times; do not add a "PoE held" branch without a source. The tour always plays the cold boot.
- `#wifi` and `?scenario=wifi-edge` (`app/wifi_edge.py` on `twinkit/wifi.py`, DCI-338): which Multigig speed a generic Wi-Fi 7 access point fills and how many the uplinks hold. **Every figure is an estimate and none is Dell's**; `spec_wifi.md` has the derivation, what was read, and the deviations from the catalog spec. `tools/wifi_tables.py` is the independent second working and must keep importing nothing from the repo. The scenario adds fields to the two forwarding steps only. `PoeRequest` and `WifiRequest` refuse unknown fields so neither planner reads the other's body.
- Backend tests: `cd DellPowerSwitchE3200/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPowerSwitchE3200/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8159`. The trace endpoint is `GET /api/boot` (not `/api/poweron`), returning `BootResponse`.

Key points beyond the R760 pattern:

- **Region kinds** (`models.py`, `RegionKind`) are switch-specific: `ports`, `uplink`, `poe`, `asic`, `cpu`, `mgmt`, `cooling`, `power` — `test_anatomy.py` asserts every kind is exercised, three `cooling` fans, two `power` PSUs, exactly one `asic`. The floorplan is the PoE-heavy 48-port layout, top-down, front (ports/console) at x=0 → rear (PSU/fans/100G uplinks) at x=100; airflow is I/O-to-PSU.
- **Boot trace** (`engine.py`, pure — AST-checked): phase order `off→standby→poweron→onie→nos→dataplane→ports→forwarding` never regresses; the **network-OS boot is the single longest stage** (`cycleCost` max, UI dwells — like the R760's memory training); `data_rate_gbps` is 0 through the boot phases and ramps to line rate at `forwarding`; **PoE delivery is the power peak** (most wattage is the PoE budget leaving the front ports, not the switch's own draw — `test_poe_step_is_the_power_peak`). `BootState` adds `data_rate_gbps` (forwarding Gbps) alongside `power_watts` + `fan_percent`.
- **Three fixed models, not a slot build** (`catalog.py`): the first category is the **model** (E3224F-ON fiber/OS10, E3248P-ON 30W-PoE/SONiC, E3248PXE-ON 90W-Multigig/SONiC); PoE class, uplink speed, NOS and PSU all follow from it. Categories map to floorplan regions via `regionIds` (the external power shelf has none — "mounts separately in the rack"); use-case configs resolve to real options (`test_catalog.py`).
- Copy spells out networking vocabulary (ONIE, NOS, PSE/802.3at/bt, MLAG, VRF-lite, VXLAN, SFP+/SFP28/QSFP28, Multigigabit) on first use; the anatomy page carries Dell doc `sources`. The only visual asset is a self-contained, honestly-credited front-panel illustration `frontend/public/e3200-front.svg` (not a Dell product image). Wattages/timings are illustrative.
