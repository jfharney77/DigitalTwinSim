# GPU — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## Current state

The app is implemented as a **Python/FastAPI backend + React/Vite/TypeScript frontend**. The spec's three-layer design is split across the wire: the **backend owns the pure deterministic engine**, and the **frontend fetches the full `SimState[]` trace and animates it on its own clock**.

Reference files:
- `GPU/initial_spec.md` — the authoritative design + roadmap (data models, invariants, scope).
- `GPU/gpu-sim.html` — the original single-file reference implementation (inline SVG + vanilla JS). It is the **behavior oracle** — open it in a browser to compare behavior. Not the architecture; see "Oracle vs. spec" below.

### Layout & commands

```
GPU/backend/   app/{models,profiles,mapping,matrices,engine,mlp,anatomy,
               live,live_store,tour,leveling,main}.py + tests/ + tours/lessons/ + sessions/
GPU/frontend/  src/{api,types,level,svgExport}.ts, App.tsx, components/{DieView,MatrixPanels,
               OpPipeline,Controls,Counters,Legend,InfoDot,AnatomyPage,AnatomyView,
               LivePage,LiveViz,GanttStrip,ComparePane,LessonTour,ErrorBoundary,LevelControl}.tsx
GPU/cuda/      twinprobe.cuh, twin-sampler, twin-run, twininject/, lessons/00..07_*.cu, Makefile
GPU/scripts/   start_*.sh, stop_all.sh, prune_sessions.sh, demo_feed.py
```

