# DellCloudIQ — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellCloudIQ — CloudIQ / Dell AIOps observability twin (ninth component)

Same architecture, applied to **CloudIQ** — Dell's cloud-native **AIOps observability SaaS** (renamed APEX AIOps Infrastructure Observability in 2024, then **Dell AIOps** in 2025). The big twist: this is **software, not a box**, so both metaphors are adapted the way the iDRAC twin did. The shared "anatomy" is a **platform architecture diagram** (the telemetry-to-insight pipeline, laid out left→right), and the "power-on trace" is the **lifecycle of a batch of telemetry becoming an actionable insight**. See `DellCloudIQ/initial_spec.md`. Grounded in Dell's AIOps product page + support docs (Secure Connect Gateway, AIOps Collector); researched via web search.

```
DellCloudIQ/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellCloudIQ/frontend/  src/{api,types}.ts, App.tsx, components/{PlatformView,ArchitecturePage,CatalogPage,UseCasePage,PipelineControls,PipelineCounters}.tsx
DellCloudIQ/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellCloudIQ/scripts/start_all.sh` (backend :8007 background, frontend :5180 foreground — the next free ports after the 8005/5178 and 8006/5179 collisions among the earlier twins). Stop: `./DellCloudIQ/scripts/stop_all.sh`.
- Backend tests: `cd DellCloudIQ/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellCloudIQ/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8007`. The trace endpoint is `GET /api/pipeline` (not `/api/poweron`), returning `PipelineResponse`.

Key points beyond the R760/iDRAC pattern:

- **Renamed, SaaS-domain model shapes** (`models.py`, wire-compatible with the hardware twins so the frontend/tests carry over): `PlatformMap` (was `ChassisAnatomy`), `PlatformRegion` (was `ChassisRegion`), `PipelineState` (was `PowerOnState`). `PipelineState` swaps the hardware `powerWatts`/`fanPercent` telemetry for the CloudIQ metrics `progressPercent` (0→100) and `healthScore` (0–100), plus `dataPoints`.
- **`RegionKind`** is an AIOps-pipeline set: `source · gateway · ingest · analytics · security · insight · assistant · action`. `test_anatomy.py` asserts every kind is exercised, exactly one `gateway` and one `assistant`, and ≥2 `source` families. The "anatomy" is a **left→right architecture diagram** (100×58): monitored systems (telemetry in) → Secure Connect Gateway → cloud ingest → ML analytics + cybersecurity → insights/AIOps Assistant → notify (insights out); `PlatformView.tsx`'s orientation labels are "TELEMETRY IN" / "INSIGHTS & ACTIONS OUT" rather than FRONT/REAR.
- **Pipeline trace** (`engine.py`, pure — AST-checked): phase order `idle→collect→transmit→ingest→analyze→detect→surface→assist→notify` never regresses; the **ML `analyze` stage is the single longest** (`cycleCost` max, UI dwells). Signature behavior enforced in `test_engine.py`: `healthScore` starts at 100 (idle), dips below 100 at/after `detect`, and the final step recovers (above the low-water mark, below 100); `progressPercent` is monotonic 0→100; and **telemetry flows one way** (first `transmit` precedes first `surface`). No power/watts here at all.
- **Capabilities, not a bill of materials** (`catalog.py`, 10 categories): monitored systems, connectivity (SCG/Collector/SupportAssist/direct), health, capacity, performance, cybersecurity, sustainability, AIOps Assistant, integrations, access & licensing — each mapped to a diagram region via `regionIds`. Use cases (3: prevent a capacity shortfall, find a noisy-neighbor performance anomaly, watch cybersecurity posture) list *capabilities used* rather than parts (the UI drops the qty column); `test_catalog.py` enforces resolvable ids as elsewhere.
- Copy spells out AIOps/observability vocabulary (telemetry, Secure Connect Gateway, AIOps Collector, SupportAssist, Health Score, anomaly detection, noisy neighbor, capacity forecasting, ITSM/ServiceNow, AIOps Assistant / Infrastructure Context Awareness) on first use; the architecture page carries Dell `sources`. No product images ship (the `photo` field is optional/null; `test_anatomy.py` only requires credit when a photo is present). Counts/timings/Health-Score are illustrative.
- **Days to full** (`#capacity`, DCI-183): `app/capacity.py` is pure and carries its own seeded generator (`random` is banned from engines); `app/capacity_view.py` holds the prose. The same numbers are recomputed by `tools/cloudiq_capacity_tables.py`, which imports nothing from the app; change a constant and update both, plus `spec_capacity.md`. Run-out sits below alpha, not at it, and the copy must keep saying so. The pipeline trace and Health Score are untouched.
