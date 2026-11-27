# DellVxRail — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellVxRail — hyperconverged-cluster digital twin (eighth component)

Same architecture as the chassis twins, applied to **Dell VxRail** — Dell's hyperconverged infrastructure (HCI) system, jointly engineered with VMware. The twist versus every earlier twin: the subject is a **cluster**, not one box. VxRail is built from identical PowerEdge-based nodes whose local NVMe drives are pooled by VMware vSAN into one shared datastore, managed for life by VxRail Manager. So the shared "anatomy" is a **four-node cluster floorplan** (identical nodes + a redundant top-of-rack switch pair), and the "power-on" trace is the cluster's **first run** — nodes booting in lockstep, electing a primary that runs VxRail Manager, then fusing their NVMe into one vSAN datastore. See `DellVxRail/README.md`. Grounded in the Dell VxRail product page, spec sheet (H16763), vSAN ESA Info Hub, and architecture guide.

```
DellVxRail/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellVxRail/frontend/  src/{api,types}.ts, App.tsx, components/{ClusterView,AnatomyPage,CatalogPage,UseCasePage,FirstRunControls,FirstRunCounters}.tsx
DellVxRail/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellVxRail/scripts/start_all.sh` (backend :8006 background, frontend :5179 foreground — ports offset from GPU 8000/5173, R760 8001/5174, PowerStore 8002/5175, Alienware 8003/5176, iDRAC 8004/5177, PowerMax/PowerSwitch 8005/5178 so all twins run together). Stop: `./DellVxRail/scripts/stop_all.sh`.
- Backend tests: `cd DellVxRail/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellVxRail/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8006`. The trace endpoint is `GET /api/firstrun` (not `/api/poweron`), returning `FirstRunResponse`.

Key points beyond the chassis-twin pattern:

- **Renamed model shapes** (`models.py`): the anatomy container is `ClusterAnatomy` and its regions are `ClusterRegion` (wire shape/camelCase identical to the chassis twins). `RegionKind` is HCI-node-specific: `compute · memory · storage · boot · network · management · power · fabric` — `test_anatomy.py` asserts `kinds == EXPECTED_KINDS`, one region of each per-node kind on every node, and exactly two `fabric` switches.
- **First-run trace** (`engine.py`, pure — AST-checked): phase order `off→power→esxi→discovery→primary→cluster→vsan→online` never regresses; `progressPercent` (replaces the chassis twins' `fanPercent`) climbs monotonically 0→100 mirroring the VxRail Manager build bar. **`FirstRunState`** carries `powerWatts` (whole-cluster draw) + `progressPercent`. Distinctive invariants: **nodes boot in lockstep** (`power`/`esxi`/`discovery` — every lit node region lights on all four nodes, keyed on the `-n1..-n4` suffix), **primary election lights exactly one node** (`primary` phase active set has suffixes `== {"n1"}` — the elected VxRail Manager node, breaking lockstep), and the **VxRail Manager cluster build is the single longest stage** (`cycleCost` max, UI dwells).
- **Anatomy is a four-node cluster** (`anatomy.py`, stylized 100×64 front-of-rack elevation; a real cluster is 2–64 nodes). Four-node symmetry: per-node ids end `-n1..-n4` and every node carries identical same-kind/same-size regions; the shared `tor-a`/`tor-b` switches carry no node suffix. No product photos ship — the only visual is a self-contained, honestly-credited schematic `frontend/public/vxrail-cluster.svg` (not a Dell product image); `test_anatomy.py` only requires credit *when* a photo is present.
- **Catalog (14 categories) and use cases (3) are backend data**: node platform (VE-660/VP-760/VS-760/VD-4000 + AMD VP-7625/VE-6615), processor (Intel Xeon 4th/5th gen, AMD EPYC), memory, vSAN architecture (ESA vs OSA), drives, boot (BOSS-N1), networking (25/100 GbE + RoCE), top-of-rack fabric (SmartFabric/customer-managed/dedicated storage and external-storage networking; VxRail stopped programming its own switches in 8.0), GPU, topology (standard/2-node ROBO/stretched/Dynamic Nodes), VxRail HCI System Software, VMware software (vSphere+vSAN / VCF), management, power; use cases are VDI, edge/ROBO, and a VMware Cloud Foundation stretched private cloud. Per-node categories light all four nodes via `regionIds`; `test_catalog.py` enforces resolvable ids/regions as elsewhere.
- Copy spells out HCI/Dell/VMware vocabulary (vSAN, ESA/OSA, BOSS, RoCE, vMotion, VCF, SDDC Manager, SmartFabric, Dynamic Nodes, witness, ROBO, primary election) on first use; the anatomy page carries Dell doc `sources`. Wattages/timings are illustrative.
