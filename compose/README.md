# compose — the twins, coupled

The twins already cross-reference each other in prose. PhysicsCompute's
`data_feed_pct` slider *is* PhysicsStorage's `gpu_idle_due_to_data` gauge; the
XE9712's cold plate *is* the CDU's load. Until now a reader had to carry the
number across by hand.

This package makes the carry a piece of code with a test on it: **one engine's
trace becomes another engine's scenario, and an identity is asserted across the
seam.** A coupling without an identity would be a prose cross-reference with
extra steps, and is not admitted.

Design: [`docs/COMPOSITION_DESIGN.md`](../docs/COMPOSITION_DESIGN.md). Where
the build deviates from it, section "Implementation notes" at the bottom of
this file says so.

```
compose/
  loader.py        load each backend's app package under a private name
  resample.py      hold, mean_pool, steady_window, to_events — pure, integral-conserving
  seam.py          SeamResult, compare, per_tick, assert_seams
  chain.py         Chain, Link, run()
  loop.py          the fixed point that closes C1+C2
  executors.py     one executor per kind of chain
  couplings/       c1…c9: META, adapt(), check(), execute()
  catalog.py       the couplings and preset chains as data, prose at reading levels 1/3/5
  presets.py       the ten preset chains
  constants.py     the numbers neither engine on either side owns
  json_adapter.py  the same couplings over recorded JSON traces
  backend/app/     the only impure edge: FastAPI, :8048
  frontend/        the Couplings page, :5221
  tests/           the seam identities, as pytest
```

## Run it

```
./compose/scripts/start_all.sh        # backend :8048 background, frontend :5221 foreground
./compose/scripts/stop_all.sh
cd compose/backend && . .venv/bin/activate && python -m pytest ../tests -q
cd compose/frontend && npm run build
```

The twins' own servers do **not** need to be running: the engines are imported
and called in-process. Nothing here opens a socket to another app.

From Python:

```python
from compose import run, assert_seams
from compose.presets import chain

trace = run(chain("closed-loop"))
assert_seams(trace)          # raises on a broken seam; run() only reports one
```

## The nine seams

| | Seam | What crosses | Identity |
|---|---|---|---|
| C1 | PhysicsCompute (xe9712) → PhysicsCDU | rack liquid heat → tray-bank utilization | heat out equals heat in, per tick and over the run |
| C2 | PhysicsCDU → PhysicsCompute | supply temperature, IRC cap, pump flow, tripped banks | at the fixed point C1 still holds, supply agrees, and coupling can only cost tokens |
| C3 | PhysicsStorage (exascale) → PhysicsCompute | delivered ÷ demanded read IOPS → `data_feed_pct` | the two engines' "idle because data was late" gauges are the same number |
| C4 | PhysicsFabric → PhysicsAIFactory | gray-vs-healthy flow-completion time → step-time stretch | green in the fabric, lower tokens in the factory — both asserted |
| C5 | R760Thermal / PhysicsCompute → PhysicsRackPower | server wall watts → rack loads | watts are conserved across the seam |
| C6 | PhysicsResilience ⇄ PhysicsDataDomain | spread rate → ransomware event; entropy alarm → detection latency | both engines agree how much is encrypted; the RTO law is unchanged |
| C7 | PhysicsXR → PhysicsFleet | hostile site-days → a deterministic fault schedule | every injected fault is counted, and every admin hour is attributable |
| C8 | C1–C4 → PhysicsAIFactory | the capstone, fed by real engines | fed and aggregate agree, or the gap names a cause from a closed list |
| C9 | NvidiaMIG → NvidiaRunAI | GPU instances offered → the pool of schedulable devices | every offered device is allocated or idle, in devices and in SM slices, exactly |

C1 and C2 form the closed loop. The fixed point is over whole runs, not ticks:
fixed damping, a fixed iteration cap, a fixed convergence threshold, no
randomness — the same chain gives the same `CoupledTrace`, byte for byte.

**What the closed loop shows changed in November 2026.** `PhysicsCDU`'s silicon
target and trip moved from 63 / 65 °C to 85 / 87 °C (its README says why). The
CDU's controller used to cap on every warm day, and that cap was what came back
to the rack. Now the CDU reaches a 56 °C supply on the preset 29 °C day without
capping, and the rack's own protection acts first: `PhysicsCompute` throttles
when its coolant return passes 65 °C. In the preset chain the CDU's cap reads
100% on every pass, no bank trips under either IRC policy, and the tokens are
lost to the rack's throttle (6.48 M against 7.32 M open loop). That throttle is
bang-bang, so the settled run is a sawtooth and the loop needs 26 passes to
find it, where the old cap-driven loop took five. Two solver changes follow,
both in `compose/loop.py`: the supply series handed to the rack is
under-relaxed with the same damping as the cap, and the loop may not call
itself settled while that series is more than `fixed_point_supply_tol_c`
(0.5 °C) from the supply the CDU then produced.

