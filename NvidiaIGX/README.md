# NvidiaIGX — industrial and medical edge computer with a separate safety path

Same architecture as the other twins in this repo, applied to **NVIDIA IGX**,
NVIDIA's edge platform for machines that work near people: surgical systems,
robots, factory cells. The current generation is **IGX Thor** and the twin
draws its **IGX T7000 board kit**: the Thor system-on-chip (a 14-core Arm
Neoverse-V3AE CPU complex, an integrated Blackwell GPU, 128 GB of LPDDR5X),
ConnectX-7 networking, an RTX PRO 6000 Blackwell card, a board management
controller, and two safety parts. **IGX Orin** is the previous generation;
NVIDIA marks it not recommended for new designs and offers it until 2033.
Holoscan is the sensor-processing framework that runs the frame pipeline.

The one idea: **the part that stops the machine is not the part that runs the
AI.** The Functional Safety Island (FSI) is on the same die as the CPU
complex and the GPU but, by NVIDIA's description, has its own I/O, power and
clocks and is physically isolated from the main compute domain. A safety
microcontroller (sMCU) sits on the carrier board. The trace follows one video
frame from the camera's glass to the display's glass on a latency ledger,
then hangs the AI stack and follows the stop instead: the island misses its
heartbeat, waits out its window, decides, and the safety MCU drives the stop
output while every part of the AI stack is still hung.

```
backend/   app/{models,anatomy,engine,motion,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{BoardView,AnatomyPage,
           CatalogPage,UseCasePage,FrameControls,FrameCounters,LevelControl}.tsx
           public/igx-two-paths.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8098 background, frontend :5271
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build` (do not run
  `npm install`; dependencies resolve from the repo-root `node_modules`).
- Vite proxies `/api` → `http://localhost:8098`. Trace endpoint is
  `GET /api/frame` returning `FrameResponse` (the trace plus the two ledgers
  it is computed from). Pages: `/` (trace), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` / `#step=N`
  deep links.

Phases: `idle → capture → ingest → preprocess → infer → render → display →
hang → detect → stop → safe` (11 steps, one per phase).

## The idea, carried three ways

- **Hero counter**: `safetyActionsDependingOnAiStack`, which exists to be 0.
  It is computed, not typed in. The anatomy carries a dependency graph
  (`links`: `frame`, `requires`, `monitors`, `manages`) and two safety actions
  with their paths. `engine.actions_depending_on_ai` walks the `requires`
  edges from each action's path and counts the actions that reach the CPU
  complex, the GPU, the memory or the RTX card. `COUNTERFACTUAL_LINKS` is the
  same board with the stop commanded by the application; under it the counter
  is 2 and `simulate(COUNTERFACTUAL_LINKS)` never asserts the stop.
  `safeStopAsserted` is derived the same way, from the graph and the hung set.
- **Geometry** (`tests/test_anatomy.py`): every safety part lies strictly
  below every part a frame passes through, with a visible gap; the island
  sits inside the SoC's horizontal extent and below its compute domain (same
  die, different domain); the safety parts are smaller than the processors
  they outlive; the BMC is left of and below the chain and no action passes
  through it.
- **Signature tour step**: `safety-off-the-ai-path`, pinned to the trace step
  labelled "Safe stop asserted with the AI stack hung".

## Invariants (`backend/tests/`)

- Shared: `assert_trace_invariants` with a real `TraceProfile` (phases and
  anatomy), `assert_deterministic`, `assert_engine_is_pure`,
  `assert_tour_invariants`.
- **The frame ledger closes exactly**: capture 8 + ingest 3 + preprocess 3 +
  infer 14 + render 4 + display 14 = 46 ms; `glassToGlassMs` is the running
  sum stage by stage and equals the total on the display step. No tolerance.
- **The stop ledger closes exactly**: heartbeat window 30 + decision 1 +
  output 1 + actuator 10 = 42 ms; `stopLatencyMs` is the running sum and is 0
  before the hang. It ends when torque is removed, not at standstill.
