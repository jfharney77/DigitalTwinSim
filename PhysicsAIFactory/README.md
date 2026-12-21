# PhysicsAIFactory — the Dell AI Factory capstone simulator

Product #9 of `physics_specs/10-additional-products.md`: **"Stand up an AI
factory"** — one integrated dashboard over compute, fabric, data, facility,
resilience, and cost. Backend :8046, frontend :5219.

## The framing, honestly

The spec calls this "a grand scenario mode spanning the whole suite rather
than new physics" — the final exam that only works if the shared-library
architecture was honored. The eight per-spec physics apps
(`PhysicsCompute/`, `PhysicsStorage/`, `PhysicsFabric/`, … from
`physics_specs/BUILD_PLAN.md`) were built after this one and share engines
by copy, not import, so **this app still sits the exam alone**: every subsystem is
a deliberate first-order aggregate of its own (one efficiency number for
the fabric, one bandwidth number for the data platform, one PUE for the
facility), and the `Scenario` shape is the interface those per-product
engines could later feed. What this app genuinely owns is the *couplings*
— the arithmetic by which a storage shortfall becomes idle GPUs, a warm
day becomes fewer tokens, and a checkpoint interval becomes money.

## What it simulates

An hour-by-hour deterministic trace of a training factory's life:
procurement → rack install (~2 h/rack — the Colossus pace) → bring-up →
ramp → steady training, with checkpoints, MTBF-scheduled failures that
genuinely rewind the token counter, and timed events (storage
degradation, warm days, multi-GPU failures). Six headline instruments:

- **tokens/s** = GPUs × per-GPU rate × (data availability × fabric
  efficiency × (1 − checkpoint tax) × ramp)
- **GPU idle due to data %** — the hero number: (1 − min(1,
  storage GB/s ÷ demand GB/s)) × 100
- **facility MW** — the power identity (subsystems sum to IT; facility =
  IT × PUE ≤ budget, enforced by shedding GPU clocks)
- **PUE**, **$/Mtok** (energy + straight-line capex amortization ÷
  tokens), and **time-to-first-token**

Identities pinned in `backend/tests/test_engine.py`: power balance every
tick; starvation emerging from the supply/demand ratio (not scripted);
the checkpoint interval's interior optimum (Young/Daly) emerging from
literal rollbacks; the facility budget as a hard ceiling under a warm-day
PUE excursion.

## Run

```
./PhysicsAIFactory/scripts/start_all.sh    # backend :8046 background, frontend :5219 foreground
./PhysicsAIFactory/scripts/stop_all.sh
```

Backend tests: `cd PhysicsAIFactory/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd PhysicsAIFactory/frontend && npm run build`
Vite proxies `/api` → `http://localhost:8046`. `POST /api/simulate` takes
a Scenario; `GET /api/simulate` runs the default (8-rack factory,
frontier-LLM job).

## Guided scenarios

1. **Stand up an AI factory** — the full arc; the capex meter runs 112
   hours before the first token exists.
2. **The starved cluster** — a vision job (6 GB/s per GPU) whose data
   platform degrades to 25% of nominal; idle-due-to-data jumps to 65%
   (the platform had headroom), tokens/s falls 65%, and facility power
   falls only ~23%, because a data-stalled GPU busy-waits at an estimated
   65% of the power of the work it was denied (`stall_power_fraction`,
   the PhysicsCompute value). $/Mtok climbs for the rest of the run. The
   GPU twin's memory-bound roofline, building-sized.
3. **Checkpoint Goldilocks** — 5 vs 60 vs 480 minutes; the middle wins,
   and the validation panel computes the Young/Daly optimum for any build.
4. **Warm day at 90% of budget** — ΔPUE +0.2 turns weather into a compute
   problem; the engine sheds clocks so facility sits exactly on the
   ceiling.

## The power cap acts through the clock

When facility power would pass the budget, the engine lowers the GPU clock
until it fits, and keeps the work the factory offered (DCI-084). Per GPU:

```
W       = idle + (peak − idle) × utilization × clock^2.5
speed   = 1 ÷ ((1 − m) ÷ clock + m)          m = memory-bound share of a step, 0.3
tokens/s = GPUs × rate × utilization × speed
```

Power falls much faster than speed. On the `warm-day` scenario the capped
hours run at 97.4% clock: that sheds 6.3% of the GPUs' dynamic power and
costs 1.8% of tokens per second (110,444.7 to 108,445.2 at hour 260). The
warm spell costs 0.71 billion tokens of the run's 142.84 billion. Under the
older linear cap, where utilization is cut and tokens fall one for one with
the watts, the same hours lose 6.3% and the spell costs 2.48 billion. The
build panel's "Power cap acts on" control (`facility.capMode`, `"clock"` by
default, `"utilization"` for the linear cap) switches between them, and
`"utilization"` reproduces the engine as it was before the clock, pinned by
digest in `backend/tests/test_clock_cap.py`.

The clock does not go below half (`clock_floor_fraction`); past that the cap
sheds utilization as well. `SimState.clockFraction` carries the clock (1.0
when the cap is not acting through it), and the facility tile and the power
gauge show it when capped.

