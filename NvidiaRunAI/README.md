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
- No file in `frontend/public/`: the template ships none, and the map is the
  only drawing.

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
  Apache 2.0 since April 1, 2025 and is a CNCF Sandbox project. On October
  13, 2026 NVIDIA announced the full Run:ai platform as open source, with a
  Community Product on NGC (Helm chart, no subscription, no enterprise
  support) and supported commercial offerings continuing.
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
storage for checkpoints; fractions enforce memory and not compute; fractions
and MIG not on the same node; KAI's licence, date and CNCF status; the
October 2026 open source announcement and its terms.

**Illustrative (invented for the twin, labelled in the copy):** the pool (32
GPUs, four 8-GPU nodes), the three projects and their quotas, all eight
workloads, every time of day, the checkpoint intervals, the one-minute
eviction, GPU placement (first free GPU, gangs may span nodes), and every
GPU-minute total.

**The twin's own reading, labelled as such:** the order in which reclaim
picks a victim (the project furthest over quota, then lowest priority, then
most recently started); that a reclaim evicts only as many workloads as the
request needs; that over-quota GPUs go to whoever asks while any are idle
(the over-quota weights and time-based fairshare are not simulated, and the
trace never has two projects competing for the last idle GPUs); the
definitions of the two hero counters.

**Unpublished or not found:** the licences of the open-sourced platform
components other than KAI Scheduler (the announcement names none); a version
number for the open source release (one third-party page says 3.0,
unconfirmed, not used); the exact victim-selection rule for reclaim. The
date the CNCF accepted KAI Scheduler is given as December 2025 by one page
and as KubeCon Europe 2026 by another, so the copy gives no date. The docs
pages read carry no version label; third-party pages mention commercial
releases 2.24 and 2.25.

## Sources

All pages were read through a fetch tool that returns a summary, not the raw
page, so quotations in the copy are kept to short rule statements.

Opened:

- NVIDIA Run:ai docs, "How the Scheduler works" (self-hosted edition)
- NVIDIA Run:ai docs, "The Scheduler: concepts and principles" (self-hosted)
- NVIDIA Run:ai docs, "Workload priority and preemption" (SaaS edition)
- NVIDIA Run:ai docs, "Best practices: checkpointing preemptible training
  workloads" (SaaS edition)
- NVIDIA Developer Blog, April 1, 2025, "NVIDIA open sources Run:ai
  Scheduler to foster community collaboration"
- NVIDIA Developer Blog, October 13, 2026, "NVIDIA Run:ai is now open source
  as part of the NVIDIA DSX AI Factory Platform"
- GitHub, `kai-scheduler/KAI-Scheduler` (redirected from `NVIDIA/KAI-Scheduler`)

Read second-hand (search-result excerpts only, page not opened):

- NVIDIA Run:ai docs, "GPU fractions" and "GPU time-slicing" (the fractions
  and time-slicing catalog entries rest on these excerpts)
- Nebius and CNCF pages on the open source release and Sandbox status

Could not be opened: none was refused. No Dell or NVIDIA page returned an
error in this session.

## Not modelled

Consolidation, preemption inside a project, over-quota weights and
time-based fairshare, department-level quotas that bind, limits, CPU and
memory quotas, node topology and fragmentation, fractional GPUs, more than
one node pool, and inference autoscaling. Each is named in the catalog or
the anatomy where a reader would look for it.
