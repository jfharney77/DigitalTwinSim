# NVIDIA Jetson Orin Nano Super Developer Kit — the same silicon, a different power mode

A narrative digital twin of the Jetson Orin Nano Super Developer Kit: a
Jetson Orin Nano 8GB module on NVIDIA's reference carrier board. NVIDIA
announced it on December 17, 2024 at $249 and said its gain over the earlier
kit came from software, so the earlier kit gets the same gain from the same
update. The twin shows what that update is.

Status on November 27, 2026: still on NVIDIA's product page and sold through
partners; list price $399 since July 2026 (CNX Software, July 22, 2026; NVIDIA
gave no reason); no successor kit found. Current software is Jetson Linux
39.2.2 (the JetPack 7.2 line, November 2026) and JetPack 6.2.3; the mode table
for this module is the same in both guides as in r36.4.3. Every source was
re-read in a verification pass on that date: see `VERIFICATION.md`.

## The one idea

A power mode is a row of a table that software keeps. The tool `nvpmodel`
applies a row: the number of CPU cores online and maximum clocks for the CPU,
the GPU and the memory controller. The watt budget is the row's name and the
figure NVIDIA qualified those caps to keep; the caps are how the budget is
kept. The Super update installed a table with larger rows for the same module.
It reached the developer kit as JetPack 6.1 (revision 1) on December 17, 2024,
and production modules as JetPack 6.2 on January 16, 2025; the table below is
the one NVIDIA documents from JetPack 6.2 on:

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
  not. The `fan-stops` scenario plays it (`tests/test_fan_stops.py`).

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

## What the map draws at each step (DCI-141)

On the trace page the map is given the step and the mode table, and draws
two layers on top of its regions. The tour's map is not given them and
draws as before.

