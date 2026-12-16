# DellPowerProtectOne — one-control-plane digital twin

Same architecture as the other twins in this repo, applied to **Dell
PowerProtect One**, launched at Dell Technologies World in May 2026: a
platform that puts **PowerProtect Data Manager** (the software that
inventories assets, holds protection policies and schedules jobs) and
**PowerProtect Data Domain** (the deduplicating protection storage those jobs
write to) under a single control plane for policies, assets and operational
workflows.

The one idea: **one control plane.** The trace is the life of a protection
*policy*, not of the data. Assets are added, a policy is written once, saving
it creates its storage unit, jobs run, another vendor's backup tool is given a
DD Boost target on the same store, and the policy is later watched, edited and
carried through an update. `controlPlanes` exists to be 1 and
`manualHandoffs` exists to be 0 (the model refuses any other value). Beside
them every step carries a counterfactual for the same job on separately
deployed products: 2 consoles and, by the end, 6 hand-offs.

It is distinct from its neighbours. `DellPowerProtect/` follows the data
across an air gap into a vault and back. `PhysicsDataDomain/` does the dedupe
arithmetic. `DellCyberDetect/` asks which copy is clean. `DellCloudIQ/`
watches a whole estate. None of that is retold here; this twin counts consoles
and hand-offs.

