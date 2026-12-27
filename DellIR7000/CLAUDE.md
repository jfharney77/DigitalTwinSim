# DellIR7000 — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellIR7000 — liquid-cooling digital twin (eleventh component)

Same architecture as the other twins, applied to the **Dell Integrated Rack 7000 (IR7000)** + **PowerCool** liquid cooling (OCP 2024, branded PowerRack 7000 from 2026; 44 OU or 50 OU, 33 kW power shelves, 33–264 kW per rack, roadmap to 480 kW). The twist versus every earlier twin: the subject is a **thermal system**, not a computer — nothing boots. The "anatomy" is the rack drawn *as a cooling loop* (CDU, supply/return manifolds, four generic IT bays under cold plates, enclosed rear-door heat exchanger, facility water, leak/flow sensors), and the "power-on" trace is the loop's **commissioning and thermal ramp** — fill, pump, verify, air door, load, balance, steady. It is the other side of the XE9712 twin's cold plate: that twin's power-on pauses at "liquid before silicon", and this twin's verify phase is what it waits for. See `DellIR7000/README.md`. Grounded in Dell's OCP-2024 announcement (IR7000/PowerCool), Dell's cooling blog, and the OCP Open Rack v3 project.

```
DellIR7000/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellIR7000/frontend/  src/{api,types}.ts, App.tsx, components/{RackView,AnatomyPage,CatalogPage,UseCasePage,ThermalControls,ThermalCounters}.tsx
DellIR7000/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellIR7000/scripts/start_all.sh` (backend :8009 background, frontend :5182 foreground — next free after XE9712's 8008/5181). Stop: `./DellIR7000/scripts/stop_all.sh`.
- Backend tests: `cd DellIR7000/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellIR7000/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8009`. Trace endpoint is `GET /api/thermal` returning `ThermalResponse`.

Key points beyond the chassis-twin pattern:

- **Thermal-domain model shapes** (`models.py`): `RackAnatomy` / `RackRegion` / **`ThermalState`** (wire shape/camelCase identical to the other twins). `RegionKind` is loop-specific: `cdu · manifold · coldplate · airdoor · power · facility · sensor` — `test_anatomy.py` asserts `kinds == EXPECTED_KINDS`, exactly one cdu/airdoor/facility/sensor/power, a supply+return manifold pair, and four same-size `coldplate` bays. `ThermalState` drops the compute telemetry entirely for `itLoadWatts` / `liquidWatts` / `airWatts` / `flowLpm`.
- **Thermal trace** (`engine.py`, pure — AST-checked): phase order `off→fill→pump→verify→airdoor→load→balance→steady` never regresses. Signature invariants (`test_engine.py`): **heat balance** — `liquid_watts + air_watts == it_load_watts` on *every* step with **no tolerance** (the twin's version of the Alienware energy identity, and its whole reason for existing); **liquid share ≥85%** whenever there is load; **flow before heat** (`flow_lpm > 0` strictly before the first watt of IT load, and flow monotonic); load monotonic to ≥200 kW; **per-branch leak/flow verification is the single longest stage** (`cycleCost` max, UI dwells); and the four bays always light together.
- **Anatomy is the loop, not the box** (`anatomy.py`, stylized 100×84 front elevation): power shelf across the top (the *input* meter — busbar watts are the heat load), four IT bays between vertical supply (left) and return (right) manifolds, the eRDHx as the far-right strip, and the plant row along the bottom — CDU, facility water, instrumentation. Bays are drawn generic on purpose: to the loop, any payload is just heat. Only visual is the self-contained, credited schematic `frontend/public/ir7000-loop.svg`.
- **Catalog (10 categories) and use cases (3) are backend data**: rack platform (IR7000 ORv3 / IR5000 19-inch), coolant distribution (in-rack RCDU / row-scale CDU), rear-door heat exchange (active eRDHx / passive coil), cold plates & leak containment, manifolds + dry-break quick disconnects + treated coolant (PG25), instrumentation, rack power, facility integration (TCS loop / heat reuse), IT payload (XE9712; the XE9685L option and its 96-GPUs-per-rack figure belong to the 19-inch IR5000), monitoring & services. Use cases: cooling a GB200 NVL72 row, retrofitting density into a legacy air-cooled building, max-density HPC with campus heat reuse.
- Copy spells out liquid-cooling vocabulary (CDU/RCDU, ORv3, cold plate, eRDHx, quick disconnect/dry-break, PG25, degassing, TCS/FWS, warm-water economization) on first use; anatomy page carries Dell + OCP `sources`. Wattages/flows/timings are illustrative.
