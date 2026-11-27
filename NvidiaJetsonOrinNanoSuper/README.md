# NVIDIA Jetson Orin Nano Super Developer Kit — the same silicon, a different power mode

A narrative digital twin of the Jetson Orin Nano Super Developer Kit: a
Jetson Orin Nano 8GB module on NVIDIA's reference carrier board. NVIDIA
announced it on December 17, 2024 at $249 and said its gain over the earlier
kit came from software, so the earlier kit gets the same gain from the same
update. The twin shows what that update is.

## The one idea

A power mode is a row of a table that software keeps. The tool `nvpmodel`
applies a row: a watt budget for the module, the number of CPU cores online,
and maximum clocks for the CPU, the GPU and the memory controller. The caps
are how the budget is kept. The Super update (JetPack 6.2, January 16, 2025)
installed a table with larger rows for the same module:

| Table | Row | Budget | Cores | CPU max | GPU max | Memory clock |
|---|---|---|---|---|---|---|
| original | 15W (id 0) | 15 W | 6 | 1,510.4 MHz | 624.75 MHz | 2,133 MHz |
| original | 7W (id 1) | 7 W | 4 | 960 MHz | 408 MHz | 2,133 MHz |
| Super | 15W (id 0) | 15 W | 6 | 1,497.6 MHz | 612 MHz | 2,133 MHz |
| Super | 25W (id 1, default) | 25 W | 6 | 1,344 MHz | 918 MHz | 3,199 MHz |
| Super | MAXN_SUPER (id 2) | none | 6 | 1,728 MHz | 1,020 MHz | 3,199 MHz |

The trace runs one small language model (Llama 3.2 3B, four-bit weights) in
the 15 W row, switches to the 25 W row with one command, runs the same model
faster on the same parts, holds it for ten minutes, and switches back.

The idea is carried three ways:

- **Hero counters.** `hardwareChanged` is the number of parts by which a
  step's parts list differs from the first step's, and is 0 on every step.
  `wattsOverModeBudget` is the module's four-column power sum less the
  budget of the row in force, floored at zero, and is 0 on every step.
  `settingsChanged` is the counter that is allowed to move (0, then 4, then
  0 again).
- **Geometry.** Software on the left, hardware on the right, a gap between.
  The three mode rows are identical boxes in one column; the silicon is
  drawn once; the memory spans the CPU and the GPU.
- **Signature tour step** `same-silicon-new-budget`, pinned to the trace
  step "25 W mode — the same model on the same parts, 1.4 times the rate".

