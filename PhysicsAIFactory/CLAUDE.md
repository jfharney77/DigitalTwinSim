# PhysicsAIFactory — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsAIFactory — AI Factory capstone simulator (physics suite, file 10 §9)

The capstone of the physics suite: **"stand up an AI factory"** — one
integrated dashboard over compute, fabric, data, facility, resilience, and
cost, built from `physics_specs/10-additional-products.md` §9. The spec
wanted a grand scenario spanning the eight per-spec physics apps. It was
built before them (they have since shipped; see the suite table below) and
still sits the exam alone: every subsystem is a
first-order aggregate (one efficiency number per block, honestly labeled),
and the `Scenario` shape is the interface the per-product engines could
later feed. What it genuinely owns is the couplings.

```
PhysicsAIFactory/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsAIFactory/frontend/  src/{api,types,level}.ts, App.tsx, components/{FactoryView,Headline,BuildPanel,StripCharts,LevelControl}.tsx
PhysicsAIFactory/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsAIFactory/scripts/start_all.sh` (backend :8046 background, frontend :5219 foreground). Stop: `./PhysicsAIFactory/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsAIFactory/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsAIFactory/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8046`. `POST /api/simulate` takes a Scenario (compute/fabric/data/facility/resilience/cost blocks + a TrainingJob + timed events), returns Validation[] + hour-tick SimState[] trace + LogEntry[] + Summary; `GET /api/simulate` runs the default 8-rack factory (CustomerSetup-style liveness GET).

Key points beyond the R760Thermal pattern it copies:

- **Six headline instruments are the product**: tokens/s, facility MW, PUE, **GPU-idle-due-to-data %** (the hero counter), $/Mtok, and time-to-first-token. The trace covers the whole arc procure → install (~2 h/rack, the Colossus arithmetic) → bring-up → ramp → steady, so TTFT is real dead capex time, not a label.
- **Identities as pytest** (`test_engine.py`): power balance every tick (gpu+fabric+storage+other = IT; facility = IT × PUE; **budget is a wall** — the engine sheds GPU clocks so facility sits exactly on the ceiling, warm-day event included); **starvation is emergent** (halve storage below demand → idle % rises to the shortfall and tokens/s falls proportionally — the GPU twin's memory-bound roofline, factory-sized); **checkpoint economics is emergent** (failures arrive on deterministic MTBF arithmetic — Meta's Llama-3 cadence — and literally rewind the token counter to the last checkpoint; the 5/60/480-min Goldilocks test pins the interior Young/Daly optimum).
- **The cap acts through the clock (DCI-084).** `facility.cap_mode` is `"clock"` by default: the engine solves the clock fraction that fits the budget (power goes as clock^2.5, speed as `1/((1 − m)/clock + m)`), holds the offered work, and sheds utilization only under the 0.5 clock floor. `"utilization"` is the engine before the clock, pinned by digest in `tests/test_clock_cap.py`; do not change that path. `app/dvfs.py` is a copy of two helpers in `PhysicsCompute/backend/app/pace.py`, and the same test file fails if the copies, the exponent or the memory-bound default drift. Lab 2 was re-authored for it (40-rack start, par $2.29); the balancer still refuses any capped build (`MODEL.md`).
- **No randomness, ever**: failures come from MTBF division, not dice — same purity rule (AST-checked) as every twin; the playback clock lives in `App.tsx`.
- **The map is a coupling graph, not a floorplan** (`anatomy.py`, 100×60): ops strip on top, compute–fabric–data on the work row with `test_the_fabric_sits_between_compute_and_data` pinning the fabric physically between them, and power/cooling/resilience on a facility row that `test_the_facility_row_underlies_everything` keeps beneath the blocks it feeds. `FactoryView.tsx` paints blocks by the engine's `regionStatus` and draws the rack grid sized by the scenario.
- **Constants discipline**: several constants are arithmetic on public reporting with the sum shown in the `source` field (Colossus 1,500 racks / 122 days; Llama-3 405B's 419 interruptions / 16,384 GPUs / 54 days → ~50k h MTBF; the ~200 tokens/s per GPU is an illustrative round number, since model-card arithmetic gives ~140 per H100); everything else is a labeled estimate. Honest footnote lists what's not modeled (parallelism, sub-aggregate anything, real prices; sub-hour losses round to the 1 h tick).
- Reading levels 1/3/5 on the overview, guided-scenario narration, and explain entries via the shared `leveling.py`; validation panel computes the Young/Daly optimum for the current build. Cross-links in the app footer to XE9712, SN6000, Quantum-X800, IR7000, Exascale, and GPU.
- **Curtailment (DCI-295).** `curtail` / `end-curtail` events with `SimEvent.notice_min` and `method` (`clock`, `shrink`, `stop`), both left off the wire at their defaults. The engine reads `curt` only while a request is in force, so a run without the event is unchanged: clock swaps the budget for the target in DCI-084's solve; shrink parks GPUs at idle draw and charges a restart each way; stop idles everything. `SimState.curtailment`, `Summary.curtailment` and `SimResponse.curtailment` are absent without the event. `app/curtail.py` (pure) holds the per-GPU closed forms and `report`, which runs the engine once per method; `frontend/src/components/CurtailPanel.tsx` draws it (wording in `src/curtail.ts`, fixture `test/fixtures/curtail.json` kept by `tests/test_curtail.py`, `REGEN_FIXTURES=1`). Guided scenarios `the-utility-calls` and `the-utility-calls-deep`, Explain entry `curtailment`. The request is a fraction of facility MW, so the engine's figures sit a little off the per-GPU table (README).
