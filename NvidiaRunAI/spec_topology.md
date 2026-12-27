# Node topology in NvidiaRunAI (DCI-103)

The pool is four servers of eight GPUs. The day as served places a gang on
the first free GPUs of a flat row of 32, so every 8-GPU gang it runs lands
across two servers, under all three policies (`r-sim` starts at 08:00 on GPUs
7 to 10, across servers 1 and 2, and every later gang inherits the offset).
This file derives what that costs, when waiting for a whole server beats
starting split, how much a by-server scheduler fragments, and a priced
consolidation rule. Code: `backend/app/engine.py` (`node_slots`,
`consolidation_plan`, the `placement` and `consolidation` arguments of `run`),
`backend/app/topology_day.py`, `GET /api/topology`. Tables:
`scripts/runai_frag_tables.py`. Tests: `backend/tests/test_topology.py`.

Everything here is illustrative except the two cited facts: the ring
all-reduce's traffic factor and the XE9680 twin's link speeds.

## 1. What a split gang costs

A ring all-reduce over `n` ranks moves `2 (n − 1) / n` times the buffer
through each rank's link, so its time is at best `t = (S / B) · 2 (n − 1) / n`
with `B` the per-rank bandwidth (NVIDIA, nccl-tests `doc/PERFORMANCE.md`,
read 2026-12-10). A ring runs at its slowest hop.

Take synchronous data-parallel training on `p = 8` GPUs exchanging `M`
bytes of gradient per step. With `B_n` NVLink per GPU each way and `B_x`
scale-out per GPU each way:

- **One server:** every hop is NVLink, `t_w = 2 · 7/8 · M / B_n = 1.75 M / B_n`.
- **Flat ring over two servers:** two hops cross the network, so the ring
  runs at `B_x`: `t_f = 1.75 M / B_x`, ratio `r_f = B_n / B_x`.
- **Hierarchical, 4 + 4:** reduce-scatter inside each half
  (`(3/4) M / B_n`), all-reduce the quarter-shards across the two servers on
  all four NICs in parallel (`2 · (1/2) · (M/4) / B_x`), all-gather inside
  each half (`(3/4) M / B_n`):
  `t_h = 1.5 M / B_n + 0.25 M / B_x`, `r_h = (1.5 + 0.25 B_n/B_x) / 1.75`.

General split, `k` servers holding `a_1 … a_k` GPUs (`allreduce_ratio`):
the inside term is set by the largest part, `2 (a_max − 1)/a_max · M / B_n`,
and the across term by the smallest, whose shard `M / a_min` is the largest:
`2 (k − 1)/k · (M / a_min) / B_x`. For 4 + 4 this is the expression above.

The repo's XE9680 twin gives 900 GB/s of NVLink per GPU (450 each way) and
one 400 Gb/s NIC per GPU (50 GB/s each way): `B_n / B_x = 9`, so
`r_f = 9` and `r_h = 3.75 / 1.75 = 2.143`.

If a share `f` of a step is non-overlapped exchange on one server, the split
step is `σ = 1 + f (r − 1)`. At `f = 0.15`: `σ = 2.2` on a flat ring and
`1.171` hierarchical (`test_allreduce_ratios`).

**What the day actually does.** The day's gangs do not split 4 + 4. Under
flat placement Vision's training gang holds GPUs 11 to 18 (6 on server 2,
2 on server 3), so its hierarchical ratio is
`(2·5/6 + 2·(1/2)·9/2) / 1.75 = 3.52` and its step `x1.38` at `f = 0.15`;
NLP's fine-tune also splits 6 + 2 (`x1.50` at `f = 0.20`). On the
split-gang day the fine-tune spans three servers, 4 + 2 + 2 (`x1.66`). The
twin uses the hierarchical form, the cheaper of the two, so its cost
figures are a lower bound for this model.

The share `f` is illustrative per workload (0.05 to 0.20) and the trace does
not slow progress by `σ`: the ledgers stay exact and the cost is reported
beside them as `straddleCostGpuMinutes`, `Σ gpus · dt · (1 − 1/σ)` over
intervals a training workload spends split.

## 2. Wait for a server, or start split?

Starting split after `W_s` finishes after `W_s + σ T`; waiting for a whole
server finishes after `W_w + T`, with `T` the work time on one server.
Waiting wins exactly when

    W_w + T < W_s + σ T   ⇔   σ > 1 + (W_w − W_s) / T,

so an extra wait up to `T (σ − 1)` is worth paying. For the day's gangs
(`GangCrossover`, split 4 + 4 for comparability):