The secondary lesson is the 8 GB of unified memory: it is the same in every
row, and it decides which models fit. `model_fits()` takes no mode argument.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{KitView,AnatomyPage,
           CatalogPage,UseCasePage,ModeControls,PowerCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8096 background, frontend :5269
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8096` (override with `API_TARGET`).
  Trace endpoint is `GET /api/powermode` returning `PowerModeResponse` (the
  trace plus the five-row mode table); also `/api/anatomy`, `/api/catalog`,
  `/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`. Pages: `/`
  (two power modes), `#anatomy`, `#components`, `#usecases`, `#tour`,
  `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep links.

Phase order: `off → boot → load → low → switch → high → steady → restore`.

## Invariants (`backend/tests/`)

Shared: `assert_trace_invariants` with a full `TraceProfile` (phases and
anatomy), `assert_deterministic`, `assert_engine_is_pure` (with `random`
banned), `assert_tour_invariants`.

The one idea:

- `hardwareChanged == 0` on every step, and the parts list is the eleven
  non-software regions read from the map.
- The zero is computed: `set_power_mode` returns the parts it was given;
  `swap_module` (one part out, one in) reads 2; one part added reads 1.
- The hardware lit while generating is identical at 15 W and at 25 W; the
  only software region lit differs (`mode-15w` against `mode-25w`).
- `settingsChanged` is `[0, 0, 0, 0, 4, 4, 4, 0]` across the trace: four of
  a row's five settings differ, and all return.
- Every cap and budget in the trace equals NVIDIA's row; the 25 W row
  raises the GPU and memory clocks by half and lowers the CPU cap.
- The original table tops out at 15 W, 624.75 MHz and 2,133 MHz.
- No switch in the trace needs a reboot, and the model stays resident.

The budget ledger:

- `wattsOverModeBudget == 0` and `moduleWatts <= modeBudgetWatts` on every
  step.
- `moduleWatts` is the exact sum of the four columns; headroom, over-budget
  and the kit total follow from it.
- The 25 W step's loads against the 15 W budget read 9 W over.
- Generation spends at least 95% of whichever budget is in force.

Rate, energy and heat:

- The rate's two ends are NVIDIA's (27.7 and 43.1 tokens/s); the 25 W rate
  lies strictly between and is about 1.4 times the 15 W rate.
- Tokens per joule falls in the higher mode (1.91 to 1.63): the honest cost.
- The thermal steady state is hotter, under the 99 C trip point, and is the
  unique longest stage (`cycleCost` max).
- With the fan stopped the 25 W row would throttle and the 15 W row would
  not.

Memory:

- `memoryTotalGb == 8` on every step; used + free = 8; 4.2 GB in both modes.
- What fits does not depend on the mode: 7 GB of weights is 1.2 GB over.

Geometry (`test_anatomy.py`): software strictly left of hardware with a gap
of at least 8 units; three identical mode rows in one column in table order;
the map draws exactly the Super table's rows; one CPU, GPU, memory,
regulator, cooler and DC jack; nvpmodel below the rows and JetPack above;
the memory spans the CPU and the GPU and is the only module region that
does; the heatsink is exactly as wide as the module and above it; the
carrier surrounds the module.

Tour (`test_tour.py`): the signature beat's cursor is the 25 W generation
step and its script quotes 24 W of 25, both NVIDIA figures and the word
interpolation; the 15 W beat and the signature beat light the same hardware;
the longest stage, the switch and the memory each get a beat; the uncapped
row is never lit.

## Where research changed the brief

- **The modes are not 7 W / 15 W / 25 W.** The 7 W row belongs to the table
  the kit shipped with before the update. The Super table is 15 W, 25 W and
  MAXN SUPER (no budget). NVIDIA's product page still says "7W–25W". The
  trace therefore boots at 15 W, not 7 W.
- **The 25 W row lowers the CPU clock cap** (1,344 MHz against 1,497.6 MHz
  at 15 W) while raising the GPU and memory clocks. "Everything gets
  faster" is wrong; a row divides a budget. The trace says so.
- **NVIDIA's published "Super" benchmarks are the top of the table**, not
  the 25 W row, and NVIDIA publishes no 25 W result. The trace's 25 W rate
  is an interpolation and is labelled as one. MAXN SUPER is on the map and
  in the catalog but never selected by the trace, because a ledger against
  a budget needs a budget.
- **A fifth phase was added at the end**: `restore`, one command back to
  15 W, so that reversibility is shown and `settingsChanged` returns to 0.
- The honest cost turned out to be two things: heat through the unchanged
  heatsink, and tokens per joule.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA unless noted):** every row of the mode table above; that
the mode persists across power cycles; the reboot rule (needed only when
the GPU power-gating mask changes); thermal trip points (software throttle
99 C, hardware throttle 103 C); MAXN SUPER described as uncapped and
subject to throttling; 8 GB 128-bit LPDDR5 unified memory; 6 x
Cortex-A78AE, 1,024 CUDA cores, 32 tensor cores; 40 to 67 INT8 TOPS and 68
to 102 GB/s (NVIDIA's claims); "up to 1.7x" generative AI (NVIDIA's claim);
the Llama 3.2 3B, Llama 3.1 8B and ViT benchmark figures (NVIDIA's
benchmarks); the carrier's ports and M.2 slots; JetPack 6.2's date; the
$249 price, the predecessor's $499, the dimensions and the 4GB / NX TOPS
figures (CNX Software).

**The twin's own reading, labelled in the copy:** using NVIDIA's
original-configuration rate (27.7 tokens/s) for the Super table's 15 W row,
whose clocks are within 2% of the original 15 W row; that the 15 W to 25 W
switch is live (both rows list four GPU power-gated cores, applied to
NVIDIA's reboot rule); that NVIDIA's "Super" benchmark column is MAXN
SUPER.

**Illustrative stand-ins for unpublished figures:** every per-component
watt and the carrier's draw (NVIDIA publishes budgets, not the split); the
25 W token rate (39.2, a straight line on GPU clock between 27.7 and 43.1);
the memory uses (1.6 GB system, 2.0 GB weights, 0.6 GB runtime); thermal
resistance (1.9 C/W with the fan, 3.4 C/W without), the 3-minute time
constant, 25 C ambient and so every junction temperature; fan duty; step
durations.

**Second-hand:** the bundled supply as 19 V / 45 W (retail listing and
JetsonHacks, via search excerpts); early stock shortages (NVIDIA forum
thread, via search excerpt); current in-stock price at one retailer
(search excerpt).

## Sources

Opened and read:

- NVIDIA Technical Blog, "JetPack 6.2 brings Super Mode to Jetson Orin Nano
  and Orin NX modules" (January 16, 2025). Its Table 2 parsed with garbled
  GPU cells for the 8GB original and its VLM table has conflicting column
  headers; the twin uses neither.
- NVIDIA Jetson Linux Developer Guide r36.4.3, platform power and
  performance for the Orin Nano series. Only the first 100,000 of about
  132,000 characters were read.
- NVIDIA's Jetson Orin Nano Super Developer Kit product page.
- NVIDIA's Jetson Orin Nano Developer Kit user guide, hardware layout.
- CNX Software's launch report (December 18, 2024).

Not opened:

- NVIDIA's carrier board specification (input voltage range; sources found
  by search disagree: 7–20 V, 9–20 V, 9–19 V), so no range is quoted.
- NVIDIA's December 2024 announcement blog post and the Thermal Design
  Guide.
- Nothing dated 2026 was found on price, stock or a successor; the status
  given is "on sale through partners" from the product page.

## Cross-references

- `DellPro5Micro/` — the same ledger against a budget fixed by a power
  adapter; here the budget is a line in a configuration file.
- `DellProMaxGB10/` and `DellProMaxPlus/` — capacity decides which models
  fit, at 128 GB unified and 64 GB dedicated; here at 8 GB unified.
- `PhysicsClient/` — tokens per joule and burst-against-sustained as an
  experiment.