**And again in December 2026.** `PhysicsCDU` replaced its lumped heat
exchanger (a 31 K approach) with a counterflow ε-NTU model at about 3 K
(`PhysicsCDU/MODEL.md`). Warm water alone is now absorbed, so the preset day
(`presets.WARM_WATER`) takes the facility supply to 40 °C at 200 s, the warmest
Dell states for the C7000, and starves the facility branch to 18% of its design
flow at 300 s. The CDU still never caps or trips in the preset chain; the rack's
throttle costs the tokens (5.84 M against 7.32 M open loop, 402 ticks
throttled), and the loop settles in 19 passes. C8's `warm_water` parameter takes
an optional `facilityFlowPct` (and `flowAtS`) for the same reason, and
`factory-fed-bad-day` uses it. `PhysicsFabric`'s gray link is now derived from
the link's SNR margin (DCI-033): at the default margin it costs the flows
crossing it 11.4%, FCT stretches ×1.15, and C4's token scale is 0.964 where the
old flat 35% penalty gave 0.710. In the bad-day chain the cooling, not the
fabric, is now the named cause of the token gap.

**C3 with a lost storage node (`storage-feed-node-loss`, TI-033).** The link
takes `node_loss: {at_h, pool}`. PhysicsStorage's exascale pool view reads the
configured node counts, so its own `fail-node` event does not move
`gpu_idle_due_to_data_pct`, and this package does not patch the engine. The
executor runs the storage scenario a second time with one node fewer in the
named pool and takes the hours from `at_h` on. That is exact for the gauge only
while each hour stands alone, so flash, closed-loop and node-changing scenarios
are refused. No rebuild traffic is modelled, the pool choice is a modelling
choice, and nothing here says what a real file system does with a lost node.
Each operating point then carries `gpuHoursOverStorageRun` (idle fraction ×
GPUs × utilisation × storage hours), a third identity checks the total against
the storage trace summed by hour, and the page states the difference: 1157.0
GPU-hours with the loss against 1106.6 without, 50.4 lost. The preset's hour and
demand were chosen so that the loss shows; with headroom it costs nothing.

## C9 and the NVIDIA twins

C1–C8 couple scenario engines: `simulate(Scenario)` in, a per-tick trace out.
The NVIDIA twins are narrative: `simulate()` takes nothing and returns one
fixed trace, with pure parameterised functions beside it. C9 is the first
coupling between two of them (`future_enhancements/47`), and it works the same
way with different plumbing. The source trace is NvidiaMIG's as served; the
target is NvidiaRunAI's own scheduler, `run(policy, pool_gpus, quotas)`, called
with a pool the adapter built.

**What crosses.** One MIG step says which GPU instances exist and are healthy.
An instance is offered when its phase is neither `none` nor `faulted`, which is
the rule NvidiaMIG's own `allocate_mig` uses. The pool is `gpus ×` that count;
each pool slot keeps the SM slices of the instance it stands for. Quotas are
the Run:ai twin's 12 : 12 : 8 re-apportioned to the pool by largest remainder,
unless the chain supplies its own.

**The identity, tolerance zero.** On every scheduler tick:

- `gpus × instances offered == devices allocated + devices idle`. Allocated is
  counted from the workload table and idle from the slot table, so a workload
  bound to a slot the partition never offered, or two workloads on one slot,
  breaks it (`test_the_seam_catches_a_scheduler_that_binds_what_was_not_offered`).
- `gpus × SM slices offered == SM slices bound + SM slices idle`. The left side
  is the MIG trace's slice ledger less any faulted instance.

And over the day: `devices × minutes == allocated + idle device-minutes`, read
from Run:ai's cumulative ledger. Devices and minutes are integers and slices
are 1.0 or 2.0, so the tolerances are 0, 1e-9 (float addition) and 0.

**Refused, not adjusted.** A MIG step with no instances (`whole`, `enable`) has
no partition to hand over (`NothingOffered`). Quotas that do not add up to the
devices offered are refused (`QuotasDoNotCoverThePool`): a quota is a guarantee
and has to be backed by a device.

