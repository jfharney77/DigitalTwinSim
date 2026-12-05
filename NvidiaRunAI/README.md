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
evictions are the same arithmetic. `DellPowerEdgeXE9712/` is a rack whose
operations software, NVIDIA Mission Control, is one of the ways Run:ai is
delivered. `DellPrivateCloud/` pools infrastructure under one control plane;
this pools GPUs under one scheduler. `NvidiaMIG/` (a sibling built in the
same round, named and not depended on) is the fence done in hardware inside
one GPU. `DellPowerEdgeXE9680/` draws the 8-GPU server a node here stands for.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PoolView,LedgerTable,AnatomyPage,
           CatalogPage,UseCasePage,ScheduleControls,ScheduleCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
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

Tour: nine beats, 216 s, signature step **`borrowed-then-returned`** whose
`trace_cursor` is step 6 (compared by label, and by the identity of the
eight GPUs that changed hands).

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
workloads, every time of day, the checkpoint intervals, the one-minute
eviction, GPU placement (first free GPU, gangs may span nodes), and every
GPU-minute total.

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

Read second-hand: none.

Could not be opened: none.

## Not modelled

Consolidation, preemption inside a project, over-quota weights and
time-based fairshare, project and department rank, the guaranteed
min-runtime setting, semi-preemptible workloads, department-level quotas
that bind, limits, CPU and memory quotas, node topology and fragmentation,
fractional GPUs, more than one node pool, and inference autoscaling. All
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