- **The clock is the sum of the stages**: `elapsedMs` advances by exactly each
  step's `stageMs`, so no time is unaccounted for.
- **No safety action depends on the AI stack**, on every step, and the
  counter catches the counterfactual (2). No action needs the BMC either.
- **Watching is not requiring**: the island has a `monitors` edge to the CPU
  complex and no `requires` path to it; the display, by contrast, requires
  the whole AI stack.
- **The AI stack hangs and stays hung**: from the hang to the end no AI-stack
  region is active, all four are in `hungRegions`, and `framesDisplayed`
  stays 1. The twin never repairs it.
- **The stop is asserted only because the graph allows it**, from the `stop`
  step on; torque is removed one step later. The machine is still in motion
  there (`machineMoving` stays true) unless it was already at rest.
- **Nothing served says the machine is at rest before `standstillMs`**
  (`tests/test_motion.py`, all levels).
- **The heartbeat window is the unique longest stage** (max `cycleCost` and
  max milliseconds), and the machine is moving throughout it. This is the
  honest cost of the idea: an independent watcher detects by timeout, and
  cannot tell hung from slow until the window has passed.
- **The window outlasts the slowest healthy stage**, or an ordinary frame
  would trip it.
- The watchers (island, safety MCU) are lit on every step; RDMA ingest does
  not light the CPU complex; the BMC is dark while the stop is decided and
  driven.
- Leveling: the anatomy overview and all 11 trace steps at five levels; tour
  intro and all 8 scripts at 1/3/5. Tour narration that quotes a duration
  says it is illustrative.

## Torque off is not standstill (TI-039)

The last step of the trace is "Torque removed" at 42 ms and carries
`torqueRemovedMs`, `standstillMs` and `coastMm`. `backend/app/motion.py`
(pure) computes the mechanical stage from a machine as data (speed,
deceleration, brake delay, stop type, axis), in integer ms and mm rounded up.
`GET /api/machines` serves the presets to the **Machine after the stop** panel,
and the machine block on the map draws its speed once torque is off.

| Preset | Torque off | Standstill | Travel after the drive acts |
|---|---|---|---|
| Servo axis with a holding brake (default): 1 m/s, 40 ms delay, 6.25 m/s^2 | 42 ms | 242 ms | 120 mm |
| No brake, coasting at 2 m/s^2 | 42 ms | 542 ms | 250 mm |
| SS1 ramp at 5 m/s^2 | 242 ms | 242 ms | 100 mm |
| Vertical, 0.5 m/s down, braked (gravity acts during the delay) | 42 ms | 261 ms | 108 mm |
| Already at rest | 42 ms | 42 ms | 0 mm |

A vertical axis with `sto-coast` is refused: gravity keeps it moving. **Every
speed, deceleration and delay is an estimate.** Read on 2026-12-12:
SEW-EURODRIVE's safety-subfunction page (STO and SS1-t "according to IEC
61800-5-2", stop categories 0 and 1) and ABB's STO application guide for
ACSM1/ACS850/ACQ810 (a running drive stopped by STO coasts). IEC 61800-5-2,
ISO 13849 and ISO 13855 were not read. The gravity treatment of the vertical
axis is this twin's own arithmetic.

## When it goes wrong: `safety-mcu-heartbeat-lost`

`GET /api/frame?scenario=safety-mcu-heartbeat-lost` (UI:
`#scenario=safety-mcu-heartbeat-lost`, listed by `GET /api/scenarios`; an
unknown id is a 404) serves a second pure trace, `backend/app/smcusilent.py`.
The happy path is byte-identical, pinned by digest in
`tests/test_scenarios.py`.

The happy path hangs the AI stack. This trace keeps the AI stack healthy and
stops the safety MCU, the last active part before the stop wire.

- **What fails:** nothing on the board can command a stop any more, and a
  healthy process is stopped: availability is lost until the safety MCU is
  reset (the BMC manages it).
