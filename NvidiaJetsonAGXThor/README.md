# NvidiaJetsonAGXThor — robot control-loop digital twin

Same architecture as the other twins in this repo, applied to the **NVIDIA
Jetson AGX Thor** developer kit and its **Jetson T5000** module: NVIDIA's
robotics computer, with a 2,560-core Blackwell GPU, 14 Arm Neoverse-V3AE
cores, 128 GB of LPDDR5X shared by the CPU and GPU, and a module power range
of 40 to 130 W (NVIDIA's figures). The developer kit has been generally
available since August 25, 2025 at $3,499.

The one idea: **the robot's control loop closes on the robot.** A robot looks,
decides and moves on a fixed period with a deadline. The deciding is done by a
vision-language-action model (VLA), and the module exists so that the model
runs on the robot and no stage of the loop waits for a radio link. The trace
is one control cycle as a **time ledger** in integer microseconds whose stages
sum exactly to the loop period. Two hero counters exist to be zero and are both
computed: `deadlinesMissed` (the running total against the period) and
`networkHopsInLoop` (stages that light a `network`-kind region of the map).

Beside the real ledger the engine runs a **counterfactual**: the same cycle
with inference offloaded to a remote GPU that is three times faster, over a
30 ms wireless round trip. It takes two hops and finishes 4,000 µs late. The
counterfactual is not rigged with a slow server; the round trip is what loses,
and `break_even_round_trip_us()` gives the boundary (26,000 µs) with both
sides tested. The secondary lesson is the power mode: the energy ledger is
exact, and a lower module power cap lengthens inference and lowers the rate
the loop can hold.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{BoardView,AnatomyPage,
           CatalogPage,UseCasePage,LoopControls,LoopCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8095 background, frontend :5268
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8095` (override with `API_TARGET`).
  Trace endpoint is `GET /api/loop` returning `LoopResponse` (the trace plus an
  `arithmetic` block with the sums and the power-cap table); also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (the cycle), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N`.

Phase order: `tick → sense → ingest → reason → act → check → actuate → slack`.

| Step | Phase | What runs | Stage µs | Running µs | Offloaded running µs | Module W |
|---|---|---|---|---|---|---|
| 0 | tick | period timer, real-time wake | 500 | 500 | 500 | 45 |
| 1 | sense | camera frames over QSFP28, joint state over CAN | 2,000 | 2,500 | 2,500 | 55 |
| 2 | ingest | vision engines prepare inputs | 1,500 | 4,000 | 4,000 | 60 |
| 3 | reason | vision-language backbone on the GPU (max dwell) | 24,000 | 28,000 | 29,600 (1 hop) | 118 |
| 4 | act | action head, a 16-action chunk | 17,000 | 45,000 | 51,000 (2 hops, missed) | 112 |
| 5 | check | limit check on the real-time CPU cores | 2,000 | 47,000 | 53,000 | 62 |
| 6 | actuate | joint targets out on CAN | 1,000 | 48,000 | 54,000 | 50 |
| 7 | slack | derived: period − work | 2,000 | 50,000 | 54,000 | 42 |

Energy for the cycle is 5,216,500 µJ, an average of 104.33 W.

## Invariants (enforced in `backend/tests/`)

- **The stages sum exactly to the period**: integer microseconds, no
  tolerance; the ledger is a running sum; the slack is derived as
  `period − work` and is positive.
- **No deadline is missed on the robot**: `deadlinesMissed == 0` on every
  step and equals `missed(cumulative)`.
- **No stage leaves the robot**: `networkHopsInLoop == 0` on every step, and
  no stage lights the radio, the round trip or the remote GPU.
  `test_the_hop_counter_can_count` proves the counter is not a constant.
- **The offloaded loop takes two hops and misses**, computed by the same
  ledger; only the two inference stages differ between the ledgers.
- **The remote GPU is faster and still loses**: remote inference is at most a
  third of on-board inference, and the round trip plus codec costs more than
  it saves.
- **Offloading fits exactly when the round trip is short enough**: at the
  break-even round trip it fits, one microsecond more and it misses; a 2 ms
  wired tether would beat the module.
- **On-board inference is the longest stage**: the `reason` stage holds the
  unique max `cycleCost` and the longest duration; inference is more than half
  the period. This is the honest cost of the idea.
- Inference runs on the GPU and nothing else does; the check runs on the CPU;
  the loop begins at the sensors and ends at the actuators; the CAN bus is lit
  in both directions; storage is never in the loop.
- **The energy ledger closes**: watts × microseconds as integer microjoules,
  summed with no tolerance. Module power stays inside 40 to 130 W, peaks in
  inference, and the fan runs exactly then.
- **A lower power cap lowers the loop rate**: work per cycle never shrinks as
  the cap falls; 130 W and 120 W fit 20 Hz; 70 W and 40 W do not.
- Geometry (`test_anatomy.py`): a visible gap between everything on the robot
  and everything off it, with no region in the gap; the radio is the last
  thing on the robot; zones read left to right; the GPU is the biggest block
  on the module; the memory strip spans the GPU and the CPU; sensors sit above
  the joint drives and the CAN bus spans both.
- Tour (`test_tour.py`): signature step `loop-closes-on-the-robot` pins the
  `actuate` step by label; it lights exactly the regions the trace passes data
  through and nothing off the robot; only the counterfactual beat lights
  anything past the gap, and its script quotes the engine's numbers.
- Reading levels: the anatomy overview and all 8 trace steps at five levels;
  the tour intro and 8 scripts at 1/3/5. `leveling.py` is the shared file,
  byte for byte.

## Where research changed the brief

- **The loop is a policy cycle, not a servo loop.** The brief suggested one
  control cycle of "sensors, perception, planning, actuation". Research on
  NVIDIA's GR00T models shows a two-part model (a vision-language backbone and
  an action head that emits a chunk of 16 actions), so the trace has two
  inference stages, `reason` and `act`, and the kilohertz joint loop is placed
  in the joint drives, not on the module.
- **The counterfactual's server is faster than the module.** An independent
  forum measurement puts a desktop RTX 5090 at about 76 to 80 Hz against 22 to
  24 Hz on Jetson AGX Thor for the same model class. The twin therefore gives
  the remote GPU 13 ms against the module's 41 ms, and the miss comes from the
  round trip alone. On a wired tether the offloaded loop would win, and the
  copy says so.
- **20 Hz, with thin slack.** The 41 ms inference time fixes how fast the loop
  can go. The twin uses a 50 ms period, which leaves 2 ms of slack; the copy
  calls that thin.
- **Power modes.** NVIDIA states a 40 to 130 W range. The only stock modes
  found for the T5000 are MAXN and 120W (RidgeRun's wiki, read second-hand); a
  third-party blog listing 40/75/100 W modes conflicts with it and was not
  used. Lower caps are modelled as illustrative caps, not as named modes.
- **The family grew.** The T4000 (64 GB, 40 to 70 W) became available in
  January 2026, and on July 15, 2026 NVIDIA announced the T3000 and T2000 for
  the first quarter of 2027. They appear in the catalog, labelled announced.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA):** the T5000's GPU, CPU, memory, bandwidth, TFLOPS ratings,
40 to 130 W range, developer-kit I/O (QSFP28 4× 25 GbE, 5 GbE, two CAN
headers, M.2 NVMe, Wi-Fi 6E), camera limits, PVA, JetPack 7 with Linux 6.8 and
a preemptible real-time kernel, Multi-Instance GPU, the $3,499 price, the
August 25, 2025 availability date, the adopter list, and the T3000/T2000
announcement.

**Sourced (not NVIDIA):** 41 ms of inference for GR00T N1.6 on Jetson AGX Thor
and about 13 ms on an RTX 5090, from one user's post on NVIDIA's developer
forum; the 16-action chunk, from the GR00T N1 paper.

**Illustrative:** the 20 Hz period; every stage time other than the 41 ms
inference total; the split of that total into 24 and 17 ms and of the remote
13 ms into 7.6 and 5.4 ms; the 30 ms round trip and 4 ms codec; every
per-stage wattage; the power-cap model (`t' = t × watts / cap`) and its table.

**Unpublished, stated as such:** any adopter's control architecture or loop
timing; NVIDIA's own control-rate or latency figure for a VLA on Thor; the
real-time kernel's worst-case latency; a robot battery capacity (none is
given); T3000/T2000 prices.

