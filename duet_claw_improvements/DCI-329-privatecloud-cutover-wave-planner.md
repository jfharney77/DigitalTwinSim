# DCI-329 Prove DellPrivateCloud's zero instead of typing it: a cutover planner for the hypervisor switch that puts no two instances of a service in the same wave, so a 40-VM tranche moves in three waves and about 109 minutes at four cutovers at a time, with 0 minutes of service downtime and 43 minutes of planned restarts for its three single-instance VMs (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

DellPrivateCloud's `switch` step moves a tranche of workloads from
VMware to Nutanix and holds `workload_downtime_seconds` at 0. The text
explains why that is fair: there is no live migration between
hypervisors, so each VM takes a cutover restart, and the restarts are
"rolled through redundant instances in maintenance windows;
single-instance machines take a planned restart that the counter does
not count". The engine types the 0. Nothing in the twin knows which
workloads are redundant, how the cutovers are grouped, or how long the
singletons are down.

This item adds a small planner that makes both numbers computed:

- **Service downtime** is 0 only if no two instances of one service are
  cut over in the same wave. That is graph colouring: services are
  cliques (a redundant pair is an edge, a triplet a triangle), so the
  fewest waves is the largest service's instance count.
- **Planned restart minutes** are the singletons' cutover times, which
  the counter leaves out. The twin should show them beside it.

Worked example (illustrative tranche, estimates): 40 VMs = 14 redundant
pairs, 3 triplets and 3 singletons. Each cutover takes 5 minutes plus
1 minute per GB of final change since the last replication pass.

| Wave | VMs | Cutover minutes | Makespan at 4 at a time |
|---|---|---|---|
| 1 (first instance of every service) | 17 | 159 | 44 |
| 2 (second instance) | 17 | 150 | 40 |
| 3 (third instances and the 3 singletons) | 6 | 78 | 25 |

About 109 minutes end to end, inside one four-hour window. Service
downtime 0; planned restarts 8 + 10 + 25 = 43 minutes. The naive plan,
"first 20 VMs this weekend, the rest next", puts both halves of 10
pairs into the same weekend's batch; whether they overlap then depends
on luck in the lane order, which is exactly what the planner removes.

## Motivation

- The twin's honesty rests on a sentence. A computed counter, with the
  singletons' minutes beside it, is the same honesty in a form a test can
  hold.
- Wave planning is the real work of a hypervisor exit, and the reason
  "you can change your mind" is not free. The twin can show its shape
  without pretending to be a migration tool.
- It is distinct from DCI-170 (the cost of fixed ratios over five years)
  and from the twin's catalog prose on conversion.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPrivateCloud/backend/app/engine.py`: `SERVING_PHASES` includes
  `switch` and `mixed`; every `CloudState` sets
  `workload_downtime_seconds=0` by hand; `workloads=120`; the `switch`
  step runs from 220 to 520 elapsed minutes with `cycle_cost=6`; the text
  at every reading level describes rolling cutovers and uncounted
  singleton restarts.
- `tests/test_engine.py` asserts the downtime counter holds at 0 through
  `SERVING_PHASES`, which is true by construction today.
- No model of services, instances or waves exists in the repo
  (`git grep -i -E "anti.?affinity|wave"` in the twin finds none).

## Proposed design

### Model (`DellPrivateCloud/backend/app/cutover.py`, pure)

- `Service(name, instances: list[Vm])`, `Vm(id, delta_gb)`.
- `cutover_minutes(vm) = FIXED_MIN + vm.delta_gb / SYNC_GB_PER_MIN`
  (5 and 1.0, estimates).
- `plan(services, lanes=4, window_min=240)`: instance j of every
  multi-instance service goes to wave j; singletons fill the wave with
  the smallest total time (largest first). Within a wave, LPT onto
  `lanes`. Waves run one after another with a health gate between them,
  so a wave starts only when the previous wave's services are whole.
  Returns waves, makespans, total minutes, and whether it fits the
  window (if not, it splits the plan over windows at wave boundaries).
- `service_downtime_s(plan)`: for each multi-instance service, the time
  during which none of its instances is up; 0 by construction, but
  computed from the schedule so a broken plan shows it.
- `planned_restart_s(plan)`: the singletons' cutover seconds.
- `naive_plan(vms, batch)`: by VM order, for the counterfactual.

The colouring is optimal here because services are disjoint cliques
(chromatic number = largest clique); the module docstring says so, and
a test checks that a planner given overlapping constraints (a VM that
must not share a wave with its database) falls back to DSatur and stays
valid.

### Trace

- `TRANCHE`: the 40-VM example above, as data with its estimate labels.
- `switch` step: `workload_downtime_seconds = service_downtime_s(plan)`
  (0) and a new optional `planned_restart_seconds` (2,580). The `mixed`
  and `steady` steps carry them forward.
- Counterfactual `naive_plan(batch=20)`: `cfServicesWithBothInstancesInOneBatch = 10`.
- The step's elapsed span stays 300 minutes: the plan's 109 minutes are
  the cutovers; replication, conversion and testing fill the rest, which
  the text already says.

### Frontend

A wave strip under the `switch` step: three columns, each VM a small
block sized by its minutes and coloured by service, singletons hatched,
with the two numbers (service downtime, planned restarts) beside it.

## Implementation steps

1. Write `cutover.py` with property tests: no wave contains two
   instances of one service; waves ≥ largest instance count and equal
   to it for disjoint services; LPT makespan ≤ 4/3 of optimal on small
   brute-forced cases; `service_downtime_s == 0` for valid plans and > 0
   when a test forces two instances into one lane at the same time.
2. Add `TRANCHE`, the optional `planned_restart_seconds` field (camelCase
   check against `types.ts`), compute the counters from the plan, add the
   counterfactual, regenerate the golden with a digest note.
3. Update the `switch` text to quote the computed figures (three waves,
   about 109 minutes, 43 minutes of planned restarts), at every level.
4. Draw the wave strip; run tests, build and smoke.

## Acceptance criteria

- `workload_downtime_seconds` is computed from a plan in every step that
  shows it; a test fails if the engine sets it by hand.
- The example tranche gives waves of 17, 17 and 6 VMs, makespans 44,
  40 and 25 minutes at 4 lanes, and 2,580 s of planned restarts.
- The naive counterfactual reports 10 services with both instances in
  one batch.
- All tranche sizes, deltas and rates sit in one table marked as
  estimates.

## Effort estimate

M, about 5 hours: the planner and its tests (2 h), engine wiring, golden
and text at five reading levels (2 h), the strip (1 h).

## Risks

- Real migrations have more constraints (licences, IP changes, guest
  tools, order between tiers). The planner models one: instances of a
  service never down together. The text says the rest is out of scope.
- Redundancy is not only about instance count (a pair behind a load
  balancer that is itself single is not redundant). The tranche marks the
  load balancer as a singleton, which is what the 25-minute restart is.

## Status history

- 2026-12-15: Proposed (catalog run, 04:00 ET slot). Example computed with
  a scratch script (deterministic deltas, LPT on 4 lanes). Engine read on
  `add-ai-factory-twins` (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
