# DellPowerScale — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPowerScale — scale-out NAS digital twin (twentieth component)

Same architecture, applied to **Dell PowerScale** running **OneFS** — scale-out NAS where every node contributes compute, memory, networking, and storage, and the cluster presents **one file system, one namespace** over NFS, SMB, S3, and HDFS. Built post-loop from `DellPowerScale/initial_spec.md` (iteration 4's spec). The one idea: **there are no volumes** — capacity is never partitioned into containers, so growth is "add a node", never "plan a migration". The fourth storage twin: PowerFlex removed the controller, this removes the volume (the sibling refusal, and both name each other); Exascale's Lightning file system is a separate file system, a Tier 0 beside PowerScale, not a layer on OneFS — parallel throughput there, the corpus at rest here.

```
DellPowerScale/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,main}.py + tests/
DellPowerScale/frontend/  src/{api,types,level}.ts, App.tsx, components/{ClusterView,AnatomyPage,CatalogPage,UseCasePage,NamespaceControls,NamespaceCounters,LevelControl}.tsx
DellPowerScale/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerScale/scripts/start_all.sh` (backend :8023 background, frontend :5196 foreground). Stop: `./DellPowerScale/scripts/stop_all.sh`.
- Backend tests: `cd DellPowerScale/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPowerScale/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8023`. Trace endpoint is `GET /api/namespace` returning `NamespaceResponse`.

Key points beyond the chassis-twin pattern:

- **Namespace model shapes** (`models.py`): `ClusterAnatomy` / `ClusterRegion` / **`NamespaceState`**. `RegionKind` is NAS-specific: `node · media · protocol · interconnect · namespace · management`. `NamespaceState` carries `nodes` (4→6), `capacityTb`, `usedPercent`, `rebalancing`, and the two hero fields — **`namespaces`, which exists to be 1** (this twin's `droppedPackets`), and **`migrationsRequired`, which exists to be 0**.
- **Namespace trace** (`engine.py`, pure — AST-checked): phase order `off→form→stripe→serve→fill→addnode→rebalance→served` never regresses. Signature invariants (`test_engine.py`): **one namespace at every step and every cluster size**; **growing requires no migration** (`migrations_required == 0` across the expansion); **capacity grows with nodes, not with planning** (`capacityTb` jumps only at `addnode`; `usedPercent` falls as a consequence, nothing deleted or moved); **service continues during rebalance** (expansion is a background task, not an outage); **all nodes serve all protocols** (no "NFS head"); **nodes are never partitioned for placement** (striping spans the cluster); **rebalancing is the longest stage** (unique max `cycleCost` — the honest price of never migrating). The trace deliberately *lacks* the steps conventional NAS would need: no "provision a volume", no "volume full", no "migrate".
- **Geometry carries the lesson** (`anatomy.py`, stylized 100×60): a protocol band on top, six identical node+media pairs, the interconnect band (deliberately not full-width), and the **`namespace` region as the only shape spanning every node** — pinned by `test_the_namespace_spans_every_node`, which also asserts nothing else does. `ClusterView.tsx` draws the namespace as one continuous glowing band and a node-to-node mesh only while `rebalancing`.
- **Catalog (10 categories) and use cases (3) are backend data**: node tiers (all-flash/hybrid/archive), OneFS, protocols, erasure-coding protection, tiering, cluster networking, scale limits/node pools, snapshots/replication, security/immutability, management/AIOps; use cases are a media archive that can never go offline, genomics with multi-protocol access to the same files, and an AI training corpus (cross-referencing DellExascale). `test_catalog.py` enforces resolvable ids as elsewhere.
- Copy spells out NAS vocabulary (OneFS, namespace, striping, erasure coding, node pool, SmartPools-style tiering, multi-protocol) on first use; the anatomy page carries Dell OneFS `sources`; the anatomy overview is authored at all five reading levels. Capacities/timings illustrative. Also referenced by `CustomerSetup/McLarenRacing/` (its file tier — the row that was a spec link until this twin was built).
