# DellCircularDesign — guidance for this directory

Loaded when work happens in this directory. The repo-wide rules (purity, reading levels, tours, goldens, smoke tests, static hosting) are in the root `CLAUDE.md`; the sourced and estimated figures are in this directory's `README.md`.

## DellCircularDesign — product-lifecycle digital twin

Same architecture as the other twins, applied to **Dell's circular design and Asset Recovery Services**: one cohort of 5,000 laptops (10,000 kg) through manufacture, service, repair and take-back, and back in as the next cohort's input. Every other twin's trace ends at a steady state; this one closes. `initial_spec.md` is kept as the design record.

```
DellCircularDesign/backend/   app/{models,anatomy,engine,levers,materials,catalog,usecases,tour,viz,leveling,main}.py + tests/
DellCircularDesign/frontend/  src/{api,types,level}.ts, App.tsx, components/{LoopView,AnatomyPage,CatalogPage,UseCasePage,LifecycleControls,LifecycleCounters,LeversPanel,MaterialsPanel}.tsx
DellCircularDesign/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `scripts/dev.sh DellCircularDesign` from the repo root, or `./DellCircularDesign/scripts/start_all.sh` (backend :8024 background, frontend :5197 foreground). Stop: `./DellCircularDesign/scripts/stop_all.sh`.
- Backend tests: `pytest DellCircularDesign` from the repo root, or `cd DellCircularDesign/backend && . .venv/bin/activate && python -m pytest -q`.
- Frontend typecheck and build: `cd DellCircularDesign/frontend && npm run build`. Browser check: `scripts/smoke.sh DellCircularDesign` (add `--keyboard` after touching `LoopView`).
- Vite proxies `/api` to `http://localhost:8024`. The trace endpoint is `GET /api/lifecycle`, returning `MaterialResponse`. `GET /api/materials` and `GET`/`POST /api/levers` are separate answers computed beside the trace; `frontend/static.json` lists the one `POST /api/levers` body the hosted build snapshots.
- Pages: `/` (the trace, with the levers and materials panels under it), `#anatomy`, `#components`, `#usecases`, `#tour` and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a step.

## The trace and what must stay true

Phase order, one step each, never regressing: `materials → manufacture → ship → deploy → serve → repair → extend → recover → sort → reborn`. Model shapes (`models.py`): `LifecycleMap` / `LifecycleRegion` / `MaterialState`. A step carries `massKg`, `recycledInputPercent`, `reusedKg`, `reclaimedKg`, `lostKg`, `yearsInService` and `repairs`.

Each invariant below names the test that asserts it. A change that needs one of these tests edited is a change to the twin's argument, not a refactor.

- **The mass ledger closes, with no tolerance.** `mass_kg` is 10,000 on every step. On `recover`, `sort` and `reborn` (`ACCOUNTED_PHASES`), `reused_kg + reclaimed_kg + lost_kg == mass_kg` exactly; before `recover` all three are 0, because the accounting has not opened. `tests/test_engine.py::test_mass_is_conserved`. This is the IR7000's heat balance applied to matter; do not add a rounding tolerance to make a new split fit.
- **The split is 6,200 reused, 3,350 reclaimed, 450 lost**, and the trace ends on the engine's own constants. `tests/test_engine.py::test_the_split_totals_are_the_documented_constants`.
- **The loss is stated and drawn.** `lost_kg` is above 0 at the end, never falls, and the `loss` region is lit on the `sort` step. `tests/test_engine.py::test_the_loss_is_stated_not_hidden`. A loop that loses nothing is the brochure this twin is not.
- **Reuse comes before reclamation.** More mass is reused than reclaimed, and `refurbish` lights on an earlier step than `reclaim`. `tests/test_engine.py::test_reuse_is_preferred_to_reclaim`.
- **Repair extends service life.** At `recover` the cohort has repairs on the books and more service years (7) than the no-repair baseline (`UNREPAIRED_SERVICE_YEARS`, 4); years stop accruing once recovery starts. `tests/test_engine.py::test_repair_extends_service_life`.
- **The loop closes.** The last phase is `reborn`, it lights the `materials` region the trace started on, and its recycled input (46%) is above step 0's (34%). `tests/test_engine.py::test_the_loop_closes`. The input is never 0: `tests/test_engine.py::test_recycled_input_is_never_zero`.
- **Manufacture is the single longest stage.** `tests/test_engine.py::test_manufacture_is_the_longest_stage`. It is the step each repair avoids repeating.
- **The generic trace rules and purity.** `tests/test_engine.py::test_trace_invariants` and `tests/test_engine.py::test_engine_is_pure`; `levers.py` and `materials.py` are AST-checked too (`tests/test_levers.py::test_module_is_pure`, `tests/test_materials.py::test_module_is_pure`).
- **The map is a loop, not a line.** From `recovery` the edges reach both `materials` (through `reclaim`) and `deployment` (through `refurbish`), `loss` is the only dead end, and the two returns run at different radii so reuse and recycling are not drawn as one path. `tests/test_anatomy.py::test_the_loop_closes_geometrically`, `tests/test_anatomy.py::test_the_loop_returns_to_its_own_beginning`, `tests/test_anatomy.py::test_the_two_returns_run_at_different_radii`. Do not straighten the map into a pipeline for tidiness.
- **The tour's signature beat is `disassembly`**, and its `trace_cursor` is the `recover` step, the first on which the ledger adds up; the script speaks the kilograms the trace carries. `tests/test_tour.py::test_the_signature_step_pins_the_step_where_the_ledger_opens` (by label) and `tests/test_tour.py::test_the_signature_step_lights_recovery_and_all_three_exits`. `Learn/` and deep links key on the id.
- **The materials table closes material by material**, in whole grams, and its columns add up to the trace's three totals. `tests/test_materials.py::test_every_material_closes_in_whole_grams`, `tests/test_materials.py::test_columns_are_the_traces_totals`.
- **The second-pass 46% is derived, not typed.** `levers.second_pass_share` gives it from 3,350 kg reclaimed and the feedstock yield, and the engine reads it from there. `tests/test_levers.py::test_the_typed_46_is_now_derived`; the ranking of the levers comes from the formula, `tests/test_levers.py::test_the_ranking_comes_from_the_formula`.
- **Reading levels.** The overview and all ten trace steps are authored at five levels and the tour at 1, 3 and 5: `tests/test_leveling.py`, `tests/test_tour.py::test_every_script_is_authored_at_one_three_and_five`.
- **Served answers are pinned.** `tests/test_golden.py::test_every_route_matches_its_golden_digest`; an intended change is `python3 scripts/golden.py --accept DellCircularDesign`, committed with the reason.

## Things to know before changing a number

- Masses, percentages and timings are illustrative. The feedstock yield (0.543) is back-solved to reach 46%, and the second-life years are an estimate; the README says so and the levers panel shows both beside the result. Only the cobalt and gold figures in the materials table come from an opened source.
- The `reborn` step's prose says most of the 46% came from the extra years of service. The mass balance in `levers.py` does not support that sentence (service life does not enter `second_pass_share`). It is recorded in the README and left in the trace so the default answer stays byte-identical; fixing the sentence is a golden re-accept and a `Learn/course.js` check.
- `Learn/course.js` quotes this twin's numbers. After changing one, run `pytest Learn`.
- No `CustomerSetup/` page draws this twin. That is not a requirement of the `built` status.