All three numbers are estimates: the exponent 2.5 and the memory-bound
default 0.3 are PhysicsCompute's (`backend/app/dvfs.py` is a copy of its two
helpers, and a test fails if either copy or either value drifts), and the
half-clock floor is this app's own. Two simplifications: the whole dynamic
range is scaled by the clock, though HBM and fabric power do not follow the
core clock, so the saving is slightly overstated; and a data-starved GPU is
slowed like a fed one, though it would lose nothing until the clock fell to
the data rate. Real capping is done by firmware and is not one clock.

## Soft errors: altitude and silent corruption (DCI-073)

Off by default. `config.softErrors.enabled` turns on a soft-error model
(`backend/app/ser.py`, derivations and sources in
[`spec_soft_errors.md`](spec_soft_errors.md)): neutron flux scaled by site
altitude (13 n/cm²/h at sea level, read in
https://arxiv.org/abs/2212.07770; the 131.3 g/cm² attenuation length is an
estimate because JESD89A could not be opened), raw upsets per GPU structure,
ECC classes splitting them into corrected, crash (DUE) and silent (SDC).
DUE folds into the failure cadence and barely moves the checkpoint
interval (28.70 to 28.44 min from sea level to Denver); SDC quadruples, and
a separate knob, verify every k checkpoints and keep R verified, bounds it:
the best window halves from 12.37 h to 6.17 h. A replica-hash check cannot
see corruption that lands before the all-reduce; the panel says so when
`q = 0`. Every per-structure number is illustrative. Guided scenario:
`soft-errors-denver`. Not done: the graded lab "Move the factory to Denver".

## Spares (TI-083)

By default the spare pool is unlimited, free and unpowered: a failed GPU is
back after the restart. "Counted spares" (`resilience.spareGpus`, with
`spareUnitGpus` for a 1, 4 or 8 GPU swap unit and `repairH`, default 24 h)
makes each hardware failure, and each `fail-gpus` event, pull whole units for
repair. A free unit takes its place at once; with none the job carries on with
fewer GPUs until the repair lands. That is an assumption: a synchronous job may
not be able to run at any GPU count. Every tick, online + in repair + free
spares equals installed + spares. Spares add capex and, once the racks are in,
idle power that counts against the facility budget. A soft-error crash is a
restart and pulls nothing.

The "How many spares" table (`backend/app/spares.py`) shows 0 to 4 spare
units. "This run" is the engine's evenly spaced failures, which rarely
overlap. The other columns are Poisson arithmetic (mean units in repair
`n R / M`; 0.276 at the defaults, so short of a spare 24.2%, 3.2% and 0.3% of
the time with 0, 1 and 2). At the default build over 480 h the cheapest token
is at no spare if the job runs short, and at 3 spares if the job stops while
short. The MTBF and repair time are estimates; no vendor spare ratio is
claimed.

## When the utility asks for less (DCI-295)

Two events, `curtail` (`value` is the fraction of facility MW to shed,
`noticeMin` the warning, `method` one of `clock`, `shrink`, `stop`) and
`end-curtail`. The target is `min(budget, (1 − value) × last hour's draw)`.
A run without the event is byte-identical to before, and the new event
fields leave the wire at their defaults.

- **clock**: DCI-084's cap with the target in place of the budget. Past the
  half-clock floor the engine sheds utilization and the log says the clock
  alone could not carry the cut.