**What the adapter adds, and says in the chain's notes.** The MIG twin draws one
H100; a pool is several, all cut the same way. Run:ai's scheduler in the twin
counts devices and treats them as interchangeable, while the partition is three
2g.20gb instances and one 1g.20gb, so equal device counts can hold unequal
compute; the second chart shows SM slices per project for that reason. The MIG
story lasts seconds and the Run:ai day lasts hours, so one MIG step fixes the
pool for the whole day and a mid-day fault is not replayed. The day's workloads
are Run:ai's own, written for whole GPUs; only counts are carried.

**One engine parameter was added.** `NvidiaRunAI/backend/app/engine.py::run`
gained `pool_gpus` and `quotas`, both defaulting to the twin's own pool and
projects, and it refuses quotas that do not add up to the pool. The twin's
trace is unchanged (`test_the_run_ai_twin_is_unchanged_by_the_parameter_it_gained`,
and NvidiaRunAI's own suite). This is the one place an engine was edited to be
coupled; the scheduler had the pool as a module constant and no event to move it.

Preset chain: `partition-to-pool` (eight GPUs × four instances = Run:ai's 32).

### Proposed and not admitted

The same proposal named two more seams. Neither has a real quantity that
crosses, so neither was built. `tests/test_not_admitted.py` pins the facts each
refusal rests on; if one of those tests fails, the reason has gone away.

- **Triton's batches → a NIM's GPU time.** NvidiaNIM models a container
  starting: profile selection, bytes downloaded, seconds to ready. It has no
  GPU time, queue or serving capacity for a batch to land on, so "GPU-seconds
  requested = granted + queued" would need the granted side invented. Its
  profiles name their own backend (`vllm-…`), which is not Triton. The one
  number that could cross is the instant the NIM turns ready, and that gives an
  ordering, not a conserved quantity: Triton's whole story is under a second,
  the NIM's start is hundreds, and a NIM that is not ready turns requests away
  instead of queueing them.
- **Kyber's busbar watts → PhysicsRackPower.** The Kyber twin's subject is a
  megawatt on an 800 V DC busbar with no AC-to-DC conversion in the rack.
  PhysicsRackPower is eight outlets of at most 2,000 W on three 230 V phases
  behind 16–32 A breakers and a rack UPS: the thing the 800 V design removes.
  At its lightest the busbar carries 300 kW, some twenty times the outlets and
  fourteen times the breakers. C5 already refuses the busbar-fed XE9712 on the
  same ground at 120 kW. Making it fit would mean dividing by a number neither
  engine owns.

That leaves the proposal's `quota → partition → serve` chain without a `serve`
leg. The preset stops at the pool.

## House rules kept

- **Pure, like the engines.** `compose/` imports no FastAPI, no `time`, no
  `random`, no file or network IO; `tests/test_purity.py` AST-checks every
  module with `twinkit.testing.assert_engine_is_pure`, and pins that only
  `loader.py` touches `importlib`.
- **The clock is in the frontend.** The playback interval lives in `App.tsx`.
- **Engines are not edited to be coupled.** Every adapter in C1–C8 uses events and
  fields an engine already has (C9 added one defaulted parameter; see above). Where an engine lacks the input a seam wants,
  the chain carries a note saying what the workaround costs (integer
  quantization, cap-as-demand, trace splicing) rather than hiding it.
- **Numbers stay illustrative.** Coupling two illustrative engines gives an
  illustrative result. Every `CoupledTrace` carries `illustrative: true` and
  the union of the estimated constants the seam touched, and the page prints
  them.
- **Reading levels.** Coupling blurbs and chain prose are authored at levels
  1/3/5 through the shared `L(...)` mechanism; the server resolves, as in every
  twin.

## The page

`#chains` (default) draws the chain as a row of engine cards joined by seam
connectors — each connector carries the identity it asserts and a live
`lhs = rhs` readout at the playback cursor, and turns red with the size of the
error when a seam does not hold. Below it the strip charts put the source
series and the target series it became on one time axis, with the seam chart
outlined: two curves that should lie on top of each other. The right-hand
column shows what the adapter wrote into the target's scenario, the target's
own validations (they still run), the divergences a fed chain names, and — for
a closed chain — a residual-per-iteration chart with a scrubber that steps
through the loop settling.

`#seams` is the nine couplings as a reference: fields read, inputs written,
units, time base, identity, tolerance, and the pytest that asserts it, plus the
seam constants with their sources.

| Route | Returns |
|---|---|
| `GET /api/couplings` | the nine couplings as data, reading-leveled |
| `GET /api/chains` | the preset chains, each with the body `POST /api/run/custom` takes |
| `GET /api/run?chain=<id>` | a preset chain's `CoupledTrace` (also the liveness GET) |
| `POST /api/run/custom` | an edited chain |
| `GET /api/constants` | the seam constants with unit, source and `estimated` |
| `GET /api/levels` | the shared reading-level scale |

## Static hosting

`scripts/build_static.py compose --verify` snapshots every GET, including one
file per preset chain (`frontend/static.json` enumerates the ids), so the page
runs from files with no backend — `scripts/build_site.sh compose` then
`scripts/smoke_static.sh compose`. `POST /api/run/custom` is deliberately
skipped: answering an arbitrary chain needs thirteen engines in the interpreter,
which is more than the in-browser bundle carries. Hosted, the page serves the
presets and says why a custom chain needs a server.

## PhysicsAIFactory's "fed by engines" mode

The capstone's README always said its `Scenario` shape "is the interface the
per-product engines could later feed". That mode is now a two-position control
on its page: **Aggregate** is the factory's own model (one efficiency number
per block), **Fed by engines** runs the chain `factory-fed` here and reads the
factory trace whose inputs came from Exascale's delivered throughput, the
XE9712's measured GPU watts, the CDU's pump power, and the fabric's
flow-completion time. The factory engine is unchanged in both. When the
composition server is not running, the control disables itself and shows the
start command; the floorplan stays on the aggregate run, because the seams
carry instrument values, not the map.

`compose/tests/test_c8.py` is the agreement test: tokens within 5%, facility MW
within 8%, idle within 2 points, PUE within 0.05 — wide on purpose, because the
job is to catch the two models drifting apart, not to pretend they are the same
model. Any larger gap must name a cause from a closed list (`stall_power`,
`hourly_rounding`, `cap_vs_shed`, `checkpoint_burst`, `gpu_tier_vs_detailed`,
`gray_fabric`), and an unexplained divergence fails the test.

## Implementation notes (deviations from the design)

- **The server lives in `compose/backend/app/`, not `compose/server/.`** Every
  shared script in the repo — `scripts/smoke.sh`, `scripts/build_static.py`,
  `scripts/build_site.sh`, `scripts/gen_components.py` — finds a component's
  server at `<dir>/backend/app/main.py`. Matching that got the smoke harness
  and static hosting for free. `compose/` still holds no `app` package of its
  own to claim in the root suite: the tests import `compose.*`, and
  `tests/test_api_surface.py` loads the server module from its path.
- **The POST route is `/api/run/custom`, not a POST on `/api/run`.** Splitting
  them is what lets a static build snapshot the presets and skip the one route
  a browser cannot answer.
- **No `bake.py`.** The design proposed a separate baker writing
  `frontend/public/baked/`. The repo grew a general snapshot builder in the
  meantime (`docs/STATIC_HOSTING.md`), which does the same job through
  `apiFetch`, keeps one naming contract instead of two, and needs no committed
  generated files.
- **Two extra `Divergence` causes** — `gpu_tier_vs_detailed` and `gray_fabric`
  — were added to the closed list while building C8: the design's four could
  not name gaps the chain actually produces, and an unexplained divergence
  fails the test rather than being rounded away.
- **Narrative twins load without `constants.py`.** `loader.NARRATIVE_COMPONENTS`
  (NvidiaMIG, NvidiaRunAI) names twins whose `simulate()` takes no scenario.
  `EngineHandle.constants` is `None` for them and the scenario-shaped members
  (`Scenario`, `validate`, `runner.run_engine`) are not used; C9's executor calls
  the engines' own pure functions.
- **A fourth time unit, `min`.** Run:ai's scheduler ticks in minutes at uneven
  intervals (0, 60, …, 430, 431, …, 780). `Stage.time_unit` and
  `CoupledTrace.time_unit` accept `"min"`, and C9's timeline carries the minute
  of each tick as `t` instead of an index.
- **The closed loop under-relaxes the supply series as well as the cap**, and
  requires the two engines' supply to agree within 0.5 °C before it settles
  (November 2026; see "What the closed loop shows changed" above). The design
  damped only the carried cap. `fixed_point_max_iter` went from 48 to 64.
- **Two of the three NVIDIA couplings in `future_enhancements/47` were not
  built.** See "Proposed and not admitted".