| Gang | T | f | σ hierarchical | worth waiting | σ flat ring | worth waiting |
|---|---|---|---|---|---|---|
| v-train | 540 min | 0.15 | 1.171 | 92.6 min | 2.2 | 648 min |
| v-sweep | 900 min | 0.05 | 1.057 | 51.4 min | 1.4 | 360 min |
| n-finetune | 900 min | 0.20 | 1.229 | 205.7 min | 2.6 | 1,440 min |

Straddling is a short-job tactic: for jobs of hundreds of minutes, a wait of
an hour is worth it unless `f` is a few percent and the all-reduce is
hierarchical.

## 3. How much a by-server pool fragments

Fragmentation is the event "a whole-server gang waits while at least 8 GPUs
are idle and no server is empty". A seeded event simulation
(`scripts/runai_frag_tables.py`): 4 × 8 GPUs; sizes 1, 2, 4, 8 GPUs with
probabilities 0.30, 0.25, 0.25, 0.20; exponential work, mean 60 minutes;
Poisson arrivals at the stated load; first come, first served with backfill
of any job that fits past a waiting gang; seeds 1, 2 and 3, 33,000 simulated
hours each after a 100-hour warm-up, averaged.

| Load | Placement | Mean wait, 8-GPU gang | Mean wait, smaller | Time stranded | Gangs straddling |
|---|---|---|---|---|---|
| 0.6 | flat | 13.2 min | 2.4 min | 0.0% | 95.3% |
| 0.6 | first fit | 25.1 min | 2.2 min | 7.1% | 0.0% |
| 0.6 | worst fit (spread) | 44.8 min | 2.5 min | 20.5% | 0.0% |
| 0.6 | best fit | 25.1 min | 2.2 min | 6.9% | 0.0% |
| 0.8 | flat | 62.5 min | 11.7 min | 0.0% | 97.9% |
| 0.8 | first fit | 111.0 min | 13.7 min | 11.2% | 0.0% |
| 0.8 | worst fit (spread) | 148.6 min | 15.5 min | 19.6% | 0.0% |
| 0.8 | best fit | 112.7 min | 13.8 min | 11.3% | 0.0% |

Against the item's table every gang wait, stranded share and straddling
share is within 5%; the smaller-job wait under flat at 0.8 is 5.4% high
(11.7 against 11.1). The readings stand: spreading small jobs is the worst
rule for gangs, best and first fit are within noise, and the flat
scheduler's short waits are bought with 95 to 98% of gangs split, which
section 2 prices.

**Exact check.** Two servers, jobs of 4 or 8 GPUs (probability 0.5 each),
load 0.6, best fit, FIFO with backfill, queue capped at 6 (an arrival that
finds 6 waiting is turned away, in both models). A server holds 0, 1 or 2
four-GPU jobs or one gang; the state is the pair of server states and the
queue in arrival order, because the order decides who takes a server that a
gang leaves empty. The chain is solved by Gauss–Seidel; the stranded
probability is the mass on "both servers half full and a gang waiting".
Exact 0.0086, simulated (400,000 hours × 3 seeds) 0.0086
(`test_ctmc_agrees_with_the_simulator`; the difference is below 0.0001).

## 4. Consolidation, priced

When a gang waits, at least 8 GPUs are idle and no server is empty, the
scheduler can empty the server with the fewest busy GPUs by moving its jobs
(best fit) onto the other servers' idle GPUs. Each moved job of `s_i` GPUs
loses the work since its last checkpoint, `ℓ_i`, and a restart `R`:

    cost = Σ s_i (ℓ_i + R)    GPU-minutes.

The benefit is the gang's GPUs times the time that server would take to
empty by itself.

**With memoryless work** (the steady-state study only), each of the `m`
jobs on the server has an exponential remaining time of mean `T̄`, and the
server empties at their maximum. `P(max ≤ t) = (1 − e^{−t/T̄})^m`, so

    E[max] = ∫₀^∞ 1 − (1 − e^{−t/T̄})^m dt = T̄ · H_m,  H_m = 1 + 1/2 + … + 1/m.

(Proof: substitute `u = 1 − e^{−t/T̄}`, `dt = T̄ du / (1 − u)`; the
integrand becomes `T̄ (1 − u^m)/(1 − u) = T̄ (1 + u + … + u^{m−1})`, whose
integral over `[0, 1]` is `T̄ H_m`. Equivalently, the minimum of `j`
exponentials has mean `T̄ / j`, and the server waits through the minimum of
`m`, then of `m − 1`, and so on.) `test_expected_max_of_exponentials_is_harmonic`
checks it by integration. So

    move  iff  8 · H_m · T̄ > Σ s_i (ℓ_i + R).

**With known work** (the engine, `consolidation_plan`), `H_m · T̄` is
replaced by the largest remaining work on the server. Only running
preemptible training workloads move, and only for an in-quota gang of a
whole server; nothing moves while any server is empty.