**The twin's own reading, labelled in the copy:** the deterministic limit
check on the CPU between the model and the motors; the kilohertz inner loop
living in the joint drives; that a 16-action chunk covers more than one
period; the build-the-ledger workflow in the third use case. All three use
cases are representative except the kit, price and emulation facts in the
third.

## Sources

Opened:

- NVIDIA developer blog, "Introducing NVIDIA Jetson Thor"
- NVIDIA newsroom, August 25, 2025, Jetson Thor general availability
- NVIDIA blog, July 15, 2026, new Jetson Thor computers (T3000, T2000)

Read second-hand (search-result excerpts only):

- NVIDIA developer blog on the Jetson T4000 and JetPack 7.1
- arXiv 2503.14734, the GR00T N1 paper
- NVIDIA developer forum thread on real-time inference on Thor and RTX
- RidgeRun wiki, Jetson AGX Thor power tuning

Not opened: NVIDIA's Jetson Thor product page (listed for reference), the
T5000 datasheet, and NVIDIA's Jetson Linux "Supported Modes and Power
Efficiency" page, which would settle the power-mode list.

## Cross-references

- `DellNativeEdge/` manages estates of edge machines like this one; the radio
  this twin keeps out of the loop is what that twin's orchestrator talks over.
- `DellProMaxPlus/` makes the same refusal on a desk: inference stays on the
  device. There the reason is privacy and cost; here it is a deadline.
- `DellPowerEdgeXR8720t/` is another edge box with a clock to respect: no
  sector on air before the timing source locks.
- `GPU/` explains why inference time is what it is: the roofline and the
  memory-bound regime behind the two inference stages.

No product photos or vendor logos ship. The frontend has no `public/`
directory because the template (`DellXPS14/`) has none.