- Run everything: `./GPU/scripts/start_all.sh` (backend :8000 background, frontend :5173 foreground). Stop: `./GPU/scripts/stop_all.sh`.
- Backend tests: `cd GPU/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd GPU/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8000`; if :8000 is taken (another component's backend, another session), run the backend elsewhere and point Vite at it: `API_TARGET=http://localhost:8010 npm run dev`.
- Two workloads on the simulator page: `matmul` (spec_01–05) and `mlp_step` (spec_06 — an MLP training step as five chained matmuls). The die-anatomy page is the second tab.
- **The wider fleet (2026-08):** beyond the 4060, `profiles.py` carries real dies as data — `H100-SXM` (132 SMs), `B300-Blackwell-Ultra` (160), `RTX-5090` (170), `MI300X` (304 CUs). SM/CU counts match the shipping parts; lanes per SM are *representative* (scope guardrail — the UI is in per-SM dense mode anyway) and the bandwidth ratios order the ridge points like the real parts' FP32/byte figures (5090 > 4060 > MI300X > H100 > B300, pinned in `test_profiles.py`). `anatomy.py` has eight dies (GH100, GA100, AD102, Navi 31, GB200, plus GB300 Blackwell Ultra, GB202/RTX 5090, MI300X), all with five-level overviews. CUDA lesson 07 (`07_bigger_dies.cu`, "the die is a parameter") sizes its grid from `multiProcessorCount`; its guided-tour steps replay representative recordings of the same binary on H100 (132 SMs) and B300 (160 SMs) geometry — `test_smallwins3.py` pins `toursAvailable == 8`.
- GPU is the only component with a spec series past 06: **`spec_07` through `spec_21`** drive the RTX 4060 profile, CUDA live co-browse, the lesson curriculum, per-SM Gantt, diff mode, device-agnostic sessions, mid-kernel streaming, measured roofline, grid sampling, CUPTI injection, lesson tours, and three rounds of small wins. Read the spec before changing anything under `live*.py`, `tour.py`, or `cuda/` — several of them encode invariants the tests enforce. **`spec_22`–`spec_31` are built** (2026-08 review round, in dependency order 22→24→26→23→25→27→28→30→29→31): rectangular M×K×N matmul (`m`/`k_dim`, 0 = square), occupancy model (`block_size`, `Summary.occupancy`, limiter), `llm_decode` workload (`app/llm.py`, KV-cache intensity fall + regime flip pinned), tensor-core mode (`TensorSpec`, `execution="tensor"`, `CoreState "mma"`, `DTYPE_BITS`/fp8/fp4), power model (`SimState.powerWatts`, exact-closure energy ledger, `peak_power_w` calibration), two-GPU NVLink scale-up (`gpus=2`, `exchange` phase, per-profile `Link`), fleet replay (`?asProfile=` remap with structural `placement: measured|modeled` provenance), cross-tab atlas (`die_id` on profiles, `GET /api/atlas` — the snapshot moved 23→24 routes, `#anatomy/<a>/vs/<b>`), reading levels everywhere (registry 8→63 blocks: tour + all region descriptions), and spec_31's hardware-campaign tooling (`make verify-hardware`, `cuda/verify_hardware.py`, `cuda/promote_recording.py` — the capture campaign itself still awaits nvcc). Each spec file carries an appended "Implementation notes" section recording deviations; the suite is at 490 tests.
- **Live CUDA co-browsing (spec_08)** is the third tab (`/#live`): real CUDA runs on the machine's RTX 4060 Laptop GPU (spec_07 profile, 24 SMs) light per-SM tiles from actual `%smid` block placement. The purity split is strict: `app/live.py` is the pure fold (`replay()`, AST-checked in `tests/test_live.py` — no fastapi/time/file imports, ever) and `app/live_store.py` is the only impure edge (stamps time, appends session JSONL under `backend/sessions/`, fans out SSE). Capture tools live in `GPU/cuda/`: `twinprobe.cuh` (header-only; kernels report per-block smid/clock64, host POSTs one JSON event, degrades to stderr offline) and `twin-sampler` (nvidia-smi poller; WSL2 path `/usr/lib/wsl/lib/nvidia-smi`). Recorded sessions replay through the same pure pipeline — keep new live logic in the fold, not the store. Specs 10–18 extended it: `device_info` events size the die per session (spec_12; default stays the 4060's 24 SMs), kernel frames carry normalized `blockSpans` for a per-SM Gantt (spec_10), `kernel_progress` events stream mid-kernel counts with the closing launch authoritative (spec_14 — `test_streaming_converges_to_launch_only_result` pins that), declared sampling scales huge grids to `~` estimates (spec_16 — a contract, distinct from accidental truncation), `measurement` events persist calibrations outside sessions (spec_15 — lesson 06's measured GB/s annotates the sim roofline), CUPTI-sourced events are timing-only and labeled (spec_17 — `cuda/twininject/` + `twin-run`), and `app/tour.py` + `backend/tours/lessons/` serve the GPU-free guided-lesson tour (spec_18 — provenance labels required by `test_tour.py`). Frontend pins/timeline key on `frameKey()` (tMs+kernel+kind), never buffer indices.
- **Specs 19–21 ("small wins" rounds)** finished the live surface — read the spec files before extending it, since much of what a new feature needs already exists: the session API is full CRUD (latest/summary/download/CSV/import/rename/delete, `?limit=` newest-first, a 100k-event cap → 409, batched ingest, `GET /api/live/config` serving the caps as data), `tests/test_smallwins3.py::test_api_surface_snapshot` **pins all 23 `/api` routes by name** (add a route → update that test deliberately), `scripts/demo_feed.py [--all]` demos the whole Live tab GPU-free by replaying golden recordings through real ingest, `make watch-NN` gives save→see, and both sim and replay have keyboard shortcuts (space/arrows/R). Anatomy deep-links to region level (`#anatomy/<die>/<region>`) and has region search; sim settings persist in localStorage; `ErrorBoundary` wraps the anatomy/live tabs; the sessions dir writes its own `.gitignore`. A spec_07–21 changelog table lives in `README.md`.
- **Honest caveat that outlives this note:** `nvcc` has never run on this machine — `twinprobe.cuh`, the lessons, and `cuda/twininject/` have never been compiled. The header↔backend wire contract is what's CI-tested (probe-sample fixtures). First hardware run may need compile fixes; toolkit install is step 0 of `GPU/cuda/README.md`. The first-hardware-run campaign is now a written protocol — `GPU/spec_31_hardware_provenance.md`, rerunnable as `make verify-hardware` in `GPU/cuda/`, with promotion tooling (`promote_recording.py`) and the README's "First hardware run" section — so campaign day is turnkey; the caveat stands until that campaign actually runs.

### Where things live (maps spec's `src/` layout onto the split)

- `model/` → `GPU/backend/app/models.py` (pydantic `GpuProfile`/`Workload`/`SimState`, camelCase JSON) + `profiles.py`.
- `sim/` → `GPU/backend/app/engine.py` (`simulate(profile, workload) -> list[SimState]`, plus `analyze(...) -> Summary` for the roofline read-out) + `mapping.py`. **Keep this pure** — no FastAPI/IO imports, so the trace tests stay fast. Tiling (spec_03): the load/compute/writeback phases repeat per tile; `Workload.tile_size` of `0` or `>=N` means one tile = the whole matrix, which reproduces the original single-LOAD trace exactly (this is why the spec_01 tests still pass). `SimState.tile_row/tile_col/k_tile` carry tile context. Bandwidth model (spec_04): each LOAD stays one state with `stalled=True` and a `cycle_cost` (bytes/`bytes_per_cycle`); the **UI dwells** on costly loads instead of the trace emitting per-cycle states. `analyze()` returns the memory- vs compute-bound `regime` (intensity vs ridge point); it's illustrative, not cycle-accurate.
- `render/` → `GPU/frontend/src/components/DieView.tsx` (profile-driven SVG, painted from `SimState.coreState`) + `MatrixPanels.tsx` (A/B/C grids with tiling overlays). Operands come from `GPU/backend/app/matrices.py` (`make_operands`, deterministic) and ride in the simulate response as `a`/`b`. With tiling, C fills in tile-by-tile, so `MatrixPanels` replays the trace up to the cursor to compute each cell's accumulation depth (not a single global `k`).
- `ui/` → `Controls.tsx` / `Counters.tsx` / `Legend.tsx` / `OpPipeline.tsx` (spec_06 op strip).
- **MLP training step (spec_06)** → `GPU/backend/app/mlp.py`: pure like the engine; chains `engine.simulate()` once per matmul op (stripping per-op idle/done bookends, restamping cycle/mac counters, adding `op_index`/`op_name`/`step_index`), pointwise ops are one flash state, and the numerics are real (per-step `loss` in the response; `tests/test_mlp.py` asserts it strictly falls for the canned seed). `MlpInfo.ops` aligns with `SimState.op_index`; the frontend derives the panel operands and per-op tiling counters from the *display op* (current matmul, or nearest preceding one during pointwise/done).
- **Die-anatomy page** (second tab, deep-linkable via `/#anatomy/<dieId>`) → `GPU/backend/app/anatomy.py` (annotated floorplans of real GPUs as data — regions in a normalized coordinate space, stats, vendor whitepaper/die-shot sources, and per-region `Photo`s served as local files from `frontend/public/photos/` — fetched from Wikimedia Commons and locked by `scripts/fetch_images.py` from `GPU/images.json` into `GPU/photos.lock.json`, never hotlinked, see `docs/IMAGE_PIPELINE.md` — whose `credit` line the UI must always render and must equal the lock's; geometry invariants in `GPU/backend/tests/test_anatomy.py`) + `GPU/frontend/src/components/AnatomyPage.tsx` / `AnatomyView.tsx` (data-driven SVG renderer; new dies are backend data, not frontend code). Layouts are stylized mental models traced from vendor diagrams, not mm²-accurate. **Both pages use the Dell clean-design skin** (light, Roboto, Dell blue) scoped under `.app.dell` + `body.dell-body` in `styles.css` — per the `dell-clean-design` skill: no eyebrow text, no step numbers, no divider rules, no highlighted text, no serifs. Page chrome is light; the die schematic, matrix panels, and anatomy floorplan stay dark — they are the diagrams, and their palette lives in the `:root` vars. Keep new page-chrome styles inside the `.app.dell` scope.
- `app.ts` → `GPU/frontend/src/App.tsx` — composition root; **owns the playback clock** (the `setInterval` lives here, never in the engine).

### Cross-cutting gotcha

`models.py` uses a camelCase alias generator, but `cores_per_sm` would camelize to `coresPerSm` — it has an explicit `alias="coresPerSM"` to match the spec/TS. If you add a field whose camelCase is ambiguous (embedded numbers/acronyms), verify the JSON key matches `GPU/frontend/src/types.ts` by hand.

## Operands on the host (TI-001)

`Workload.operands = "host"` (matmul, one die, not thermal) adds an `upload` state after `idle` and a `download` state before `done`, and `Summary.host` (link cycles, the per-multiply share of B over `reuse_count`, the crossover N). Link figures live in `profiles.HOST_LINKS`, a table beside the profiles (not a `GpuProfile` field), so every resident answer keeps its bytes; only H100-SXM and RTX-4060-Laptop have entries and any other die answers 422. `GET /api/host-links` lists them; `#host-link` opens the lesson. Launch latency is not modelled.

## Oracle vs. spec — known discrepancies

The oracle does **not** implement the spec literally. A refactor must reconcile these deliberately, not copy bugs forward blindly:

- **Phases differ.** The spec describes 5 phases (`idle→load→compute→writeback→done`). The oracle's state machine has only 3 (`phase` = `0` load, `1` compute, `2` done). There is no `idle` phase in state (it's just the pre-run label) and **no separate writeback phase** — writeback is folded into the final compute step (when `k>=N`, cores flash `--core-hot` and it jumps straight to done). If you keep the spec's 5-phase model, that's a *change* from the oracle.
- **The oracle's `step()` is not pure.** It reads inputs from the DOM (`el("size").value`), mutates the DOM directly (counters, `paintCores`, `setMem`), and uses module-global `state`/`timer`. This violates the spec's purity/separation principles on purpose — the refactor's whole point is to extract a pure engine emitting `SimState` and move all DOM work into `render/`.
- **No `SimState`/`CoreState` data layer.** The oracle paints SVG fill colors inline rather than emitting the `coreState[]` / `utilization` data the spec's `SimState` defines.
- **Hardwired dimensions.** SM grid is hardcoded `4×2`, cores `4×4` → 128 lanes (not driven by a `GpuProfile`); `N` is square only, slider-capped at 2–8. Generalizing these is roadmap work, not part of the structural refactor.

## Behavior the oracle establishes (preserve these in a refactor)

- `cycle` increments once per phase-step (including the single load step) — it is not a hardware cycle count.
- LOAD is one step: memory highlights, cores paint `--sm-edge`.
- COMPUTE runs `N` accumulation steps; each adds `N*N` MACs (`macDone += N*N`), so total is `N*N*N`.
- Cell→core map is round-robin `core = (i*N + j) % totalCores`; in compute, every mapped core is active each k-step, so `activeCores = min(N*N, totalCores)`.
- `utilization = activeCores / totalCores` (totalCores = 128 in the oracle).
- Changing `N` resets; Step pauses the timer and runs one step; Speed retunes the interval live (`ms = max(40, 600/speed)`).

## Non-negotiable invariants

Enforced by `GPU/backend/tests/` (`test_engine.py`, `test_tiling.py`, `test_bandwidth.py`, `test_double_buffering.py`, `test_mlp.py`, `test_anatomy.py`) — keep them green:

- **The clock lives in the frontend, never in the engine.** No timers in `engine.py`/`SimState`; the `setInterval` is in `App.tsx`. The trace is pure data.
- Phases follow `idle→load→compute→writeback→done`; with tiling the `load→compute→writeback` cycle repeats once per output tile (so phase order is only monotonic within the single-tile / whole-matrix case).
- `macDone <= macTotal` and is monotonic non-decreasing; at `done` `macDone === N*N*N === macTotal`, for every tile size.
- `activeCores <= totalCores`, where `totalCores = sm.rows*sm.cols * coresPerSM.rows*coresPerSM.cols`.
- `utilization === activeCores / totalCores`.
- Cell→core mapping is **tile-aware** (`mapping.tile_aware_core`): a whole output tile is assigned to one SM (tiles round-robin across SMs by linear index), and each cell maps to a lane *within that SM*. A tile never straddles two SMs — they don't share memory. The legacy global round-robin `core = (i*N + j) % totalCores` (`cell_to_core`) is retained for reference only; it could scatter one tile across several SMs.
- Changing N refetches the trace and resets the cursor; Step advances exactly one state; Speed retunes the interval live.
- **MLP training step (spec_06):** `macTotal = steps × 5 × N³`; op order is exactly `Z1, relu, Z2, δ2, dW2, δ1, dW1, update` per step; every spec_01–05 invariant holds *inside* each matmul op; and the per-step `loss` strictly falls for the canned seed (η = 0.01) — the network must genuinely learn or `test_mlp.py` fails.

## Testing approach (spec §8)

Test the engine against full-trace assertions (the invariants above), not the HTTP layer. The engine is pure precisely so these tests need no server or DOM. Add cases when you touch phase logic or mapping.

## Scope guardrails (spec §1)

Not a cycle-accurate simulator; timing is illustrative. Not tied to any vendor ISA — "SM", "CUDA core", "warp" are generic vocabulary. Renders tens to low-hundreds of elements, not real GPU-scale tensors. Favor a correct *mental model* over correct numbers. See spec §7 for the roadmap (M×K×N generalization, tiling, tensor-core/systolic mode) before adding features.
