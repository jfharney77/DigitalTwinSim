# DellPowerMax — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPowerMax — mission-critical scale-out storage twin (sixth component)

Same architecture, applied to the Dell **PowerMax 2500/8500** — Dell's flagship end-to-end NVMe **scale-out** array. The twist versus PowerStore: PowerMax is rack-scale and built from modular **node pairs** (two compute *directors* each) joined by a 100 Gb/s **InfiniBand Dynamic Fabric**, with drives living separately in **Dynamic Media Enclosures (DMEs)** reached over that fabric — so compute and capacity scale independently. See `DellPowerMax/initial_spec.md`.

```
DellPowerMax/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellPowerMax/frontend/  src/{api,types}.ts, App.tsx, components/{ChassisView,AnatomyPage,CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters}.tsx
DellPowerMax/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerMax/scripts/start_all.sh` (backend :8005 background, frontend :5178 foreground — ports offset from GPU 8000/5173, R760 8001/5174, PowerStore 8002/5175, Alienware 8003/5176, iDRAC 8004/5177 so all apps run together). Stop: `./DellPowerMax/scripts/stop_all.sh`.
- Backend tests: `cd DellPowerMax/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPowerMax/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8005`. Same endpoint names and model shapes as the PowerStore twin (`/api/poweron` → `PowerOnResponse`, `ChassisAnatomy`/`ChassisRegion`).

Key points beyond the PowerStore pattern:

- **Phase order** is `off→power→vault→boot→fabric→drives→pool→services→online` (nine phases). PowerMaxOS 10 boot carries the strictly-largest `cycleCost`. A dedicated **`fabric` phase precedes `drives`** — the drives hang off the InfiniBand fabric, not a director's bus, so `test_engine.py` asserts the first fabric-phase step comes before the first drives-phase step. Watts scale to a node pair's ~2 kVA envelope (the array is rack-scale, not a 2U appliance).
- **PowerMax-specific `RegionKind` set**: `storage · vault · cache · cpu · fabric · io · power · cooling · battery · management · board`. New vs PowerStore: `vault` (NVMe SED vault-to-flash modules, where cache is dumped on power loss) distinct from `battery` (the standby power supply/SPS that powers the flush); `cache` (per-node DRAM = PowerMax "global memory"); `fabric` (InfiniBand Dynamic Fabric adapters + the shared `fabric-bus`). `test_anatomy.py` asserts `kinds == EXPECTED_KINDS` (every kind exercised) and exactly one `storage`/DME region.
- **Anatomy is one node-pair engine + one DME** (`anatomy.py`, stylized 100×52 top-down floorplan; a real array is 1–8 node pairs and many DMEs). **Dual-director A/B symmetry** carries over from PowerStore: per-node ids end `-a`/`-b`, and in the `power`/`vault`/`boot` phases every lit `-a` region lights its `-b` twin; the shared `fabric-bus` and `dme` regions carry no node suffix (the symmetry tests key on the `-a`/`-b` *suffix*, not a substring). No product photos are shipped (the `photo` field is optional and null — `test_anatomy.py` only requires credit *when* a photo is present); the roadmap note is to add credited local images later as PowerStore does.
- **Catalog (14 categories) and use cases (3) are backend data**: array family (2500/8500), node pairs, director CPUs (memory config), cache, drives, DME, Flexible RAID, Dynamic Fabric, front-end I/O, vault & standby power, PowerMaxOS software, management, power & PDUs, cabinet & dispersion; use cases are mainframe+open-systems consolidation, zero-RPO SRDF/Metro database, and a cyber-resiliency vault. `test_catalog.py` enforces resolvable ids/regions as elsewhere.
- Copy spells out enterprise-storage vocabulary (DME, director, node pair, SRDF/SRDF-Metro, SnapVX, FICON, zHyperLink, vault-to-flash, SPS, memory config, Flexible RAID, service levels) on first use; wattages/timings are illustrative, anchored to Dell's PowerMax 2500/8500 spec sheet carried in the anatomy `sources`.
- **SPS vault-energy budget** (`spec_sps.md`, DCI-193): `app/sps.py` (arithmetic) and `app/study.py` (panel data) are pure; `?scenario=battery-aging` adds three optional fields to the SPS self-test step only, omitted from the wire otherwise, so the default trace is byte-identical. `tools/powermax_sps_tables.py` recomputes the tables by a different method and the tests compare. All constants are estimates.
- **The pair on the map** (DCI-384): `frontend/src/pairMarks.ts` (pure) and `components/PairOverlay.tsx` draw the A/B seam with ticks, the vault path, the mirror link and the drive pips through `ChassisView`'s optional `overlay` prop, on the power-on page only. Every count is computed from the trace; `frontend/test/fixtures/pair.json` is the anatomy and default trace, and `backend/tests/test_frontend_fixture.py` fails when it drifts. Renaming a region's `-a`/`-b` suffix, the `vault`, `drives` or `services` phase, or the DME label's leading number changes what is drawn.
