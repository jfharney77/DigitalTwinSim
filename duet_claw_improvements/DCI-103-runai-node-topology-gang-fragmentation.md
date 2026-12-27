# DCI-103 Node topology in NvidiaRunAI: every 8-GPU gang in today's trace straddles two servers, what that costs, and a best-fit placement with priced consolidation that gives each gang a whole node

- **Category:** Intelligence
- **Tags:** Deep reasoning
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-07

## Summary

NvidiaRunAI's pool is 32 GPUs declared as four 8-GPU nodes
(`NODES = 4`, `GPUS_PER_NODE = 8`), and `PoolView` draws the four nodes.
But the scheduler treats the pool as one flat row of 32 slots: `_start`
binds "every GPU of the gang at once, packing from the first free GPU". Run
on the engine as it stands, all three 8-GPU gangs of the day (Vision's
training, the sweep and NLP's fine-tune) land across two servers, under
every one of the three policies. An 8-GPU training gang split 4 + 4 does
its gradient exchange over the scale-out network instead of NVLink, which
the repo's own XE9680 twin puts at 50 GB/s per GPU against 450 GB/s. The
README lists "node topology and fragmentation" as not modelled.

This item models it. It derives what straddling costs a training step, when
waiting for a whole node beats starting split, how much fragmentation a
node-aware scheduler suffers in steady state, and a consolidation rule that
moves small jobs only when the gang's expected wait outweighs the work the
moved jobs lose since their last checkpoint. On the twin's own day, a
best-fit node placement gives every 8-GPU gang a whole node with the same
allocated, idle and lost-GPU-minute ledger as today.

## Motivation

The twin's thesis, "a quota is a guarantee, not a fence", is about counts.
In a real Run:ai or KAI pool, a gang that needs a whole NVLink domain can
wait with eight GPUs idle, scattered over three nodes. That breaks the
twin's hero counter, `gpusIdleWhileJobsWait`, whose definition
(`idle_while_jobs_wait`) asks only whether the idle count covers a pending
gang. A reader who learns the counter is "exists to be 0" will be wrong on
any real cluster where placement matters. Topology is also the reason
schedulers consolidate, and consolidation is an eviction priced in the same
currency the twin already uses: GPU-minutes lost since the last checkpoint.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaRunAI/backend/app/engine.py`: `NODES = 4`, `GPUS_PER_NODE = 8`,
  `_free_slots` returns free slot indices, `_start` takes the first
  `job["gpus"]` of them, `_node_region(slot)` maps a slot to `node-1..4`
  for the map only. `idle_while_jobs_wait(idle, pending_gpus)` fits pending
  gangs against the idle count. `_DEMAND` holds eight workloads: services
  of 4 and 2 GPUs, training of 4, 8, 8, 4, 2 and 8 GPUs with 540 to 900
  minutes of work and 45 or 60 minute checkpoints.
- `NvidiaRunAI/frontend/src/components/PoolView.tsx` draws each node's
  eight GPUs in two rows of four, coloured by project; nothing marks a gang
  that crosses a node edge.
- `NvidiaRunAI/README.md`, "Not modelled": "node topology and
  fragmentation".
- `DellPowerEdgeXE9680/backend/app/anatomy.py`: "NVLink domain (900 GB/s
  per GPU on H100/H200)" in-box, and one 400 GbE NIC per GPU for scale-out.

Running the unchanged engine (short script) and mapping each workload's
slots to nodes:

| Step (clock) | 8-GPU gangs and the nodes they hold, `reclaim` policy |
|---|---|
| 2 (09:00) | v-train: nodes 2 and 3 |
| 3 (10:00) | v-train: 2, 3; v-sweep: 3, 4 |
| 6 (14:11) | v-train: 2, 3; n-finetune: 3, 4 |
| 7 (18:00) | n-finetune: 3, 4; v-sweep: 2, 3 |

(Nodes numbered 1 to 4 as the map numbers them.) `static` and `noreclaim`
give the same picture: every 8-GPU gang that runs in any of the three
counterfactuals straddles two nodes. The cause is order, not capacity:
`r-sim` (4 GPUs) starts at 08:00 on slots 6 to 9, already across nodes 1
and 2, and every later gang inherits the offset.

## The model

### 1. What a straddled gang costs

Take synchronous data-parallel training on `p = 8` GPUs exchanging `M`
bytes of gradient per step with ring all-reduce. The bandwidth term of a
ring all-reduce is `2 (p − 1)/p · M / B`, with `B` the slowest link on the
ring.

- Whole node: every hop is NVLink, `B = B_n`:
  `t_w = 1.75 · M / B_n`.
- Flat ring across two nodes: two hops are the NIC, `B = B_x`:
  `t_f = 1.75 · M / B_x`. The ratio is `r_f = B_n / B_x`.
- Hierarchical (reduce-scatter in each 4-GPU half, all-reduce the
  quarter-shards across the two nodes with all four NICs in parallel,
  all-gather in each half):
  `t_h = 2 · (3/4) · M / B_n + 2 · (1/2) · (M/4) / B_x
      = 1.5 · M / B_n + 0.25 · M / B_x`,
  so `r_h = t_h / t_w = (1.5 + 0.25 · B_n/B_x) / 1.75`.

With the XE9680 twin's figures, 900 GB/s per GPU of NVLink (450 GB/s each
way) and 400 Gb/s = 50 GB/s per GPU of scale-out, `B_n/B_x = 9`:
`r_f = 9`, `r_h = 3.75 / 1.75 = 2.14`.

If a fraction `f` of a step is non-overlapped communication when the gang
has a whole node, the straddled step is

    σ = 1 + f · (r − 1),

so a gang with `f = 0.15` runs 2.2 times slower on a flat ring and 1.17
times slower with a hierarchical all-reduce. `f` is a property of the
model and batch, so the twin carries it per workload (illustrative, with
the default stated).

### 2. Wait for a node, or start split?

A gang that starts split now finishes after `W_s + σ T`; one that waits for
a whole node finishes after `W_w + T`, with `T` its work time on a whole
node. Waiting wins exactly when

    σ > 1 + (W_w − W_s) / T.

For the twin's day the gangs carry 540 to 900 minutes of work, so a wait of
an hour is worth it whenever `σ > 1.07` to `1.11`: on a flat ring any
`f` above about 1 %, and with a hierarchical all-reduce any `f` above about
6 to 10 %. Straddling is a short-job tactic.

### 3. How much a node-aware pool fragments

Fragmentation is the event "a whole-node gang waits while at least 8 GPUs
are idle". Its long-run share, and the wait it causes, depend on the job
mix and the placement rule. A seeded event simulation (4 × 8 GPUs; sizes
1, 2, 4, 8 GPUs with probabilities 0.30, 0.25, 0.25, 0.20; exponential
work with mean 60 minutes; Poisson arrivals at the stated load; FIFO with
backfill of smaller jobs past a waiting gang; three seeds of about 33,000
simulated hours each, averaged) gives:

| Load | Placement | Mean wait, 8-GPU gang | Mean wait, smaller | Time stranded | Gangs straddling |
|---|---|---|---|---|---|
| 0.6 | flat (today's `_start`) | 13.5 min | 2.4 min | 0 % | 95.3 % |
| 0.6 | node, first fit | 25.6 min | 2.2 min | 7.1 % | 0 % |
| 0.6 | node, worst fit (spread) | 45.4 min | 2.5 min | 20.8 % | 0 % |
| 0.6 | node, best fit | 24.9 min | 2.2 min | 6.9 % | 0 % |
| 0.8 | flat | 59.9 min | 11.1 min | 0 % | 97.9 % |
| 0.8 | node, first fit | 110.5 min | 13.9 min | 11.2 % | 0 % |
| 0.8 | node, worst fit | 144.0 min | 15.0 min | 20.0 % | 0 % |
| 0.8 | node, best fit | 111.5 min | 13.6 min | 11.4 % | 0 % |

Three readings. Spreading small jobs (worst fit) is the worst policy for
gangs: it leaves no node empty. Best fit and first fit are within noise
here because first fit already packs from the left. And the flat
scheduler's short waits are bought with 95 to 98 % of gangs straddling,
which section 2 prices.

### 4. Consolidation, priced

When a gang waits, at least 8 GPUs are idle and no node is empty, the
scheduler can empty the node with the fewest busy GPUs by moving its jobs
(best fit) onto the other nodes' idle GPUs. Each moved job of `s_i` GPUs
loses the work since its last checkpoint, `ℓ_i`, plus a restart `R`:

    cost = Σ s_i (ℓ_i + R)    GPU-minutes.

The benefit is the gang's expected wait for that node to empty on its own,
times its 8 GPUs. With memoryless work times of mean `T̄`, the time for
`m` independent jobs to all finish is the maximum of `m` exponentials,
whose mean is `H_m · T̄` with `H_m = 1 + 1/2 + … + 1/m`. So

    move  iff  8 · H_m · T̄ > Σ s_i (ℓ_i + R).

(With known remaining work, replace `H_m · T̄` by the largest remaining
time on the node; the twin's workloads carry `work_minutes` and
`progress`, so it can use the exact value.)

Seeded results, best fit, load 0.8, same mix:

| Checkpoint interval, restart | Consolidation | 8-GPU wait | Smaller wait | GPU-minutes lost | Moves per day |
|---|---|---|---|---|---|
| — | none | 111.5 min | 13.6 min | 0 | 0 |
| 30 min, 5 min | priced rule | 68.5 min | 13.8 min | 0.94 % of busy | 10.9 |
| 120 min, 10 min | priced rule | 71.9 min | 14.6 min | 2.52 % of busy | 11.0 |
| 120 min, 10 min | always | 71.3 min | 14.5 min | 2.56 % of busy | 11.1 |

Consolidation recovers most of the gap to the flat scheduler (68.5 against
59.9 minutes) without a single straddled gang. With the gang now at 68.5
minutes, section 2's threshold for a 60-minute job falls to
`σ > 1 + 8.6/60 = 1.14`. An honest finding: because the rule picks the
least-busy node, its cost is usually one or two small jobs, and the
break-even test almost never refuses; it matters only when checkpoints are
rare or restarts are slow. The twin should show the rule and say so.

### 5. The twin's own day under node-aware best fit

Placing the day's demand by best fit over nodes (a gang of 8 needs an empty
node; ties go to the lowest node), worked by hand from `_DEMAND` and the
engine's order, gives under `reclaim`:

| Step | Node 1 | Node 2 | Node 3 | Node 4 |
|---|---|---|---|---|
| 1 (08:00) | v-serve 4, n-notebooks 2 | r-sim 4 | — | — |
| 2 (09:00) | same | r-sim 4 | v-train 8 | — |
| 3 (10:00) | same | r-sim 4 | v-train 8 | v-sweep 8 |
| 4 (11:00) | + r-explore 2 (full) | r-sim 4, r-policy 4 | v-train 8 | v-sweep 8 |
| 6 (14:11) | full | full | v-train 8 | n-finetune 8 |
| 7 (18:00) | full | full | v-sweep 8 (resumed) | n-finetune 8 |

Allocated and idle per step, the borrowed counts, the reclaim victim and
its 200 lost GPU-minutes are unchanged: topology costs nothing on this day
if the scheduler packs by node. That makes it a clean lesson: the flat
scheduler is not forced by demand; it is an ordering accident.

## Proposed design

Data model (`models.py`, camelCase as usual):

- `GpuInfo.node: int` (1 to 4) next to the existing `nodeRegion`.
- `WorkloadState.nodes: list[int]`, `straddles: bool`,
  `commFraction: float` (illustrative per workload), `stepSlowdown: float`
  (σ, 1.0 when whole-node).
- Counters per policy: `gangsStraddling`, `gpusStrandedForGangs` (idle GPUs
  while a gang that needs a whole node waits and no node is empty), and
  `consolidationLostGpuMinutes`.
- `PoolInfo.topology: "flat" | "node"` and
  `PoolInfo.linkRatio` (`B_n/B_x`, default 9 with its source line).

Engine:

- `place(job, topology)`: `flat` keeps `_start` exactly (the golden trace
  stays bit-for-bit under the default); `node` uses best fit over nodes,
  a gang of `g ≥ GPUS_PER_NODE` takes `⌈g / 8⌉` empty nodes, smaller jobs
  never cross a node edge.
- `idle_while_jobs_wait` becomes topology-aware under `node`: a pending
  gang fits only if a placement exists, not if the count covers it.
- `consolidate(jobs, now)`: section 4's rule with exact remaining work,
  deterministic tie-breaks, and the moved jobs' loss booked to
  `lost` in the GPU-minute ledger so `allocated == useful + lost +
  terminating` still holds.
- Step-time slowdown applies σ to a straddled training workload's progress
  rate, under `topology = "flat"` only when `slowdown = "on"` (default
  off, so today's trace and its ledgers are untouched).

Frontend: `PoolView` outlines each gang as one shape; a gang that crosses a
node edge gets a broken outline and "split across 2 nodes, × 2.2 per step";
a stranded GPU is hatched while a whole-node gang waits.

## Implementation steps

1. Write `NvidiaRunAI/spec_topology.md`: sections 1 to 4 with the
   all-reduce derivation re-checked against one cited collective-
   communication reference, the `H_m` result proved, the crossover
   inequality, and both tables re-computed by an independent script
   (`tools/runai_frag_tables.py`, seeded) rather than copied from here.
2. Exact check: for a 2-node pool with sizes {4, 8}, solve the
   continuous-time Markov chain for the stranded probability and compare
   with the simulator to three decimals.
3. Add the model fields and the `node` placement with the flat default;
   test that the default trace's golden digest is unchanged.
4. Pin section 5's table under `topology = "node"`, and the ledger
   invariants on both topologies.
5. Make the hero counter topology-aware and add a guided scenario,
   `the-split-gang`, where `r-sim` arrives first and the flat scheduler
   splits all three gangs; the node scheduler does not.
6. Add `consolidate` with tests: the rule's two branches, the booked loss,
   no consolidation while any node is empty.
7. Draw gang outlines, the split marker and stranded hatching in
   `PoolView`; update the README's "Not modelled" list.

## Acceptance criteria

- Under the default `flat` topology, every existing test and the golden
  digest pass unchanged.
- Under `node`, no workload of 8 or fewer GPUs spans two nodes on any step,
  and section 5's table holds.
- `gpusStrandedForGangs` is 0 on the twin's day under `node` and non-zero
  in `the-split-gang` under `flat`.
- The seeded tables reproduce within 5 % of the values above with the same
  seeds and mix, and the CTMC check agrees to 0.001.
- The consolidation loss appears in the GPU-minute ledger, and the identity
  `allocated == useful + lost + terminating` holds step by step.

## Effort estimate with reasoning

XL, deep reasoning, about 400k to 700k tokens: the all-reduce cost model,
the waiting-versus-splitting inequality and the consolidation rule each
need a derivation and an independent re-check; the steady-state tables
need a seeded simulator and an exact Markov check to trust it; and the
engine change must leave the existing trace, ledgers and golden digest
untouched under the default. Then three to four days of building.

## Risks

- `f` (the communication share of a step) is workload-specific and the
  twin has no source for it; it must be illustrative per workload, with the
  crossover shown as a function of `f` rather than a single verdict.
- Run:ai and KAI have their own placement and consolidation behaviour; the
  twin's node policy is a mental model, not a claim about KAI's algorithm.
  Read the KAI scheduler's documentation for its bin-packing and
  consolidation options before naming the policy in the UI.
- Exponential work times are an analytical convenience; the twin's day has
  known durations, so the engine should use exact remaining work and the
  spec should say where the `H_m` form is only for the steady-state study.

## Status history

- 2026-12-07: Proposed. `engine.py`, `PoolView.tsx` and the README read on
  `8a5be8a`; the node map of today's trace from running the unchanged
  engine; both steady-state tables from a seeded event simulation (three
  seeds); section 5 worked by hand.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing topology_day.py, TopologyPanel and tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
