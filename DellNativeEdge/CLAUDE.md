# DellNativeEdge — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellNativeEdge — edge-orchestration digital twin (twenty-fourth component)

Same architecture, applied to **Dell NativeEdge** — Dell's edge operations software platform (2023; 2.0 in 2024; renamed Dell Distributed Private Cloud in May 2026), managing estates of servers, gateways, workstations, and desktops deployed outside any datacenter. Built post-loop from `DellNativeEdge/initial_spec.md` (iteration 1's spec). Like CloudIQ, the subject is **software**, so both metaphors adapt: the "anatomy" is a platform architecture diagram and the "power-on trace" is the **zero-touch onboarding of one site** — sealed crate to managed estate. The one idea: **nobody touches the device** — the device wakes, proves cryptographically that it is the machine Dell built, and asks the Orchestrator what to become; **`operatorActions` exists to be 1** (power and a network cable) and never increments again. See `DellNativeEdge/README.md`.

```
DellNativeEdge/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,main}.py + tests/
DellNativeEdge/frontend/  src/{api,types,level}.ts, App.tsx, components/{PlatformView,ArchitecturePage,CatalogPage,UseCasePage,OnboardControls,OnboardCounters,LevelControl}.tsx
DellNativeEdge/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellNativeEdge/scripts/start_all.sh` (backend :8014 background, frontend :5187 foreground — the ports the spec reserved). Stop: `./DellNativeEdge/scripts/stop_all.sh`.
- Backend tests: `cd DellNativeEdge/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellNativeEdge/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8014`. Trace endpoint is `GET /api/onboard` returning `OnboardResponse`; pages hash to `#architecture` / `#capabilities` / `#usecases` (CloudIQ style).

Key points beyond the CloudIQ pattern:

- **Estate model shapes** (`models.py`): `PlatformMap` / `PlatformRegion` / **`OnboardState`**. `RegionKind` is estate-specific: `endpoint · network · identity · orchestrator · blueprint · catalog · policy · observability`. `OnboardState` carries `endpointsOnline` (0 → 4), **`operatorActions` (0 → 1, then frozen — the hero counter)**, `trustEstablished` (bool, monotone), and `progressPercent` (0 → 100).
- **Onboarding trace** (`engine.py`, pure — AST-checked): phase order `crated→power→attest→onboard→provision→blueprint→workload→managed` never regresses. Signature invariants (`test_engine.py`): **exactly one human action** (`operatorActions` 0 before `power`, 1 there, 1 forever); **nothing runs before trust is established** (no endpoint online, no workload phase reached — zero-touch without attestation is just an unauthenticated machine on your network); **trust is never revoked mid-sequence**; **the Orchestrator is never the thing being onboarded** (excluded from `endpointsOnline`); **the estate scales in lockstep** (endpoints light as a set); **attestation is the longest stage** (unique max `cycleCost` — the security step dwelt on, not skipped); the final step lights the entire platform (managed means the loop is closed).
- **Geometry carries the lesson** (`anatomy.py`, stylized 100×58 left→right): `test_the_endpoint_band_is_uniform` pins ≥4 identical endpoint regions (an estate is one building block repeated); `test_the_orchestrator_is_central_and_singular` pins exactly one orchestrator, drawn larger than everything and horizontally central; `test_the_estate_is_left_and_the_control_is_right` pins endpoints/WAN/identity strictly left of the Orchestrator and blueprints/catalog/policy/observability strictly right — the axis is the direction of trust. Only visual is the credited schematic `frontend/public/nativeedge-platform.svg`.
- **Catalog (10 categories) and use cases (3) are backend data**: endpoint hardware (PowerEdge XR5610/XR7620 / gateways / Precision workstations), device identity & secure onboarding, the Orchestrator (HA), blueprints, application catalog (Dell/ISV + customer workloads), Zero Trust at the edge, connectivity (intermittent WAN / private 5G), observability & AIOps, edge AI inference, services & validated designs. Use cases: 400 retail branches provisioned by shop managers, a vision model on the line updated without a visit, and a distributed private cloud across a utility's substations. `test_catalog.py` enforces resolvable ids as elsewhere.
- Copy spells out edge-operations vocabulary (zero-touch provisioning, attestation, blueprint, ISV, OT, private 5G, "day 2") on first use; the anatomy overview **and all 8 trace steps** are authored at all five reading levels. Counts/timings illustrative. Referenced by `CustomerSetup/McLarenRacing/` as the trackside edge-management block (representative). Cross-references kept intact: ProMaxPlus (one endpoint of this estate), CloudIQ (the watching half), iDRAC (the same idea, one machine at a time), FortZero (the Zero Trust argument, applied per endpoint).

### Scenario `voucher-missing` (TI-034)

`backend/app/voucher.py`: one of four devices has no voucher loaded, so the rendezvous server has no owner for it. Nothing fails or is quarantined; `operatorActions` stays 1, `centralActions` rises to 1. It uses its own `VoucherState` / `VoucherResponse` shape so the other traces' bytes do not move, and it brings its own map block (`extraRegions`: rendezvous), which the default anatomy must not gain. Unknown, and said so in the UI: what the console shows for the unclaimed device, and Dell's retry delay.
