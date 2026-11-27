# DellPrivateCloud — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## DellPrivateCloud — disaggregated-infrastructure digital twin (nineteenth component)

Same architecture, applied to **Dell Private Cloud** — compute, storage, and networking pooled and scaled separately under one control plane, with the hypervisor as a swappable layer (VMware, Red Hat, Nutanix from February 2026, Microsoft). **The direct counterargument to the VxRail twin, and meant to be read alongside it.** See `DellPrivateCloud/README.md`.

```
DellPrivateCloud/backend/   app/{models,anatomy,engine,catalog,usecases,main}.py + tests/
DellPrivateCloud/frontend/  src/{api,types}.ts, App.tsx, components/{StackView,AnatomyPage,CatalogPage,UseCasePage,CloudControls,CloudCounters}.tsx
DellPrivateCloud/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./DellPrivateCloud/scripts/start_all.sh` (backend :8025 background, frontend :5198 foreground). Stop: `./DellPrivateCloud/scripts/stop_all.sh`.
- Backend tests: `cd DellPrivateCloud/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellPrivateCloud/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8025`. Trace endpoint is `GET /api/cloud` returning `CloudResponse`.

Key points beyond the chassis-twin pattern:

- **The one idea is optionality, not a physical property.** Hyperconvergence (the VxRail twin) fused compute and storage and bought real simplicity with that coupling — paid for in fixed scaling ratios and in a software stack you are married to for the life of the estate. Disaggregation un-buys the coupling and keeps most of the simplicity, because one control plane now does what the fused node used to. Worth stating honestly in any edit: the idea was never clever, hyperconvergence won for a decade because crossing a network to reach storage cost more than keeping drives local, and what changed is that the interconnect got fast enough.
- **Cloud model shapes** (`models.py`): `CloudAnatomy` / `CloudRegion` / **`CloudState`**. `RegionKind` is stack-specific: `controlplane · workload · hypervisor · compute · storage · network · fabric`. `CloudState` carries `computeUnits`, `storageTb`, `hypervisorsActive`, `workloads`, **`controlPlanes`** (exists to be 1) and **`workloadDowntimeSeconds`** (exists to be 0).
- **Cloud trace** (`engine.py`, pure — AST-checked): phase order `off→pools→control→install→deploy→run→growstorage→switch→mixed` never regresses. Signature invariants: **compute and storage scale independently** (storage doubles, compute untouched — the direct contrast with VxRail, where a node brings processors whether or not anyone wanted them); **nothing scales that was not asked for** (the stricter form — each resource may change only in phases that exist to change it, so coupling would surface as a quantity moving in an unrelated step); **one control plane regardless of hypervisor count** (otherwise "we support both" means "we will sell you both problems"); **the workloads never notice** (zero downtime, constant workload count through both the expansion and the migration); **the hypervisor is a choice, not a foundation** (no hypervisor present on every step; acquiring a second moves nothing beneath it); **the control plane precedes any hypervisor**; and **cross-hypervisor migration is the longest stage** — stated honestly, since the claim is that switching is possible without an outage, not that it is quick.
- **Geometry** (`anatomy.py`, stylized 100×66 layered stack): `test_the_hypervisors_are_interchangeable_slots` requires four identical slots on one row (a diagram drawing one larger would pick a winner on the customer's behalf); `test_the_pools_are_three_separate_columns` requires compute/storage/network to be disjoint peers, because on a hyperconverged diagram they would be one box; `test_the_stack_is_layered_top_to_bottom` pins control plane over workloads over hypervisors over pools.
- **`StackView.tsx` draws unused hypervisor slots dimmed rather than hidden** — the empty slots *are* the product, since an option not taken is still an option — and draws three separate connectors from the three pools, because they are three separate purchases. Keep both behaviors if you touch the component.
- **Catalog (8 categories) and use cases (3)**: architecture first (it determines whether the later decisions stay decisions), then hypervisor, control plane, the three pools, workloads and migration, operations and consumption. Use cases: an estate that wants the option to leave without leaving yet, a business whose data grows and whose compute does not, and a platform team running VMs and containers forever.
- Copy spells out private-cloud vocabulary (hyperconverged, disaggregated, three-tier, hypervisor, control plane, live migration, lock-in) on first use, and is deliberately even-handed: it does not argue against VMware (staying is a good decision; having no alternative is not), it presents cross-hypervisor migration as slow and real, and it notes that licensing arithmetic drives more hypervisor decisions than technical merit does. Counts/timings illustrative.