- **Clock bars in each mode row.** Three bars per row (CPU, GPU, memory),
  each as long as the row's cap over the largest cap in its column among
  the three drawn rows (MAXN SUPER's 1,728, 1,020 and 3,199 MHz). The row
  in force is lit and the other two are dimmed. The 25 W row's CPU bar is
  shorter than the 15 W row's (1,344 against 1,497.6 MHz) and its GPU and
  memory bars are longer. The caps are NVIDIA's table. MAXN SUPER is
  labelled "no budget"; its bars are the table's figures, and the file
  `nvpmodel` reads leaves that row uncapped (-1). Below 760 px only the lit
  row keeps its bars.
- **A watt bucket beside the module.** The module's full height is 25 W.
  The rim is the row's budget, so the 15 W rim sits lower. Four segments
  (CPU, GPU, memory, the rest of the SoC) stack to `moduleWatts`, and the
  space up to the rim is hatched and is `headroomWatts`. The split between
  the four is illustrative, and the caption under the bucket says so. No
  bucket is drawn while the kit is off.

The arithmetic is in `frontend/src/kitGlyphs.ts` (`clockBars`,
`wattBucket`; the second throws when the four columns miss `moduleWatts` by
more than 0.05 W). `cd frontend && npm test` runs `node --test` over
`frontend/test/`: the helper against every step of both traces, and
`KitView` rendered to markup with and without the step.
`frontend/test/fixtures/kit.json` is saved from the backend, and
`backend/tests/test_frontend_fixture.py` fails when it is stale.

## The memory ceiling beside the line (TI-041)

A token needs the weights read from memory, so the rate is bounded by
bandwidth divided by bytes per token (`engine.token_ceiling`). Bandwidth is
the row's memory clock on the module's 128-bit LPDDR5 (68 and 102 GB/s,
NVIDIA's figures). `GET /api/powermode` carries `ceilingTokS` on each mode row
and, on the healthy session, a `rateRoof` block that the trace page draws
(`RateRoof.tsx`). The trace itself is unchanged.

| Row | Ceiling, 2.0 GB | Ceiling, 1.6 GB | GPU-clock line | NVIDIA's figure |
|---|---|---|---|---|
| 15 W | 34.1 | 42.7 | 27.7 | 27.7 (original configuration) |
| 25 W | 51.2 | 64.0 | 39.2 | none |
| MAXN SUPER | 51.2 | 64.0 | 43.1 | 43.1 |

No Llama 3.2 3B figure at 25 W was found (searched 2026-12-12), so the line
stays. Two methods give 39.2 (GPU clock) and about 43 (memory clock). The one
measurement read that bears on it is a third party's, on other models: with
llama.cpp, two 4-bit 1B models ran about 9% and 8% slower at 25 W than at MAXN
SUPER, which is what the line predicts and the memory-ruled estimate does not.
Some models under 360M parameters ran no slower at 25 W. That post lists the
25 W GPU clock as about 820 MHz where NVIDIA's table says 918, so it settles
nothing. Reading all the weights once per token is an approximation, and the
81% and 84% efficiencies are derived here, not published.

## Where a token's time goes (DCI-343)

A second reading of the 25 W rate, drawn under the trace page and served by
`GET /api/decode`. The trace still uses the line and still says 39.2 tokens/s
and "1.4 times"; nothing in it comes from this model. Whether the model
should replace the line is the owner's decision.

One token's time is bytes over memory bandwidth plus work over GPU clock
(plus work over CPU clock, which the fit puts at zero). The bytes are the
1.81 GB of MLC's 4-bit weight files; the work is fitted to NVIDIA's two
published rates, held within 0.8%.

| Row | Memory | GPU | Token | Rate | Trace's line | NVIDIA |
|---|---|---|---|---|---|---|
| 15 W | 26.5 ms | 9.6 ms | 36.0 ms | 27.8 | 27.7 | 27.7 (original configuration) |
| 25 W | 17.7 ms | 6.4 ms | 24.0 ms | 41.6 (41.2 to 41.8) | 39.2 | none |
| MAXN SUPER | 17.7 ms | 5.7 ms | 23.4 ms | 42.8 | 43.1 | 43.1 |

The 25 W row raises the memory clock and the GPU clock by the same 1.50, so
the rate is 1.50 times the 15 W rate whatever the split between the two
terms. About 73% of the gain is the memory clock. On the trace's
illustrative watts a token costs 10% more energy at 25 W by this model and
17% by the line. A context slider adds the attention cache to the bytes
read (114,688 bytes per token of context): 35.0 tokens/s at 25 W with 4,096
tokens held.

All of it is an estimate. NVIDIA publishes no 25 W rate for this model. The
two published rates fit exactly only at 1.37 GB read per token, less than
the 1.81 GB of weight files, and the twin cannot tell whether fewer bytes
are read or the two figures were measured differently. If memory and GPU
time overlap, the same two points give 40.7. The derivation, the second
implementation (`tools/jetson_decode_fit.py`) and the differences from the
catalog item are in [`spec_decode.md`](spec_decode.md).

## When it goes wrong: `fan-stops` (DCI-345)

`GET /api/powermode?scenario=fan-stops` (`#scenario=fan-stops`) opens at the
25 W row's steady state and stops the fan. Five steps:

| Step | Minutes after the fan stops | Module | Junction | Throttled |
|---|---|---|---|---|
| steady, fan running | | 24.0 W | 70.6 C | no |
| fan-stop | 0 | 24.0 W | 70.6 C | no |
| climb | 2.0 | 24.0 W | 88.1 C | no |
| trip | 4.7 | held to 21.7 W | 99.0 C | yes |
| retreat, 15 W row | 14.7 | 14.5 W | 75.2 C, settling at 74.3 | no |

On the trip step the module is 3.3 W under its 25 W budget and throttled:
the budget is a cap software keeps, and the heatsink decides whether the
module can stay at it. `hardwareChanged` and `wattsOverModeBudget` are 0 on
every step. The engine gained three pure helpers, `minutes_to_trip`,
`hold_watts` and `max_ambient_c`, and `steady_temp` / `next_temp` take an
optional room temperature (25 C by default, so nothing else moved). With the
fan running the 25 W row holds in a room up to 53.4 C, and settles at 85.6 C
in a 40 C enclosure.

Sourced (NVIDIA's developer guide, re-read 2026-12-19): software throttling
at 99.0 C, hardware throttling at 103.0 C, shutdown at 104.5 and 105.0 C,
and that software throttling steps clocks at a passive trip point. The
guide's device-tree example gives the GPU's trip as 99.5 C where its table
gives 99.0 C; the twin uses the table and the step text shows both.
Illustrative: 1.9 and 3.4 C/W, the three-minute time constant, the 25 C
room, every watt. This twin's assumption: the 34.3 tokens/s on the trip
step, which reads the trace's line at a GPU clock cut in proportion to the
GPU's watts. The room temperature is not a served parameter: the step text
is written against the 25 C figures.

## When it goes wrong: `model-does-not-fit`

`GET /api/powermode?scenario=model-does-not-fit` (listed by
`GET /api/scenarios`, `#scenario=model-does-not-fit` in the UI, a 404 for an
unknown id) plays the session with a model larger than the pool. A model
with 14 billion parameters at four bits per weight (7.0 GB of weights, 9.2 GB
with the system and runtime state) is offered in the 15 W row, the kit is
switched to the 25 W row, and it is offered again. The memory ledger reads
9.2 GB requested against 8 GB, 1.2 GB short, in both rows; settings changed
goes from 0 to 4 between the attempts and hardware changed stays 0. The
session then loads the happy path's model, which fits. The happy-path trace
is pinned byte-identical by `tests/test_scenarios.py`; the scenario lives in
`backend/app/scenarios.py`, pure like the engine, and adds four optional
fields to `ModeState` (`memoryRequestedGb`, `memoryShortGb`, `loadsRefused`,
`modelName`), all at their defaults on the happy path.

Sourced: the 8 GB of shared memory and every figure in the two rows
(NVIDIA). Arithmetic: the 7.0 GB. Illustrative: the system and runtime
sizes, the watts and temperatures. This twin's reading: that the load is
refused by a check before any weight is read. No NVIDIA document read for
this twin describes what a Jetson does when a model exceeds the pool; a real
runtime may refuse, be stopped by Linux when memory runs out, or thrash on
swap, and none of those was observed. The UI copy says so at every level.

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

## What the verification pass changed (November 27, 2026)

- **The kit's Super release was JetPack 6.1 (revision 1), not 6.2.** NVIDIA's
  JetPack 6.1 page says revision 1 supports the Super kit, with the top mode
  named MAXN; JetPack 6.2 took Super mode to production modules and renamed
  it MAXN SUPER. Copy that said "before JetPack 6.2" or "the Super update
  (JetPack 6.2)" was corrected.
- **The price moved.** $249 at launch, $399 since July 2026.
- **The software moved.** The twin was built on the r36.4.3 guide; the current
  guides are r36.5.2 and r39.2.2. The five rows for this module are identical
  in all three, so no trace number changed.
- **The no-reboot claim now has a file under it.** The earlier copy said both
  rows "list four" power-gated cores; the guide's "GPU TPC 4" is four cores
  on, and the value that decides a reboot is `TPC_PG_MASK`, 240 in all three
  Super rows of NVIDIA's shipped file.
- **A watt budget is not something `nvpmodel` writes.** The file holds core
  switches, a power-gating mask and clock caps; the budget is the row's name
  and a row of the guide's table. A separate hardware limit on the module's
  input is 25 W average under the Super configuration. `settingsChanged`
  still counts the budget as one of the five properties NVIDIA's table lists
  for a row, so it still reads 4.
- **Attributions moved to NVIDIA** for the predecessor's $499, the dimensions,
  the 4GB and NX TOPS figures, the 19 V supply and the 9 to 20 V input range.
- A 39.3 in the intro's technical and expert levels disagreed with the
  engine's 39.2 and was corrected.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA unless noted):** every row of the mode table above (the
Developer Guide's table, and the caps in NVIDIA's shipped
`nvpmodel_p3767_0003_super.conf`); that the mode persists across power
cycles; the reboot rule (required when the new mode needs a different
`tpc_pg_mask`) and the mask itself (240 in all three Super rows of the
shipped file); the hardware power limit on the module's input (25 W average
with the Super flashing configuration); the fan profiles (quiet by default on
Orin Nano: off, then 4,000 and 6,000 rpm); thermal trip points (software throttle
99 C, hardware throttle 103 C); MAXN SUPER described as uncapped and
subject to throttling; 8 GB 128-bit LPDDR5 unified memory; 6 x
Cortex-A78AE, 1,024 CUDA cores, 32 tensor cores; 40 to 67 INT8 TOPS and 68
to 102 GB/s (NVIDIA's claims); "up to 1.7x" generative AI (NVIDIA's claim);
the Llama 3.2 3B, Llama 3.1 8B and ViT benchmark figures (NVIDIA's
benchmarks); the carrier's ports and M.2 slots; the 9 to 20 V input range
and the included 19 V supply (carrier board specification v1.3); JetPack
6.2's date and JetPack 6.1 revision 1 as the kit's first Super release; the
$249 launch price and the predecessor's $499 (NVIDIA's announcement); the
dimensions (NVIDIA's datasheet); the 4GB / NX TOPS figures (NVIDIA's JetPack
6.2 post). From CNX Software: the $399 price since July 2026.