- **What still holds:** torque is removed 40 ms after the MCU goes silent
  (30 ms for three missed refreshes of the run permit, 10 ms for the drive to
  remove torque; the ledger closes) and the axis is at rest at 240 ms. The frame in flight still reaches the
  display in 46 ms. `safetyActionsDependingOnAiStack` stays 0, and the tests
  run the same trace with the AI stack hung to show every stop field is
  identical.
- **Computed:** `run_permit_held` walks the anatomy's `requires` graph from
  the stop output. With a stop output that has to be commanded
  (`output="command"`) the same model never stops the machine.
- **Illustrative.** NVIDIA documents the parts and publishes no stop circuit
  for IGX Thor and nothing about the safety MCU failing. The run permit, its
  10 ms refresh and three-refresh window are this twin's illustration of
  ordinary de-energise-to-trip practice, which is the integrator's design.

## The heartbeat window, priced both ways (DCI-149)

The stop ledger's window (10 ms × 3 = 30 ms, illustrative) is a trade the
trace names and does not price. `backend/app/heartbeat.py` (pure) prices it,
and `GET /api/heartbeat` serves it to the **Heartbeat window** panel beside the
telemetry. The planner does not change the trace: under
`window_mode=planned` only the ledger the panel shows takes the planner's
window, and `stopMsByStep` keeps the trace's cumulative meaning (window run
out, output asserted, torque removed), ending at `stop_latency_ms(window)`.
The distance uses time to standstill: `stopping_ms` (default 200, from the
default machine) is added to that. It never changes the chosen window.

- **Distance**: `S = K·T + C` in the style of ISO 13855 with K = 2,000 mm/s,
  so each millisecond is 2 mm. Today's 42 ms plus 200 ms of braking is 484 mm
  (84 mm for a machine already at rest).
- **False stops a year**: independent late beats, `(1000/P)·3.15e7·(1 − q)·q^n`;
  pauses at rate ρ with tail P(X > W), `ρ·3.15e7·P(X > W)`, where the tail is
  an exponential mean or a histogram the reader enters (`model=empirical`,
  `histogram=ms:count,...`, `histogram_hours`). The histogram is the input to
  trust; neither model is.
- **The planner** searches periods of 2, 5, 10 and 20 ms for the smallest
  worst-case window that meets the target (one a year by default) and lists
  each period's pick.

| Inputs (estimates) | Pick | Window | Torque off | K·T to standstill |
|---|---|---|---|---|
| Today's ledger (q = 0.001: 3.15 false stops a year) | 10 ms × 3 | 30 ms | 42 ms | 484 mm |
| Independent, q = 0.001 | 2 ms × 4 | 8 ms | 20 ms | 440 mm |
| Independent, q = 0.001, periods of 5 ms and up | 5 ms × 4 | 20 ms | 32 ms | 464 mm |
| Independent, q = 0.001, period kept at 10 ms | 10 ms × 4 | 40 ms | 52 ms | 504 mm |
| Independent, q = 0.0001 | 2 ms × 3 | 6 ms | 18 ms | 436 mm |
| Independent, q = 0.0001, periods of 5 ms and up | 5 ms × 3 | 15 ms | 27 ms | 454 mm |
| Pauses once a second, mean 2 ms (W ≥ 34.5 ms) | 5 ms × 7 | 35 ms | 47 ms | 494 mm |
| Pauses once a second, mean 3 ms (W ≥ 51.8 ms) | 2 ms × 26 | 52 ms | 64 ms | 528 mm |

With independent misses a shorter period and one more beat shorten the
window; with pauses the window is set in time by the tail (a 30 ms window
trips about 9.6 times a year at a 2 ms mean and 1,432 at 3 ms) and the period
only buys resolution. The spec's table searched from 5 ms; with 2 ms periods
allowed the independent rows pick 2 ms, so both are listed. At q = 0.01 the
planner needs 5 beats from 5 ms up and 6 at 2 ms (the spec said 5 at every
period).

