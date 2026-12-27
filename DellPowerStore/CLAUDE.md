# DellPowerStore — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPowerStore — storage-array digital twin (third component)

Same architecture, applied to the Dell PowerStore all-NVMe storage appliance (2U, **two active-active controller nodes** sharing a 25-slot dual-ported NVMe drive bay). See `DellPowerStore/initial_spec.md` for the full spec.

```
DellPowerStore/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellPowerStore/frontend/  src/{api,types}.ts, App.tsx, components/{ChassisView,AnatomyPage,CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters}.tsx
DellPowerStore/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPowerStore/scripts/start_all.sh` (backend :8002 background, frontend :5175 foreground — ports offset from GPU's 8000/5173 and the R760's 8001/5174 so all three apps run together). Stop: `./DellPowerStore/scripts/stop_all.sh`.
- Backend tests: `cd DellPowerStore/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPowerStore/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8002`.

Key points beyond the R760 pattern:

- **Phase order** is `off→power→boot→drives→cluster→services→online` (no power button — applying AC is the power-on). The PowerStoreOS container-boot step carries the largest `cycleCost`.
- **Dual-node symmetry invariant** (`tests/test_engine.py`): per-node regions come in `-a`/`-b` twins (same kind and size, checked in `tests/test_anatomy.py`), and during the `power`/`boot` phases every lit `-a` region must light its `-b` twin — the nodes bring up in lockstep.
- Region kinds add `nvram` (mirrored write cache; writes acknowledge from both nodes' NVRAM) and `battery` (BBUs that keep the NVRAM drives powered so they persist the write cache themselves on AC loss). Photos are the local `/powerstore1..4.webp` files in `frontend/public/` — tests forbid external photo URLs.
- Copy spells out storage vocabulary (NVRAM, vaulting, active/active, NVMe-oF, Metro Volume) on first use; wattages/timings are illustrative.
- **Line drawings** (`future_enhancements/08`): `backend/app/line_art.py` (pure) holds the geometry of a front and a rear service view redrawn from Figures 1 and 5 of the PowerStore Hardware Information Guide, and yields both the SVG files under `frontend/public/lineart/` and their hotspots. After changing it run `.venv/bin/python -m app.line_art` in `backend/`; `tests/test_line_art.py` fails on a stale file, on anything embedded in the SVG, and on a credit that does not say "Redrawn". Never replace a redraw with Dell's own figure unless `future_enhancements/assets/line_art_requests.md` records a permission.
- **Write-burst lab** (DCI-135): `backend/app/writeburst.py` (pure, closed forms plus a test-only integrator) and `frontend/src/components/WriteBurstLab.tsx` on the use-case page, served by `GET /api/writeburst?rate=&length=`. It reads no trace and must never change one. Every constant is an estimate; do not relabel one as sourced without opening the Dell document. If you change the dial positions (`RATES_GB_S`, `LENGTHS_S`), change `frontend/static.json` to match and re-accept the golden store.