**The twin's own reading, labelled in the copy:** using NVIDIA's
original-configuration rate (27.7 tokens/s) for the Super table's 15 W row,
whose clocks are within 2% of the original 15 W row; that NVIDIA's "Super"
benchmark column is MAXN SUPER (NVIDIA's post starts "Super Mode" with
`nvpmodel -m 2` but does not name the benchmark's mode); that the 15 W row's
budget is held by its caps alone, because the mode file does not move the
25 W hardware limit. The live 15 W to 25 W switch is no longer only a
reading: it is NVIDIA's documented reboot rule applied to the mask in
NVIDIA's shipped file. It has not been timed on a kit, and the copy says
so.

**Illustrative stand-ins for unpublished figures:** every per-component
watt and the carrier's draw (NVIDIA publishes budgets, not the split); the
25 W token rate (39.2, a straight line on GPU clock between 27.7 and 43.1);
the memory uses (1.6 GB system, 2.0 GB weights, 0.6 GB runtime); thermal
resistance (1.9 C/W with the fan, 3.4 C/W without), the 3-minute time
constant, 25 C ambient and so every junction temperature; fan duty; step
durations.

**Second-hand:** the bundled supply's 45 W rating (owners on NVIDIA's forum
report a label of 19 V, 2.37 A, via search excerpt; NVIDIA's documents give
19 V and no wattage); early stock shortages (NVIDIA forum thread, via search
excerpt); the JetPack 7.2 ISO image leaving the Super rows out (forum thread
with an NVIDIA moderator's replies, read as raw text).

## Sources

Opened and read:

All of these were read as raw page text or extracted PDF text on November
27, 2026 (details and URLs in `VERIFICATION.md` and `sources.json`):

- NVIDIA Technical Blog, "JetPack 6.2 brings Super Mode to Jetson Orin Nano
  and Orin NX modules" (January 16, 2025). Its Table 2 reads cleanly in raw
  text (625 MHz to 1,020 MHz for the 8GB module). Its VLM tables do carry
  conflicting column headers; the twin does not use them.
- NVIDIA Jetson Linux Developer Guide, platform power and performance for
  the Orin Nano series: r36.4.3 in full (about 105,000 characters of text),
  and the same page in r36.5.2 and r39.2.2.
- NVIDIA's `nvidia-l4t-nvpmodel` 36.4.3 package from its apt repository,
  for `nvpmodel_p3767_0003_super.conf` and `nvpmodel_p3767_0003.conf`.
- NVIDIA's announcement post (December 17, 2024).
- NVIDIA's JetPack 6.1 and JetPack 6.2.3 pages and the Jetson Linux archive.
- NVIDIA's Jetson Orin Nano Developer Kit Carrier Board Specification,
  SP-11324-001 v1.3 (December 2024).
- NVIDIA's Jetson Orin Nano Super Developer Kit product page and datasheet.
- NVIDIA's Jetson Orin Nano Developer Kit user guide: hardware layout, quick
  start, how-to and the JetPack 6.x update path.
- CNX Software's launch report (December 18, 2024) and its price report
  (July 22, 2026); Notebookcheck's report of the same price change.

Still not opened:

- NVIDIA's updated Thermal Design Guide. The Jetson Download Center copy
  needs a sign-in; the only public copy found (Mouser, v1.1, January 2023)
  predates Super mode and its server refused the download. The twin quotes
  nothing from it.
- NVIDIA's own store listing for the current price (the page did not load);
  the $399 rests on CNX Software and Notebookcheck.

## Cross-references

- `DellPro5Micro/` — the same ledger against a budget fixed by a power
  adapter; here the budget is the name of a row in a configuration file.
- `DellProMaxGB10/` and `DellProMaxPlus/` — capacity decides which models
  fit, at 128 GB unified and 64 GB dedicated; here at 8 GB unified.
- `PhysicsClient/` — tokens per joule and burst-against-sustained as an
  experiment.

## Photos

Each photograph is a local file under `frontend/public/photos/`, fetched from
Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's
[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest
is [`images.json`](images.json), the record of source, licence, author and
hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected
in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before
the file was added. A photograph shows on the tour beat named (behind the
"Show the photo" button) and on the anatomy page for the region named.

| Image | Tour beat | Region | What it actually shows | Credit |
|---|---|---|---|---|
| `orin-nx-module` | `eight-gigabytes-shared` | `cpu` | A Jetson Orin NX module in its edge socket on another maker's carrier board, at Computex 2025. It is the Orin Nano's sibling, not the Orin Nano itself: the same module format and the same Orin family of chips. Processor, graphics and memory are all on this one small board, which is why a power mode is a software setting. (Commons file "Nvidia Jetson Orin NX on a motherboard Computex 2025.jpg") | 4300streetcar · CC BY 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Jetson Orin Nano", "Jetson Orin Nano Super", "Jetson Orin", "Nvidia Jetson developer kit" and the category "Nvidia Jetson". No photograph of the Orin Nano kit or module was found; the photograph is of the sibling Orin NX module and is captioned as that.