**Estimates, all of them**: q, the pause rate and mean, the example histogram,
the one-a-year target, and K. **Not read**: ISO 13855 (for K and the
formula's validity limits) and ISO 13849-1 / IEC 61508 (for how a watchdog's
diagnostic coverage is credited). Both are sold, not published, so no figure
here is cited from them. The formula is written for a protective device and
an approaching body; applying it to a software watchdog is an analogy, and
the panel teaches the trade, not a certified distance. The decide, output and
actuate lines (1, 1 and 10 ms) are the trace's own illustrative figures.

## Where research changed the brief

- **IGX Thor is the current generation, not IGX Orin.** NVIDIA's developer
  page marks IGX Orin "Not Recommended for New Designs". The twin draws the
  IGX Thor T7000 and names Orin as the predecessor.
- **"The safety function does not run on the AI computer" is too strong, and
  the twin does not say it.** The Functional Safety Island is on the same
  silicon as the AI processors. What NVIDIA claims is a separate domain on
  that die (own I/O, power, clocks). The safety MCU is the part that is a
  separate chip. The idea became "not on the AI stack", and the map draws the
  island inside the chip's outline and below a domain boundary.
- **The BMC is not a safety part.** The brief grouped "a separate safety
  microcontroller and a BMC". NVIDIA's own lineup separates them: the
  Developer Kit Mini has a safety MCU and no BMC. The twin draws the BMC
  beside the chain, gives it only `manages` edges, and tests that no safety
  action needs it.
- **Some safety functions do depend on AI, and the copy says so.** NVIDIA's
  Halos outside-in agent perceives with AI on the GPU and decides on the
  island. The counter covers the two reactions that need no perception (stop
  on heartbeat loss, stop on a reported hardware fault), and the catalog and
  the third use case state the limit.
- **The template's R770 / SafeBIOS pattern ("acts before the host") became
  "acts after the host fails".** Nothing in the sources describes the island
  gating the SoC's power-on, so the trace does not show that.

## Sourced, illustrative, unpublished

A source-verification pass on 2026-11-25 opened the documents the build could
not; `VERIFICATION.md` has one row per source and every change it caused.

Sourced (NVIDIA unless noted): the IGX Thor product list and prices; the
Thor SoC figures (14 Neoverse-V3AE cores, 2,560-core Blackwell GPU, 128 GB
LPDDR5X at 273 GB/s); T7000 networking, discrete GPU, size and power (40 to
130 W for the module and up to 300 W for the discrete GPU, per the datasheet);
the island's description (own I/O, power rail and clocks, onboard memory,
"independent, redundant set of processors", physically isolated, IEC 61508
SIL 3 capable); a safety MCU on the carrier and a reference BMC, and
which kits have which; the Safety Extension Package dispatching hardware
errors to the island and the safety MCU; a heartbeat mechanism "at various
layers"; Edge Safety Link as the interface to safety-related sensors and
actuators; the Safety Decision Maker running on the island and issuing
safe-stop signals; Halos Core in early access; the TÜV assessments and the
inspection lab; the 10-year lifecycle and the 2033 / April 2036 dates; the
2022 Holoscan latency claims (10 ms at 4K 240 Hz, under 50 ms at 4K 60 Hz on
the IGX Orin Developer Kit); the 2024 Holoscan paper's design (compute and
graphics on separate GPUs) and its 21 to 30% figure; Agility as first
robotics adopter (All About Circuits). NVIDIA's datasheets, blog and product
page print 5,581 FP4 TFLOPS for the T7000 and its developer page 5,511; the
twin quotes both.

ASIL B and ASIL D, both from the safety brief (February and June 2026
revisions agree) and not in conflict:

- "Avoidance of systematic failures in hardware. The process with which IGX
  SoC has been developed is compliant with ISO 26262 up to ASIL D and
  compatible up to IEC 61508 SIL 3 / SC 3." The same sentence is given for
  the software process ("NVIDIA PLC-L3").