**What one window costs** (`backend/app/window.py`, `GET /api/update-window`,
shown on the trace's `update` step). One click updates both halves in one
window as long as the two together. A window can be hidden from a policy only
if `W <= R - d`: recovery point objective minus one job's run, started as a run
ends (proof in the module docstring). With the illustrative mix (300 hourly
policies with a 90-minute objective and 20-minute jobs, 100 four-hourly, 50
daily) a 45-minute and a 30-minute window can each be placed between jobs, and
the single 75-minute window cannot: its best start, 01:00, still misses all 300
hourly policies once. If jobs are instead spread evenly over their periods, no
start time helps and even the 45-minute window misses 75 jobs on average. Dell
publishes no update duration for PowerProtect One and does not say whether jobs
wait or fail, so every time here is an estimate and "no job starts inside the
window" is the model's assumption. For Data Manager alone, Dell's upgrade
article says the update stops and removes most running jobs
(<https://www.dell.com/support/kbdoc/en-ca/000323604/powerprotect-data-manager-upgrade-best-practices-and-recommendations>,
read through a summary).

**How deep the history is after the retention edit** (`backend/app/history.py`,
`GET /api/history`, TI-087, shown on the trace's `change` step). One copy a day,
each carrying the retention of the rule it was written under. Extending 30 to 60
days leaves 30 copies until day 30 and reaches 60 days only on day 60. Also
extending the copies already written (a second button) reaches it on day 30;
nothing reaches it sooner, since older copies are gone. The reverse edit holds 60
copies until day 30 and falls to 30 on day 60. **Assumption:** the policy edit
applies to new copies only. The Data Manager 19.22 Administrator Guide, read in a
copy (<https://manuals.plus/m/b641e2060a6a786d0b3b1006491eed2201c5b3aed74d1d89157e5fcf6c35ebea.pdf>),
does not say either way. Data Manager does let an administrator edit the
retention of selected copies
(<https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.15_ag/edit-the-retention-period-for-backup-copies?guid=guid-a3c67dff-7a70-4681-9606-de135053c70c&lang=en-us>,
read through a summary). Nothing read describes PowerProtect One. The strip
counts copies, not deduplicated capacity.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,window,history,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PlatformView,AnatomyPage,
           CatalogPage,UseCasePage,PolicyControls,PolicyCounters,WindowPanel,RetentionStrip,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8057 background, frontend :5230
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8057` (`API_TARGET` overrides).
  Trace endpoint is `GET /api/policy` returning `PolicyResponse` (the trace
  plus the `seams` list the counterfactual is computed from). Pages: `/`
  (trace), `#anatomy`, `#components`, `#usecases`, `#tour`, with
  `#phase=<name>` / `#step=N` deep links and `#tour/<stepId>`.

## The trace

Phase order, one step each, never regressing:

`racked → setup → identity → assets → policy → provision → protect → open →
watch → change → update → steady`

Invariants, all in `backend/tests/test_engine.py`:

- **One control plane.** `controlPlanes` is 0 while the appliance is dark and
  1 on every step after; `consolesTouched` never exceeds 1; the control-plane
  region is lit on every powered step.
- **No manual hand-off, ever.** `manualHandoffs == 0` on every step, and
  `PolicyState` rejects any other value (also 2 control planes).
- **The counterfactual is computed.** `SEAMS` in `engine.py` lists six places
  where a separately deployed Data Manager and Data Domain meet; `cfHandoffs`
  is the number crossed by the current phase, and the test recomputes it. The
  dashed second console on the map lights on exactly the steps that cross
  one. Three phases (assets, policy, protect) cross none, and a test pins
  that so the comparison is not rigged.
- **The policy provisions its own storage.** `storageUnits` goes 0 → 1 in the
  step after the policy is written, with orchestration, storage and the
  control plane all lit. No storage exists before a policy asks for it, and
  nothing is protected before a policy has run.
- **The first full backup is the unique longest stage.** One console shortens
  configuration, not data movement, and the counterfactual spends the same
  hours.
- **Open storage.** In `open`, a third-party tool writes through DD Boost
  with no orchestration region lit; every write in the trace passes through
  DD Boost.
- **A policy change is one edit.** `policyRevision` 1 → 2 with storage units
  and protected assets unchanged. The update step changes nothing the policy
  built.

## The map

`anatomy.py`, stylized 100×66, read top to bottom in the order a decision
travels: the dashed second console, the control plane, its three services
(identity, dashboard, licence and updates), the two engines, and along the
bottom the things that write to the store. Pinned in
`backend/tests/test_anatomy.py`:

- exactly one region spans both engines, and it is the control plane;
- nothing is drawn in the gap between the engines (a hand-off is not a place);
- the ghost console covers the storage column only and is narrower than the
  control plane;
- the two storage units are drawn identically (one serves a policy, one a
  third-party tool);
- DD Boost sits between the storage units and everything that writes;
- the third-party tool sits under the storage column, clear of orchestration.

`PlatformView.tsx` derives the control-plane spokes, the storage-unit links
and both write paths from region kinds. The only image is the self-made
schematic `frontend/public/powerprotect-one-control-plane.svg`, credited as
this project's and not a Dell product image.

## Tour

`backend/app/tour.py`, nine beats, levels 1/3/5. Signature step:
`policy-makes-its-storage`, pinned to the `provision` trace step by label.

## Sources and honesty

Facts come from Dell's product page and StorageReview's hands-on review of
May 19, 2026 (which Dell lists as a sponsored review), with ITPro and
TechRadar pieces that are sponsor content created with Dell. URLs are in the
anatomy `sources`.

- **Dell's claims are labelled as Dell's**: 50% less management overhead
  (internal analysis, October 2025), 75% less deployment time (internal
  analysis, April 2026), 75:1 typical data reduction (internal testing and
  telemetry, December 2025).
- **The six hand-offs are this twin's reading**, from how the two products are
  administered when deployed apart. Dell has published no such count.
- **Not published in the sources used, and not invented here**: appliance
  model numbers and capacities (Dell has a spec sheet; it is not reproduced),
  software-only or cloud forms, a general-availability date, the migration
  path from an existing Data Manager + Data Domain estate, FIPS certificate
  numbers and levels (the review says "FIPS 140/2 for cryptographic
  operations"), and whether compliance-mode retention lock still needs a
  separate security-officer role.
- **Asset discovery** is described from Data Manager; the review says only
  that assets are added before a policy is assigned.
- **Limits stated in the copy**: a third-party backup tool keeps its own
  console for its own jobs, and one control plane is one thing to secure.
- The 240-asset estate, the 30 → 60 day retention change and all timings are
  illustrative.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