Seeded results, best fit, load 0.8, same mix (checkpoint at a multiple of
the stated interval of work done):

| Checkpoint interval, restart | Rule | 8-GPU wait | Smaller wait | GPU-minutes lost | Consolidations per day | Jobs moved per day |
|---|---|---|---|---|---|---|
| — | none | 112.7 min | 13.8 min | 0 | 0 | 0 |
| 30 min, 5 min | priced | 72.0 min | 13.2 min | 0.87% of busy | 6.3 | 10.0 |
| 120 min, 10 min | priced | 79.1 min | 14.5 min | 2.32% of busy | 6.3 | 10.1 |
| 120 min, 10 min | always | 79.2 min | 14.5 min | 2.36% of busy | 6.3 | 10.1 |

Differences from the item's table: the gang waits come out 5 to 10% higher
(72.0 against 68.5 and 79.1 against 71.9), the losses 7 to 8% lower, and the
item's "moves per day" of 10.9 to 11.1 is close to the jobs moved per day
here (10.0 to 10.1), not the consolidations per day (6.3). The honest finding the item predicted holds:
the rule picks the least-busy server, its cost is usually one or two small
jobs, and the priced test almost never refuses; it matters only when
checkpoints are rare or restarts slow. Consolidation recovers most of the
gap to the flat scheduler without splitting a single gang.

## 5. The twin's own day under best fit by server

`run("reclaim", placement="node")` gives (servers as the map numbers them):

| Step | Server 1 | Server 2 | Server 3 | Server 4 |
|---|---|---|---|---|
| 1 (08:00) | v-serve 4, n-notebooks 2 | r-sim 4 | — | — |
| 2 (09:00) | same | r-sim 4 | v-train 8 | — |
| 3 (10:00) | same | r-sim 4 | v-train 8 | v-sweep 8 |
| 4 (11:00) | + r-explore 2 (full) | r-sim 4, r-policy 4 | v-train 8 | v-sweep 8 |
| 6 (14:11) | full | full | v-train 8 | n-finetune 8 |
| 7 (18:00) | full | full | v-sweep 8 (resumed) | n-finetune 8 |

Every ledger, status, progress and loss is identical to the flat day under
all three policies (`test_node_placement_keeps_the_days_ledger`): topology
costs nothing on this day if the scheduler packs by server. The flat
scheduler's splits are an ordering accident, not forced by demand.

## 6. The split-gang day

The item asked for a guided day in which `r-sim` arrives first and the flat
scheduler splits all three gangs. On this demand that is the default day
already, and it never strands a GPU, because flat placement starts any gang
the idle count covers. So `the-split-gang` (`GET /api/topology?day=the-split-gang`)
is a different invented day, built so that two small jobs finish on two
servers before NLP's in-quota 8-GPU fine-tune arrives at 14:10, with 10 GPUs
idle (4 on server 2, 6 on server 4) and no server empty:

| Placement | What happens at 14:10 | Owner wait | Lost | Useful at 20:00 |
|---|---|---|---|---|
| first free GPU | the gang starts at once across servers 1, 2 and 4 (x1.66 a step, estimate) | 0 | 0 | 17,320 |
| best fit, no consolidation | the gang waits until 18:00: `gpusStrandedForGangs` 10, `guaranteesViolated` 1 | 230 min | 0 | 15,480 |
| best fit, consolidation | `n-eval` (2 GPUs) moves from server 4 to server 2: cost 2 × (10 + 5) = 30 against 8 × 230 = 1,840; the gang starts on server 4 | 0 | 30 | 17,530 |

Two counters change meaning under placement by server, and both are
topology-aware in `TopologyScheduleState`: `gpusIdleWhileJobsWait` counts a
waiting gang only if a placement exists (so it stays 0 while the 10 GPUs are
stranded, and `gpusStrandedForGangs` carries the event), and
`guaranteesViolated` asks whether a placement exists on the idle GPUs plus
those already being freed. By-server placement without consolidation breaks
the guarantee the twin's main lesson rests on; consolidation is how a
scheduler keeps it.

Reclaim under `node` adds victims, in the twin's order, until a placement
exists (KAI Scheduler's reclaim simulates placement the same way); on the
split-gang day nobody is over quota at 14:10, so there is nothing to
reclaim.

## What this is not

- Not KAI Scheduler's algorithm. KAI's README lists bin-packing and spread
  scheduling and workload consolidation, and its topology documentation
  selects a domain by bin-packing ("domains with less available resources
  relative to the workload request"); the twin's best fit is the same idea
  at one level, written for this pool.
- The trace does not slow a split workload's progress; `σ` is reported, not
  applied, because `f` is invented.
- Exponential work and Poisson arrivals are conveniences of the steady-state
  study; the engine uses the day's known work.