- "Detection and control of random hardware failures. Thor SoC meets the
  applicable ISO 26262 requirements for random hardware integrity of ASIL B
  and compatible up to IEC 61508 SIL 2 (SIL 3 for Safety Island)."

So D (and SIL 3 / SC 3) is the development process, and B (and SIL 2) is the
chip's random-hardware-fault metrics, with the island alone at SIL 3.
NVIDIA's Halos page says IGX Thor is "engineered for ISO 26262 ASIL D
functional safety" and its IGX Thor blog says "targeting ASIL D/SC3 and
ASIL/SIL 2"; neither says which half it means. The phrase "ASIL D conformant"
was not found on the Halos pages read on 2026-11-25. The catalog's island
entry carries this split; no other copy in the twin quotes an ASIL.

Documented for IGX Orin only (Internet Archive copies of NVIDIA's Safety
Extension Package developer guide, last updated May 30, 2024; the live pages
are gone): the safety MCU, not the island, runs the heartbeat. It polls a
telemetry client on the CPU complex over SPI "in every 3 seconds" (the same
page also mentions a 1-second callback), sends PAUSE to a customer FPGA over
I2C when the reply stops and STOP "if application is not recovered within 3
minutes". The island raises a SOC_SAFESTATE GPIO to the safety MCU on a
critical error and sends the detail over SPI; the MCU then sends STOP. Two
ESTOP pins power the developer kit off. The twin's copy states this as the
precedent and does not claim it for IGX Thor.