- **shrink**: the most GPUs that fit under the target keep running and the
  rest sit at idle draw; a restart (the build's `restartMin`, 15 by default)
  at the smaller size and another at full size.
- **stop**: every GPU idle, one restart afterwards.
- Shrink and stop rewind to the last checkpoint unless the notice covers a
  checkpoint write.

Per GPU at full utilization (`backend/app/curtail.py`, idle 0.12, exponent
2.5, memory-bound share 0.3, all estimates):

| GPU power cut | Clock | Speed | Tokens lost (clock) | GPUs idled (shrink) |
|---|---|---|---|---|
| 10% | 0.953 | 0.967 | 3.3% | 11.4% |
| 20% | 0.902 | 0.929 | 7.1% | 22.7% |
| 30% | 0.846 | 0.887 | 11.3% | 34.1% |
| 40% | 0.785 | 0.839 | 16.1% | 45.5% |
| 60% | 0.633 | 0.711 | 28.9% | 68.2% |
| 72.4% (floor) | 0.500 | 0.588 | 41.2% | 82.3% |

The engine works on facility megawatts at the build's own utilization, so
the default factory (0.854 MW, 95.9% utilization) reads a little off the
table. A 20% request for two hours with 30 minutes' notice:

| Method | Met | Hours of output lost | What happened |
|---|---|---|---|
| clock | yes | 0.15 | clock 0.895, GPU power −21.2%, tokens/s −7.6% |
| shrink | yes | 0.93 | 140 of 576 GPUs idle (24.3%), two 15-minute restarts |
| stop | yes | 2.25 | site at its idle floor, 0.149 MW; one restart |

An 80% request holds the clock at 0.5 and sheds utilization to 16.4% (1.80
hours lost, against 2.20 by shrinking and 2.25 by stopping). With every GPU
idle the site still draws 17.5% of its baseline, so a request deeper than
82.5% is reported as not met.

`SimState.curtailment` (while in force) and `Summary.curtailment` carry the
ledger; `SimResponse.curtailment` sets the three methods side by side, and
`frontend/src/components/CurtailPanel.tsx` draws the table with a Play button
per method. Guided scenarios `the-utility-calls` and
`the-utility-calls-deep`, Explain entry `curtailment`.

Sourced: only that a request of this size is realistic. A 256-GPU cluster
held a 25% power reduction for three hours in a field demonstration
(https://arxiv.org/abs/2507.00909, abstract read 2026-12-19). Estimates:
idle draw, the exponent, the memory-bound share, the clock floor, the restart
time. No utility programme's terms (notice, duration, baseline measurement)
were read; the request is the reader's input. Limits: the rewind is the
engine's own (tokens since the last checkpoint), so at the default 60-minute
interval on a one-hour tick it is zero and shows only with a longer interval;
the notice is used only to decide whether a checkpoint fits; a shrunken job's
data demand is still counted at full size; elastic training is assumed for
shrink, and many jobs cannot do it.

## What we don't model

Parallelism strategy, network topology below one efficiency number,
storage behavior below one bandwidth number, batch-size dynamics, failure
clustering beyond deterministic MTBF arithmetic, electricity markets, or
real prices. Constants live in `backend/app/constants.py` with units and
a `source` field; several are arithmetic on public reporting (xAI
Colossus install pace — 1,500 racks in 122 days; Meta's Llama 3 405B
failure cadence — 419 interruptions in a 54-day snapshot on 16,384 GPUs —
and model-card throughput, ~140 tokens/s per H100, rounded to an
illustrative 200) and every estimate says so. Sub-hour losses round to the 1-hour
tick, which flatters checkpoint intervals at or below an hour.

## The map's coupling gauges

Each connector on the factory map is a gauge of what crosses it, read from
the current hour of the trace (`frontend/src/components/factoryCouplings.ts`,
tested by `npm test` in `frontend/` against traces saved from the engine;
`backend/tests/test_frontend_fixture.py` keeps that file equal to what the
engine emits). Data to compute: storage supply against demand, the shortfall
hatched and labelled with the idle-for-data share. Fabric and compute: the
share of each step the network keeps; the rest is the communication tax.
Power to compute: facility draw against the budget, its end turning red
when the engine caps clocks. Cooling and compute: the IT share of facility
power, 1/PUE, which is a share of power and not cooling capacity. The rack
grid lights the racks whose GPUs are online and outlines the ones that are
down. Block labels sit on a dark plate so they keep at least 4.5:1 contrast
on any fill.

## The balancer

"Balance this factory" (`POST /api/balance`, `backend/app/balance.py`)
searches storage bandwidth, oversubscription, rack count and checkpoint
interval for the lowest $/Mtok inside the power budget, and names the
constraint at each step: data, fabric, power or failures. It calls the
engine for every build it scores and adds no physics. The checkpoint
interval is set from the expected-waste arithmetic, seeded at Young/Daly.
The derivation, the hand checks and what the search does not capture are
in [`MODEL.md`](MODEL.md). The panel is hidden while the labs are open.

## Companion twins

The narrative twins this dashboard aggregates (linked from the app
footer): `DellPowerEdgeXE9712` (:5181), `DellPowerSwitchSN6000` (:5185),
`DellQuantumX800` (:5202), `DellIR7000` (:5182), `DellExascale` (:5184),
and `GPU` (:5173).

## Graded labs

Three labs (`#labs`, `#lab=<id>`), built to `docs/LAB_PATTERN.md`: the engine's
acceptance scenarios turned into problems with a twist. `backend/app/labs.py`
is pure (AST-checked); `GET /api/labs` and `POST /api/labs/{id}/grade` are its
HTTP edge, and a static build grades in the browser through the same module.
Delivered work is `effectiveGpus` — tokens kept (net of rollbacks) ÷ one GPU's
full-rate output over the whole 720 h run, dark hours zero — an illustrative
proxy, not a benchmark. Every constraint (the storage failure, the warm spell,
the budget, the run length, the stock job and prices) is measured from the
trace, never a locked control.

| Lab | Difficulty | The lesson |
|---|---|---|
| `feed-the-worst-day` — Feed the cluster on its worst day | 1 | Supply is what the platform delivers today, not what was bought: size storage for the day it runs at 50% (2 × demand), and no further. |
| `spend-the-megawatt` — Spend the megawatt | 2 | Under a fixed power ceiling a clock cap lets more racks do more work until the clock is on its half-speed floor (about 24 racks at 1 MW); past it idle watts take over and work falls. $/Mtok climbs with every rack either way: 9 racks beat the 40 the lab starts with. |
| `checkpoint-the-giant` — Checkpoint the giant | 3 | The interval alone cannot pass: storage sets t_ckpt, so it is the second checkpoint lever, and its 10 W per GB/s runs into the same megawatt wall as the GPUs. |

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
