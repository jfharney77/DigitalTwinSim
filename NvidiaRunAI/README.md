# NvidiaRunAI — GPU-pool scheduling digital twin

Same architecture as the other twins in this repo, applied to **NVIDIA
Run:ai**: a GPU orchestration platform that runs on Kubernetes, and its
scheduler, which NVIDIA released as open source under the name **KAI
Scheduler**. It is software with no hardware of its own. The skin is the
repo's house style, not vendor branding; no NVIDIA logo or product image is
used.

The one idea: **a quota is a guarantee, not a fence.** Each project (a
team's scheduling queue on a node pool) has a deserved quota. Requests
inside it are allocated first. Preemptible workloads may then run over quota
on GPUs nobody is using, and when a project asks for GPUs inside its own
quota the scheduler reclaims them from projects running over quota. The
trace is one day on 32 GPUs shared by three projects.

Hero counters, both computed from the per-GPU and per-workload tables the
trace carries and both refused by the model at any value but 0:

- `gpusIdleWhileJobsWait` exists to be 0: idle GPUs that a waiting workload
  (a whole gang) would fit on. It is above 0 in the **static partition**
  counterfactual, a run of the same engine on the same demand.
- `guaranteesViolated` exists to be 0: projects waiting inside their own
  quota with nothing being freed for them. It is 1 for two steps in the
  **no-reclaim** counterfactual (borrowing with nothing taken back).

The honest cost is `lostGpuMinutes`: the evicted workload's work since its
last checkpoint, 25 minutes × 8 GPUs = 200 GPU-minutes, computed from its
progress and checkpoint interval. The step that incurs it is the unique
longest (`cycleCost` is derived from the loss).

Neighbours: `DellOpenManageEnterprise/` has the same shape one layer down (a
declared state and a control plane that closes the gap to it).
`PhysicsAIFactory/` works out checkpoint intervals for hardware failures;
evictions are the same arithmetic, and the section "Checkpoint intervals
from the interruption rate" below applies it to both. `DellPowerEdgeXE9712/` is a rack whose
operations software, NVIDIA Mission Control, is one of the ways Run:ai is
delivered. `DellPrivateCloud/` pools infrastructure under one control plane;
this pools GPUs under one scheduler. `NvidiaMIG/` (a sibling built in the
same round, named and not depended on) is the fence done in hardware inside
one GPU. `DellPowerEdgeXE9680/` draws the 8-GPU server a node here stands for.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py,
           app/{checkpointing,checkpoint_day,topology_day,topology_tables,power,power_day,dvfs}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PoolView,LedgerTable,AnatomyPage,
           CatalogPage,UseCasePage,ScheduleControls,ScheduleCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh, runai_frag_tables.py
```

- Run: `./scripts/start_all.sh` (backend :8112 background, frontend :5285
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8112` (`API_TARGET` overrides).
  Trace endpoint is `GET /api/schedule` returning `ScheduleResponse` (the
  trace plus the `pool`: projects, the day's demand, the three policies).
  Pages: `/` (trace), `#anatomy`, `#components`, `#usecases`, `#tour`, with
  `#phase=<name>` / `#step=N` deep links and `#tour/<stepId>`.
- The map is the only drawing; the one photograph in
  `frontend/public/photos/` is listed under Photos.

## The trace

Phase order, never regressing; nine steps:

`quotas → inquota (×2) → borrow (×2) → return → reclaim → resume → steady`

| Step | Clock | What happens | Allocated / idle | Borrowed |
|---|---|---|---|---|
| 0 | 07:00 | Quotas 12 / 12 / 8 declared, nothing submitted | 0 / 32 | 0 |
| 1 | 08:00 | Inference (4), notebooks (2), simulation training (4) start in quota | 10 / 22 | 0 |
| 2 | 09:00 | Vision's 8-GPU gang fills its quota | 18 / 14 | 0 |
| 3 | 10:00 | Vision's sweep runs 8 GPUs over quota | 26 / 6 | 8 |
| 4 | 11:00 | Robotics: 4 in quota, then 2 over quota | 32 / 0 | 10 |
| 5 | 14:10 | NLP asks for 8 inside its quota; the sweep is told to stop | 32 / 0 | 10 |
| 6 | 14:11 | Sweep evicted (200 GPU-min lost); NLP's job runs on its GPUs | 32 / 0 | 2 |
| 7 | 18:00 | Vision's gang finishes; the sweep resumes in quota from minute 225 | 32 / 0 | 2 |
| 8 | 20:00 | A Robotics run finishes; the day's ledger | 30 / 2 | 0 |

The engine is one small scheduler, `run(policy)`, called three times on the
same demand: `reclaim` (the trace), `static` and `noreclaim` (carried on
every state as `counterfactuals`). At 20:00: 20,312 useful GPU-minutes under
`reclaim`, 17,440 under `static` (one workload never runs), 20,520 under
`noreclaim` (NLP waits 230 minutes inside its own quota, against 1 minute).

## Invariants (`backend/tests/`)

Shared: `assert_trace_invariants` with a real `TraceProfile` (phases and
anatomy), `assert_deterministic`, `assert_engine_is_pure`,
`assert_tour_invariants`.

Ledgers, exact, no tolerance, recomputed in the tests from the tables:

- `allocated + idle == pool` on every step, counted from the GPU table.
- Per project, `allocated == withinQuota + overQuota`, counted from that
  project's GPUs.
- `borrowed + idle == Σ unused quota` on every step (holds because the
  quotas sum to the pool).
- GPU-minutes: `allocated + idle == 32 × elapsed`, and `allocated == useful
  + lost + terminating`, cumulatively and interval by interval.
- The GPU table and the workload table agree; a gang holds all of its GPUs
  or none.

Hero counters, both halves:

- `gpusIdleWhileJobsWait == 0` on every step, recomputed; and whenever
  anything is pending, nothing is idle. Under `static` it reads
  0, 0, 0, 8, 10, 2, 2, 2, 2.
- `guaranteesViolated == 0` on every step; every pending in-quota request
  has its GPUs idle or already terminating. The guarantee is genuinely
  tested (an in-quota request at 0 idle). Under `noreclaim` it reads 1 on
  the two steps where Run:ai reclaims.
- The model refuses a non-zero value for either.

Rules:

- Only preemptible workloads ever hold an over-quota GPU; a non-preemptible
  workload is never evicted and never waits.
- In-quota is placed before over quota inside one cycle.
- The reclaim takes only over-quota GPUs, only as many as the request needs
  (Robotics' 2 borrowed GPUs are untouched), and the freed GPUs are the ones
  the owner's workload lands on. It is not preemption by priority: both
  workloads are priority 40 and in different projects.
- Exactly one eviction. Lost work is `(progress − checkpointed) × GPUs`;
  the evicted workload keeps its checkpointed minutes and resumes from them,
  inside quota.
- The eviction step is the unique `cycleCost` maximum and its cost equals
  `lost // 25`.
- Every figure quoted in the step descriptions is pinned against the trace.

Geometry (`test_anatomy.py`): one pool band spans every project; no node
boundary coincides with a project boundary and there are four nodes for
three projects; each project is drawn as wide as its quota (12 : 12 : 8);
nothing sits between the queues and the pool; declaration above, supply
below; quotas sum to the GPUs drawn.

Tour: ten beats, 244 s, signature step **`borrowed-then-returned`** whose
`trace_cursor` is step 6 (compared by label, and by the identity of the
eight GPUs that changed hands). The beat after the cost,
`how-often-to-save`, gives the interval arithmetic below with its expected
figures and says the day's own saving is one draw.

## When it goes wrong: `non-preemptible-over-quota`

`GET /api/schedule?scenario=non-preemptible-over-quota` serves a second trace
(`backend/app/scenarios.py`, pure, run by the same `engine.run` and
`engine.build_trace`); `GET /api/scenarios` lists it, an unknown id is a 404,
and `#scenario=non-preemptible-over-quota` opens it in the UI. The happy path
is pinned byte-identical by digest in `tests/test_scenarios.py`.

The scenario was first specified as a borrower that cannot be interrupted,
with the quota's owner left waiting. NVIDIA's documentation rules that out: a
non-preemptible workload runs only inside deserved quota. So the trace plays
what the rule does. It is the same day with one change: Vision submits its
sweep at priority 125, which makes it non-preemptible.

| Step | Clock | What happens | `gpusIdleWhileJobsWait` |
|---|---|---|---|
| 0 | 08:00 | Three workloads start inside quota | 0 |
| 1 | 09:00 | Vision fills its quota | 0 |
| 2 | 10:00 | The sweep is over quota and may not borrow; it waits | 8 |
| 3 | 11:00 | A preemptible Robotics run borrows 2; the sweep still waits | 8 |
| 4 | 14:10 | NLP's in-quota request starts at once; nothing is evicted | 0 |
| 5 | 18:00 | The sweep starts inside quota after 480 minutes | 0 |
| 6 | 20:00 | 18,520 useful GPU-minutes (main trace 20,312) | 0 |

What still holds, as tests: no GPU is double-booked; a non-preemptible
workload never holds an over-quota GPU; `guaranteesViolated`, `evictions`,
`lostGpuMinutes` and `ownerWaitMinutes` are 0 all day; allocated + idle
GPU-minutes equal 32 × elapsed. The failure states use
`FailureScheduleState`, which lets the hero counter leave 0; the happy path's
`ScheduleState` still refuses it, and a test says so.

That a team would submit a sweep this way is the twin's reading. The rule
itself, the 100 threshold and the 125 priority are NVIDIA's documentation.

## Checkpoint intervals from the interruption rate

`GET /api/checkpointing?borrow_mean=<minutes>&level=` serves the same day
with one thing changed (DCI-104), and the trace page plays it under the
**Checkpoint intervals** switch (`#checkpoint=young`, `&mb=<minutes>` for
the slider). `GET /api/schedule` is untouched: its golden digests did not
move.

In the default day every training workload checkpoints at a fixed interval
(45 or 60 minutes) and a write is free. Here a write takes 2 minutes of the
workload's own time, and each training workload sets its interval from how
often it expects to be interrupted:

    w(τ) = δ/τ + τ/(2M)          share of time writing + share expected lost
    τ*   = √(2 δ M)              Young's interval; both terms equal √(δ/2M)

| Workload state | M | τ* | Waste at 45 min | at 60 min | at τ* |
|---|---|---|---|---|---|
| Borrowing | 250 min | 31.6 min | 13.4 % | 15.3 % | 12.6 % |
| In quota, 8 GPUs | 6,250 h | 20.4 h | 4.5 % | 3.3 % | 0.33 % |
| In quota, 4 GPUs | 12,500 h | 28.9 h | 4.4 % | 3.3 % | 0.23 % |
| In quota, 2 GPUs | 25,000 h | 40.8 h | 4.4 % | 3.3 % | 0.16 % |

A workload is **borrowing** while any of its GPUs is over quota (a reclaim
can come at any moment) and **in quota** otherwise (only hardware interrupts
it, `GPU_MTBF_HOURS / GPUs`). The interval is recomputed when a workload
starts or crosses its quota line, rounded to whole minutes, and capped at
the work it has left; a capped interval means nothing is written before the
workload finishes.

What the day shows at the defaults:

- The sweep borrows from 10:00 at 32 minutes. By 14:10 it has held its GPUs
  250 minutes, 14 of them in 7 writes: progress 236, last checkpoint 224. It
  loses 12 minutes × 8 = **96 GPU-minutes** where the default day loses 200,
  and has spent 112 GPU-minutes writing.
- That 96 is one draw. The interval sets the expected loss, half an interval
  per reclaim: 16 minutes at 32 against 22.5 at 45. The page, the step
  descriptions and the tour all say so.
- At 18:00 the sweep resumes inside quota. Young's interval there is 1,225
  minutes and 676 minutes of work are left, so it writes nothing more.
- The Robotics exploration run borrows its 2 GPUs all day, so it writes all
  day: 15 writes, 60 GPU-minutes, and at 20:00 it has 30 minutes of work
  left where the default day has it finished. No in-quota workload writes
  anything.
- The day's ledger: allocated 20,520 = useful 20,244 + lost 96 + 8 held
  during the eviction + 172 writing. Useful work is 68 GPU-minutes *below*
  the default day's 20,312, because the default day charges nothing for a
  write. The gain the formula promises is in expectation and on the in-quota
  side (0.33 % against 3.3 % for an hourly habit); one day with one reclaim
  does not show it as a total, and the page does not claim it does.

**Young or Daly.** `app/checkpointing.py` derives the first-order waste and
checks it against the renewal model (exponential interruptions, free
restart). At δ = 2, M = 250: Young 31.6 minutes, Daly's higher-order
interval 30.3, the renewal model's numerical optimum 30.3. Young's interval
is 1.3 minutes long there and costs 0.01 of a percentage point; the
first-order waste itself reads 12.6 % where the renewal model reads 12.1 %.
The engine uses Young's interval while δ/M is at most 0.1 and Daly's above
it. No slider position reaches the switch (the largest δ/M is 0.067); the
route accepts 10 to 1,440 minutes, and below 20 it is Daly's.

**Estimates, all three served with their basis and printed on the page:**
the 2-minute write (chosen for the twin, no source read); the 250 minutes
between reclaims (the day's own single reclaim, which is weak evidence, so
there is a slider: 30, 60, 120, 250, 480, 960); and 50,000 hours between
failures of one GPU (copied by value from `PhysicsAIFactory/`, where it is
illustrative; a test keeps the two equal). Young's and Daly's formulas are
stated from their derivations and checked numerically, not read from a
document opened for this twin. Changing an interval while a workload runs
assumes the training code allows it; some stacks fix it at launch, and the
18:00 step says so.

Invariants (`tests/test_checkpointing.py`, `tests/test_checkpoint_day.py`):
Young's optimum equalises the two terms and is the minimum; the table above
reproduces; Daly tracks the renewal optimum and the switch is at 0.1; the
default run carries no checkpoint state; every training workload's interval
is the formula's for its current state on every step, under all three
scheduling policies and eleven values of the reclaim interval, and changes
on the step its quota status changes; `allocated == useful + lost +
terminating + checkpointing` cumulatively and interval by interval; the hero
counters stay 0; every quoted figure is pinned against the trace.

## Node topology: gangs that span servers (DCI-103)

`GET /api/topology?day=day|the-split-gang&placement=flat|node&consolidate=on|off&level=`
serves the day with placement as a choice, and the trace page plays it under
the **Placement by server** switch (`#topology=node`, `#topology=flat`,
`&day=the-split-gang`, `&consolidate=off`). `GET /api/schedule` is untouched:
`placement=flat` is the same run, with the servers each workload is in.
Derivations, proofs and tables: [`spec_topology.md`](spec_topology.md).

- **The day as served splits every 8-GPU gang.** `_start` packs from the
  first free GPU, and `r-sim` at 08:00 sits across servers 1 and 2, so every
  later gang inherits the offset: each of the three 8-GPU gangs runs 6 + 2
  across two servers, under all three policies.
  The map outlines every multi-GPU workload and breaks the outline where it
  crosses a server edge.
- **What a split costs.** A ring all-reduce moves `2 (n − 1)/n` of the
  gradient per rank at its slowest link (nccl-tests' PERFORMANCE.md). With
  the XE9680 twin's 450 GB/s of NVLink and 50 GB/s of scale-out per GPU each
  way, a 4 + 4 split takes 2.14 times as long hierarchically and 9 times on a
  flat ring; a step whose exchange is a share `f` of it takes
  `σ = 1 + f (r − 1)` as long. `f` is illustrative per workload (0.05 to
  0.20), so the trace does not slow progress; `straddleCostGpuMinutes`
  reports the estimate beside unchanged ledgers (3,061 GPU-minutes by 20:00
  on the flat day).
- **Placed by server, best fit** (the twin's rule; KAI Scheduler's topology
  documentation selects a domain by bin-packing in the same spirit), every
  gang gets a whole server on the twin's own day and every ledger, status
  and loss is identical, 20,312 useful and 200 lost.
- **The split-gang day** strands a gang: two small jobs finish on two
  servers, and NLP's in-quota 8-GPU fine-tune arrives at 14:10 with 10 GPUs
  idle and no server empty. First free GPU starts it across servers 1, 2
  and 4. Best fit without consolidation leaves it waiting 230 minutes:
  `gpusStrandedForGangs` 10 and `guaranteesViolated` 1 for that step, the
  guarantee broken by placement. With consolidation the scheduler moves one
  2-GPU job (cost 2 × (10 + 5) = 30 GPU-minutes against 8 × 230 = 1,840 of
  waiting) and the gang starts at once on a whole server.
- **Counters.** Under `node`, `gpusIdleWhileJobsWait` counts a waiting gang
  only if a placement exists (it stays 0 while GPUs are stranded), and
  `guaranteesViolated` asks for a placement, not a count. Reclaim under
  `node` adds victims until a placement exists, as KAI's reclaim simulates
  placement.
- **Steady state.** `scripts/runai_frag_tables.py` (seeded, standard library)
  simulates an invented job mix on 4 × 8 GPUs for 33,000 hours × 3 seeds and
  checks itself against an exact Markov chain on a 2-server pool (0.0086
  both). Spreading small jobs is the worst rule for gangs; flat placement's
  short waits come with 95 to 98% of gangs split; priced consolidation cuts
  the gang wait at 80% load from 112.7 to 72.0 minutes for 0.87% of busy
  GPU time. The tables are served in the model and printed on the page.

Estimates: `f` per workload, the 5-minute restart after a move, the job mix
of the steady-state study. Invariants (`tests/test_topology.py`): the flat
run is the served day; under `node` no workload of 8 or fewer GPUs spans two
servers on any step, day, policy or consolidation setting; section 5 of the
spec holds; `allocated == useful + lost + terminating` step by step with the
consolidation loss in `lost`; both branches of the consolidation rule; no
consolidation while a server is empty; the `H_m` result by integration; the
steady-state table within 5% of the item's figures; the chain and simulator
within 0.001.

## A power budget for the pool (DCI-128)

`GET /api/power?budget_pct=50..100&policy=marginal|equal|cap|borrowers|weighted`
divides one facility cap (a share of the pool's full-clock draw at 11:00,
13.74 kW at 70%) among the workloads holding GPUs at each step of the day,
and the trace page shows it under the **Power budget** switch
(`#power=70&pp=marginal`): one clock per gang as a bar on each GPU, the
price of a watt, and the other policies beside the chosen one. The day's
schedule and its golden digests are untouched. Proofs and tables:
[`spec_power.md`](spec_power.md).

- **One clock per gang.** A synchronous gang steps at its slowest GPU, so
  an uneven split only buys waiting at the barrier. `wattsWastedAtBarriers`
  exists to be 0, and is on every step under every policy.
- **Equal marginal work per watt** is the optimum (work is concave in power)
  and is found by one bisection on the price. At 11:00 and 70% it keeps
  89.19% of full-clock work, against 88.94% for equal clocks, 88.79% for one
  watt cap per GPU and 86.52% for "borrowers slow first", which is the worst
  of the four below 90%. Evicting the sweep instead keeps 71.33% (72.57%
  with its GPUs powered down).
- **The item's price was wrong.** As proposed, the marginal kept the duty
  `u` in its denominator, the marginal of `n r` and not of the `n u r` it
  maximises; it held notebooks at full clock and lost to equal clocks below
  about 56% of full power. With `u` cancelled the optimum is never beaten
  at any budget from 50% to 100% (a test runs the item's price too).
- **Reclaim raises the price** at 14:11 (0.650 to 0.698 per kW per GPU):
  the fine-tune is less memory-bound than the sweep it replaces.

Estimates, all served with their basis: 700 W per GPU, idle at 12% of peak
and a DVFS exponent of 2.5 (both PhysicsAIFactory's, a test keeps them
equal), a clock floor of 0.5, and each workload's memory-bound share and
duty. `app/dvfs.py` is a copy of PhysicsAIFactory's helpers, checked equal by
a test. Caps are instantaneous here; real capping takes tens of
milliseconds.

## An owner that keeps coming back (TI-054)

`GET /api/thrash?period=&ownerMinutes=&checkpoint=&restart=&minRuntime=&grace=&level=`
(and `POST /api/thrash` with the same fields, which the hosted build runs in
the browser) asks what the borrowing sweep keeps when its GPUs are taken
again and again. The panel is under the trace (`#thrash=on`, with `&tp=`,
`&to=`, `&tk=`, `&tr=`, `&tm=`, `&tg=`). `GET /api/schedule` is untouched.
`app/thrash.py` is pure and in whole minutes.

The owner's next job arrives `period - ownerMinutes` after its last one ends.
One window of `x` minutes keeps `k * floor((x - R) / k)` minutes of work.

| period 30, owner 10, restart 2 | kept per window | GPU-minutes kept, 07:00 to 20:00 |
|---|---|---|
| saves every 30 | 0 of 20 | 0 of 4,160 held |
| saves every 15 | 15 of 20 | 3,120 |

- With no grace, nothing is saved exactly when `x < R + k`, where
  `x = max(period - ownerMinutes, minRuntime)`. The GPUs read as allocated
  throughout; `busyGpuMinutesThatSavedNothing` counts them.
- **A minimum runtime never lowers the work kept per window or the owner's
  wait per job, but it can lower the share of the day kept.** The kept work
  moves in steps of `k`, so minutes past the last save are thrown away and
  push the next window later: at `k = 15`, a minimum of 25 minutes keeps a
  smaller share of the day than 20. The spec asked for a share that never
  falls; that is not so, and a test pins the counterexample.
- **Grace to save on exit** is off by default. It keeps the work since the
  restart only if it covers the 2-minute write; a shorter one delays the
  owner and saves nothing extra.
- A strictly periodic owner is a worst case. The quota still holds: every
  owner job gets its GPUs, after at most the delay configured.

Assumed, not sourced: every duration; a minimum runtime counted from when the
borrower gets its GPUs, restart included; an eviction that takes no time
beyond the grace (the day above uses one minute); a periodic save that takes
no time and counts if it lands on the minute of the reclaim; a training script
that saves on the exit signal. Read on 2026-12-12:
[KAI Scheduler's Queue API](https://pkg.go.dev/github.com/kai-scheduler/KAI-scheduler/pkg/apis/scheduling/v2)
(`reclaimMinRuntime`),
[Run:ai 2.23 release notes](https://run-ai-docs.nvidia.com/self-hosted/2.23/getting-started/whats-new/whats-new-2-23)
(node-pool minimum guaranteed runtime) and
[Run:ai's checkpointing page](https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/workloads-in-nvidia-run-ai/using-training/checkpointing-preemptible-workloads)
(grace period 30 s by default, 5 minutes at most).

## Where research changed the brief

- **Reclaim, not preemption.** The brief said "the borrower's
  lowest-priority job is preempted". NVIDIA's documentation separates two
  actions: *reclaim* acts between projects and rests on fairness between
  queues, not on priority; *preempt* acts inside one project by priority.
  The trace's eviction is a reclaim, and both workloads have the same
  priority to make the point. Preempt and consolidate are described in the
  catalog and not simulated.
- **Only preemptible workloads may borrow.** Non-preemptible workloads
  (priority ≥ 100: inference 150, workspaces 125 by default) run only inside
  deserved quota and are never evicted. A consequence the trace does not
  show, stated in the catalog: a non-preemptible request over quota waits
  even when GPUs are idle.
- **Run:ai does not checkpoint for you.** "Preemption with checkpoint" in
  the brief became: the workload checkpoints itself, to shared storage; the
  platform stops it, requeues it and restarts it with the same startup
  script. A grace period (30 s default, up to 5 min) lets a workload save on
  the exit signal. The sweep in the trace has periodic checkpoints only.
- **Two counterfactuals, not one.** The static partition shows the cost of a
  fence; a second run, borrowing with no reclaim, is what makes
  `guaranteesViolated` a measured claim.
- **Open source is wider than the brief knew.** KAI Scheduler has been
  Apache 2.0 since April 1, 2025 and has been a CNCF Sandbox project since
  December 21, 2025 (CNCF's project page). On October 13, 2026 NVIDIA
  announced the full Run:ai platform as open source, with a Community
  Product on NGC (Helm chart, no subscription, no enterprise support) and
  supported commercial offerings continuing. The source is
  `dsx-ai-factory/run-ai` on GitHub, Apache 2.0, with releases numbered
  3.0.x (3.0.0 on September 7, 2026; 3.0.26 on November 16, 2026).
- **The twin was first written against the 2.26 documentation.** The
  current self-hosted documentation is version 3.0, at
  `docs.nvidia.com/run-ai`. The verification pass (see `VERIFICATION.md`)
  read both. The scheduling rules in the trace read the same in each.
  Three things differ in 3.0 and the catalog now says so: a
  semi-preemptible workload mode, GPU fractions enforced by CUDA 13.4
  in place of Run:ai's own implementation, and compute modes
  (time-slicing or SM-sharing) in place of the strict and fair
  time-slicing modes.
- **Fractional GPUs are not in the trace.** They are a second axis of
  sharing (memory split of one device). The trace uses whole GPUs so the
  ledgers stay integer; fractions, time-slicing and MIG are in the catalog.

## Sourced / illustrative / unpublished

**Sourced (NVIDIA's documentation and blog posts):** project, department and
node pool; deserved quota, over quota, over-quota weight, limit, fairshare;
in-quota before over quota; only preemptible workloads over quota;
non-preemptible in quota only; priority ≥ 100 non-preemptible; default
priorities 40 / 125 / 150; reclaim versus preempt; evicted workloads return
to pending and resume automatically; gang scheduling; the scheduling cycle
(snapshot, fair-share computation, allocate / consolidate / reclaim /
preempt); the 30-second default and 5-minute maximum to save on exit; shared
storage for checkpoints; fractions enforce memory and compute is a separate
setting; fractions and MIG not on the same node (2.26 documentation only);
KAI's licence, date and CNCF status and acceptance date; the October 2026
open source announcement and its terms; the platform repository, its Apache
2.0 licence and its 3.0.x releases. From KAI Scheduler's own documentation
and source: the conditions for a reclaim and the order in which victims are
considered.

**Illustrative (invented for the twin, labelled in the copy):** the pool (32
GPUs, four 8-GPU nodes), the three projects and their quotas, all eight
workloads, every time of day, the checkpoint intervals, the checkpoint
write time, the reclaim interval and the GPU failure interval behind the
checkpointing day (estimates; see that section), the one-minute
eviction, GPU placement (first free GPU, gangs may span nodes; best fit by
server under `GET /api/topology`), the split-gang day, the share of a step
spent on gradient exchange, the restart after a consolidation move, the
steady-state job mix, every power figure and per-workload power estimate
behind `GET /api/power`, and every GPU-minute total.

**The twin's own simplification, labelled as such:** the order in which
reclaim picks a victim (the project with the most GPUs over quota, then
lowest priority, then most recently started). KAI Scheduler's source gives
the real order: queues above their fair share or quota, in reverse
scheduling order (at equal queue priority, the largest
allocated-to-fair-share ratio first), then the lowest workload priority,
then the most recently created. Both pick Vision's sweep on this day, and
the engine was not changed.

**The twin's own reading, labelled as such:** that a reclaim evicts only as
many workloads as the request needs (KAI adds victims in order until a
simulation places the whole pending workload, which is consistent with it
and is not a stated minimum); that over-quota GPUs go to whoever asks while
any are idle
(the over-quota weights and time-based fairshare are not simulated, and the
trace never has two projects competing for the last idle GPUs); the
definitions of the two hero counters.

**Unpublished or not found:** a figure for the training grace period (the
checkpointing page gives 30 seconds and 5 minutes for the exit hook and
describes the grace period without a number); whether GPU fractions and MIG
can share a node in 3.0 (the sentence forbidding it is in the 2.26 page and
not in the 3.0 one); the fair-share weights a real pool like this one would
compute. Settled by the verification pass and no longer open: the platform
licence (Apache 2.0), its version (3.0.x), the reclaim victim order (KAI's
source) and the CNCF date (December 21, 2025; the onboarding issue in
`cncf/sandbox` closed on April 1, 2026, which is probably what the page
giving KubeCon Europe 2026 reported).

## Sources

Every source below was read as raw text on November 27, 2026 (markdown or
HTML fetched with curl, repositories cloned); `VERIFICATION.md` has one row
per source with what it settled. The first build read them through a fetch
tool that returns a summary.

Opened, raw text:

- NVIDIA Run:ai docs, self-hosted 3.0 (`docs.nvidia.com/run-ai`): "How the
  Scheduler Works", "The NVIDIA Run:ai Scheduler: Concepts and Principles",
  "Workload Priority and Preemption", "Best Practices: Checkpointing
  Preemptible Training Workloads", "GPU Memory Fractions", "GPU Compute
  Modes", "What's New in Version 3.0", "Migrate GPU Fractions"
- NVIDIA Run:ai docs, 2.26 (`run-ai-docs.nvidia.com`, self-hosted and SaaS):
  the same four scheduling pages, "GPU Fractions" and "GPU Time-Slicing"
- NVIDIA Developer Blog, April 1, 2025, "NVIDIA Open Sources Run:ai
  Scheduler to Foster Community Collaboration"
- NVIDIA Developer Blog, October 13, 2026, "NVIDIA Run:ai Is Now Open
  Source as Part of NVIDIA DSX AI Factory Platform"
- GitHub, `kai-scheduler/KAI-Scheduler` at commit 9b8f4b3 (README,
  CHANGELOG, `docs/scheduling-deep-dive`, `docs/fairness`, and the reclaim
  action, session and proportion plugin sources)
- GitHub, `dsx-ai-factory/run-ai` (LICENSE, README, CHANGELOG, SUPPORT,
  release list through the GitHub API)
- CNCF, KAI Scheduler project page; `cncf/sandbox` issues 372 and 458

Read as raw text on December 10, 2026, for DCI-103:

- NVIDIA, nccl-tests, `doc/PERFORMANCE.md`
  (https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md):
  the all-reduce's `2 (n − 1)/n` traffic factor and bus bandwidth
- KAI Scheduler, `docs/topology/README.md`
  (https://github.com/kai-scheduler/KAI-Scheduler/blob/main/docs/topology/README.md)
  and its README: topology-aware scheduling, bin-packing domain selection,
  bin-packing and spread strategies, workload consolidation

Read second-hand: none.

Could not be opened: none.

## Not modelled

Consolidation on the day as served (it is modelled, priced, under
`GET /api/topology`), preemption inside a project, over-quota weights and
time-based fairshare, project and department rank, the guaranteed
min-runtime setting, semi-preemptible workloads, department-level quotas
that bind, limits, CPU and memory quotas, topology above the server (racks, network
blocks) and any slowdown applied to progress (it is reported as an
estimate), fractional GPUs, more than one node pool, and inference autoscaling. All
but rank and min-runtime are named in the catalog or the anatomy where a
reader would look for them.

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
| `dgx-b200-gpu-board` | `in-quota-first` | `node-pool` | The eight-GPU board of an NVIDIA DGX B200 server, out of its chassis. Run:ai is software; a node in the pool it schedules is a server built around a board like this one. (Commons file "Nvidia DGX-B200-HGX.jpg") | Pokiiri · CC BY-SA 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia DGX", "Nvidia HGX", "Nvidia server rack", "GPU server Nvidia". Run:ai is software; the photograph is the GPU board of one server of the kind a pool is made of, and is captioned as that.
