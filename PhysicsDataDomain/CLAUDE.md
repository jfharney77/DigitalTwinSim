# PhysicsDataDomain — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsDataDomain — dedupe physics simulator (expansion roster #4)

The physics-suite treatment of **PowerProtect Data Domain** — a
physics-grade deep dive on variable-length deduplication, from
`physics_specs/10-additional-products.md` product #4, on the
R760Thermal template (scenario → trace, pure engine, constants
discipline). Companion to the narrative `DellPowerProtect/` twin (the
vault; this is the arithmetic inside the appliance) and to
`DellCyberDetect/` (the entropy bridge: ransomware's high-entropy writes
are this app's smoke-alarm scenario, read from the ingest side).

```
PhysicsDataDomain/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsDataDomain/frontend/  src/{api,types,level}.ts, App.tsx, components/{PipelineView,CapacityChart,DatasetPanel,Instruments,StripCharts,LevelControl}.tsx
PhysicsDataDomain/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsDataDomain/scripts/start_all.sh` (backend :8042 background, frontend :5215 foreground). Stop: `./PhysicsDataDomain/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsDataDomain/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsDataDomain/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8042`. **Scenario-driven**: `POST /api/simulate` takes a `Scenario` (appliance, dataset {full TB, daily change %, entropy}, retention, timed events — `enable-host-encryption`, `ransomware-start`, …) and returns Validation[] + day-by-day SimState[] + LogEntry[] + Summary; `GET /api/simulate` runs the "thirty fulls" default. Other endpoints: `/api/anatomy`, `/api/constants`, `/api/appliances`, `/api/presets/datasets`, `/api/scenarios`, `/api/explain`, `/api/levels`.

Key points beyond the twin pattern:

- **The one idea: the dedupe ratio is emergent, never configured.** `engine.py` (pure — AST-checked, `random` banned) keeps a capacity ledger — current image + a history window of stranded old versions, GC popping expired generations — and the house identity is **capacity conservation every day**: `physical(t) = physical(t−1) + (novel − reclaimed)·(1+overhead)`, with `ratio = logical ÷ physical` its quotient (`test_capacity_conservation_every_day`). The no-events run matches its own closed form exactly: `physical = (1+ovh)·(full/cf)·(1+(retained−1)·c)`.
- **Signature invariants** (`test_engine.py`): ratio grows with retention (generational dedupe); host-side encryption (fresh session keys) collapses it to ~1:1 while **static** high-entropy data still dedupes but won't compress — the honest distinction; the spec's three scenarios are acceptance tests: 30 dailies land under 2× the first backup's footprint, the encrypted-source day-30 event breaks the capacity curve >10× and fills the 2.1 PB flagship mid-run, and the **entropy of today's changed data** alarms within 2 days of ransomware while the capacity trend-break arrives weeks later (`alarm_day < capacity_notice`, computed in-test). Ingest is the lowest of three ceilings (disk lookups, sequential writes, Dell's DD Boost maximum); the lookup model is the published Summary Vector + locality cache design (FAST 2008), derived and checked in `MODEL.md` (DCI-053), and the backup window grows with the age of the chain at fixed RAM. GC starts exactly at day retention+1.
- **The anatomy is the ingest path**, left→right (streams → DD Boost → chunker → fingerprint index above the container store → cleaning), pinned by `test_the_pipeline_reads_left_to_right`; the engine's `region_load` keys match the map ids every day. `PipelineView.tsx` draws today's bytes as one band that narrows at Boost (dedupe) and at the chunker (compression), from `todaysUniqueLogicalTb` / `todaysStrandedTb` via `src/streamBands.ts` (DCI-051) — on a quiet estate almost nothing flows past Boost, which is the pitch. The DD6410 adds licensed capacity: full at the licence, `add-licence` / `add-shelf` events (DCI-052).
- **Constants discipline**: every constant and all three appliances carry units + `source`, estimates flagged (capacities follow the DD family data-sheet classes via the PowerProtect twin; drive counts, disk rates, index RAM and the compression curve are labeled estimates). Validation warns-don't-blocks (capacity forecast, encrypted source, index pressure); the only error is a first full that can't physically fit. Presets pass their own hard rules.
- Reading levels 1/3/5 authored on the anatomy overview, all five guided scenarios, and all five explain entries via the shared `leveling.py` (byte-for-byte); resolution in `main.py` only.
- **Cleaning schedule and Retention Lock (DCI-294)**: opt-in, on its own routes (`GET /api/cleaning`, `POST /api/cleaning/simulate`, `#cleaning=<id>`), through `engine.simulate_cleaning(scenario, CleanPolicy)`. `simulate()` and `/api/simulate` must stay byte-identical: the policy is never a `Schedule` or `SimState` field, because Learn, the labs and the goldens pin those. The ledger identity and the closed forms are in `tests/test_cleaning.py`; models and reusable arithmetic in `app/cleaning.py`, prose and sources in `app/cleaning_presets.py`.