Illustrative (the twin's own, labelled in the copy): every millisecond in
both ledgers; the 10 ms heartbeat period and three-beat window (the only
published period, Orin's, is 3 seconds); the split of work between the
integrated GPU (inference) and the RTX card (Holoviz and scan-out); the whole
AI stack being treated as lost when the application hangs; all use-case
quantities.

The twin's own reading, labelled as such: the stop chain for IGX Thor
(heartbeat from the CPU complex to the island, island to safety MCU, safety
MCU to a stop output). NVIDIA documents the parts and a heartbeat mechanism
for Thor, not this sequence; on Orin the documented watcher is the safety
MCU. Both paths stay off the AI stack, which is what the counter tests. The
stop output, the drive's safe-torque-off input and the safety PLC are the
integrator's design, not an NVIDIA product. BMC recovery after the stop is
inferred from the IGX Orin BMC documentation.

Unpublished or not found: any glass-to-glass or stop-latency figure for IGX
Thor; a heartbeat period or window for IGX Thor; which pin or connector
carries a stop on the T7000 (the datasheet lists CAN and GPIO among the
board's I/O and no stop output; the "IGX Thor in Safety-Related Systems
Application Note" the brief names is not public); the safety MCU's part
number on the T7000 (Renesas, RH850 firmware name, on the Developer Kit
Mini; Infineon AURIX TC39x on IGX Orin); the island's core count and whether
it runs in lockstep (the brief says only "redundant"; NVIDIA's blog gives up
to 12K DMIPS); what the IGX Thor reference BMC runs. Shipping status:
NVIDIA's pages say the developer kits are available from distributors and
the T5000 and T7000 through OEM partners; a general-availability date for
the production boards was not confirmed (one low-reliability article says
GTC, March 17, 2026).

## Sources

Opened and read: NVIDIA developer blog on IGX Thor (March 23, 2026);
NVIDIA developer IGX page; NVIDIA IGX product page (comparison table, whose
columns were partly ambiguous once flattened; the RTX PRO 5000 pairing and
some BMC cells are read with that caveat); NVIDIA Halos for Robotics blog
(June 22, 2026); IGX Thor Developer Kit Mini safety-MCU page in the IGX user
guide; IGX Orin system overview; NVIDIA's 2022 Clara Holoscan latency blog;
All About Circuits (July 6, 2026).

Opened and read on 2026-11-25 (previously second-hand or unopened): the IGX
safety product brief, February 2026 revision (PDF, full text) and its June
2026 revision; the IGX Thor module and board kit datasheet and the two
developer-kit datasheets (PDF, full text); NVIDIA's Halos page; the IGX Orin
SEP developer guide's "Safety Features" and "Software Safety Components"
pages and the IGX Orin product specification's "Safety MCU" page, all three
from the Internet Archive because `docs.nvidia.com/igx-orin/` now redirects
to `docs.nvidia.com/igx/` and those guides return 404 there; the IGX BMC user
guide 1.1.1 (live at `docs.nvidia.com/igx/bmc/1.1.1/`); the 2024 Holoscan
latency-determinism paper (arXiv 2402.04466, full text). One correction to
the earlier list: the board kit datasheet has no SIL or ASIL figure; those
are in the brief and the blog.

Still second-hand (search excerpts only): the NVIDIA forum threads on
system-level assessment and an sMCU design guide; RidgeRun's Holoscan Sensor
Bridge measurement on a Jetson AGX Orin.

Not public: the IGX Thor in Safety-Related Systems Application Note, the
Safety Manual and the FMEDA that the brief lists as collateral.

## Cross-references

- `DellPowerEdgeR770/` — the template: a separate management card that acts
  before the host. Here the separate part acts after the host fails.
- `DellIDRAC/` — a server's BMC. IGX's BMC is the same kind of part, and this
  twin's point is that it is not the safety chain.
- `DellSafeBIOS/` — a verdict taken off the machine it is about; the same
  argument for integrity that this twin makes for stopping.
- `DellNativeEdge/` — managing an estate of edge machines like this one.

## Photos

No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "Nvidia IGX", "IGX Orin", "IGX Thor", "Clara Holoscan", "RTX PRO 6000 Blackwell" and "surgical robot operating room". Nothing showing an IGX board or system was found, and a Jetson kit or an unrelated surgical robot would be a look-alike.

## The ledgers on the board (DCI-346)

The board map carries the two ledgers the trace is computed from. Nothing in
the backend changed and no served answer moved; `frontend/src/ledgerWires.ts`
is a pure helper and `BoardView` draws the overlay only when it is given the
ledgers and the trace (the anatomy page and the tour draw as before, pinned by
a snapshot recorded from the earlier component).

- **Tags.** Each ledger line is a tag reading its milliseconds. A line names
  a trace phase; the tag sits on the wire into the furthest part of the path
  that step lights. Capture is done by the camera alone, so its 8 ms sits on
  the camera; preprocess (3) and infer (14) both end at the GPU and share the
  wire into it; decide and output (1 + 1) share the wire into the stop output,
  because the engine gives both the phase `stop`. `monitors` and `manages`
  links carry nothing.
- **Bright by milliseconds.** A tag is bright once the trace's running total
  has reached the ledger's running total at that line, so the bright tags sum
  to `glassToGlassMs` at every frame step (46 at `display`) and to
  `stopLatencyMs` at `detect`, `stop` and `safe` (30, 32, 42).
- **Totals.** Bottom right of the board: the bright milliseconds of each
  ledger over its total.
- **Ruler.** Under the machine, from the hang on: stop latency times the
  approach speed K that `GET /api/heartbeat` serves (2 mm per ms, the
  planner's ISO 13855-style estimate; the standard was not read). 60 mm when
  the window runs out, 64 at `stop`, 84 when torque is removed, with the
  wait's 60 mm hatched. K is how fast a hand approaches, so the ruler is how
  much closer a hand can come, not how far the machine travels; the machine's
  own motion after the stop is the machine panel's subject.
- **The scenario.** `safety-mcu-heartbeat-lost` reads its own ledgers: the
  lapse (30) sits on the wire from the silent safety MCU to the stop output,
  the ruler ends at 80 mm, and the frame tags are placed from the default
  trace because the scenario does not replay the frame's stages.

Tests: `npm test` in `frontend/` (`ledgerWires.test.ts`, `boardLedgers.test.tsx`,
`boardView.test.tsx`); the smoke manifest checks the tags and the ruler on
`#step=6`, `#phase=safe` and the scenario's last stop.
