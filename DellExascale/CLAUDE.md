# DellExascale — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellExascale — parallel-storage digital twin (thirteenth component)

Same architecture, applied to **Dell Exascale Storage** + the **Lightning File System** (the production form of Project Lightning: a separate parallel file system, a Tier 0 beside PowerScale, not pNFS on OneFS. PowerScale's own pNFS with Flex Files layouts is a distinct option, and the 6x claim belongs to it versus NFSv3. Exascale, announced at GTC in March 2026, has three personalities today: PowerScale, ObjectScale and Lightning, with PowerFlex block targeted for 1H 2027. Dell claims up to 6 TB/s of reads per rack). The twist versus PowerStore/PowerMax: those move every byte through a controller, and that controller's ceiling is the system's. A parallel file system refuses that — the client asks the metadata server *once* where the stripes live, then reads straight from every data server at once. See `DellExascale/README.md`. Grounded in Dell's Lightning blog, Blocks & Files' Project Lightning coverage, StorageReview's GTC 2026 report, and Dell's March 2026 GTC announcement.

```
DellExascale/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellExascale/frontend/  src/{api,types}.ts, App.tsx, components/{PlatformView,AnatomyPage,CatalogPage,UseCasePage,DataControls,DataCounters}.tsx
DellExascale/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellExascale/scripts/start_all.sh` (backend :8011 background, frontend :5184 foreground). Stop: `./DellExascale/scripts/stop_all.sh`.
- Backend tests: `cd DellExascale/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellExascale/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8011`. Trace endpoint is `GET /api/datapath` returning `DataResponse`.

Key points beyond the chassis-twin pattern:

- **Parallel-storage model shapes** (`models.py`): `PlatformAnatomy` / `PlatformRegion` / **`DataState`**. `RegionKind` is data-path-specific: `client · fabric · metadata · dataserver · media · protocol · management` — `test_anatomy.py` asserts `kinds == EXPECTED_KINDS`, exactly one metadata server, four same-size dataserver+media pairs, and all three protocol engines (`protocol-file`/`-object`/`-block`). `DataState` carries `throughputGbps`, `dataServersStreaming` (0–4), and `layoutHeld`.
- **Data-path trace** (`engine.py`, pure — AST-checked): phase order `idle→mount→layout→stripe→feed→checkpoint→tier→steady` never regresses. Signature invariants (`test_engine.py`): **metadata leaves the data path** — the `metadata` region is absent from every phase in `BULK_PHASES` and active in *exactly* `{mount, layout}` (this is the twin's whole reason for existing); **layout precedes data** and is never lost mid-job; **throughput requires fan-out** — nonzero throughput implies all four servers streaming, zero servers implies zero throughput; data servers light in lockstep each with its media; peak ≥48,000 Gbps (~6 TB/s); the **checkpoint burst has the longest dwell** (`cycle_cost` is screen time, not seconds). Its duration is `CHECKPOINT_TB * 8 / CHECKPOINT_WRITE_GBPS`, rounded up, plus `CHECKPOINT_COMMIT_SECONDS`; later `elapsed_seconds` follow from it. The write rate is an estimate (no Dell write figure found), and no prose names the number of seconds.
- **Geometry carries the lesson** (`anatomy.py`, stylized 100×72 left→right path): clients, fabric, then the metadata server drawn *above* the data-server band with `test_anatomy.py::test_metadata_sits_off_the_data_path` pinning `mds.y + mds.h <= server.y`. Data servers run down the middle with their NVMe; the file/object/block protocol engines line the bottom. Only visual is the credited schematic `frontend/public/exascale-path.svg`.
- **Catalog (10 categories) and use cases (3)**: platform (Exascale rack / PowerScale cluster), parallel file systems (Lightning, and PowerScale pNFS as option `par-pnfs`, + MDS and Flex Files), data servers, media, object (ObjectScale), block (PowerFlex, planned), client access (GPUDirect; standards-based pNFS on the PowerScale path), storage fabric, management (+ CloudIQ AIOps), validated designs and residencies. Use cases: feeding an eight-rack AI factory, an HPC centre replacing a legacy parallel FS, consolidating three storage silos.
- Copy spells out parallel-storage vocabulary (pNFS, layout, stripe, Flex Files, MDS, OneFS, GPUDirect, RDMA, incast, tiering) on first use. Bandwidths/timings illustrative.
