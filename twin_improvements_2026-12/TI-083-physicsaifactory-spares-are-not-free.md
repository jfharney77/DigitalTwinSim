# TI-083 PhysicsAIFactory: a failed GPU recovers at once only while a spare exists, and today the spare pool is infinite and free
- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Every MTBF failure costs a rollback and a 15-minute restart, then the cluster is whole
again. The engine comment says the node is swapped from spares, but no spare is bought,
powered or used up. With the default 576 GPUs, 50,000 h per-GPU MTBF and the 24 h repair
the engine already uses elsewhere, on average 0.28 GPUs are in repair: with no spare the
cluster is short 24 % of the time, with one 3.2 %, with two 0.3 % (Poisson, estimate).

## Current state
`PhysicsAIFactory/backend/app/engine.py` around line 304: `# node is swapped from
spares, so the count recovers at once`, and `stall_frac` covers only the restart. The
`fail-gpus` event does take GPUs offline for `REPAIR_H = 24`. Capex is `racks *
capex_musd_per_rack` with no spare term. Catalog items on spares (DCI-074, DCI-089,
DCI-065) concern other twins.

## Proposed design
Add `resilience.spareGpus` (optional, default `None`) and `repairH`. `None` keeps
today's behaviour exactly. With a number:
- each MTBF failure takes a spare if one is free and starts a repair; the repaired unit
  returns to the pool;
- with no spare, `online` drops until repair, and the job is taken to continue on fewer
  GPUs (stated assumption);
- spares add capex and idle power in proportion.
Summary gains `spareShortfallH`. A small table computes the Poisson shortfall
probability and $/Mtok for 0 to 4 spares, so the reader sees where buying one more stops
paying. The map's `compute` block shows spares free.

## Implementation steps
1. Add the fields with omit-default serialization, as `soft_errors` does.
2. Implement the pool in the failure branch; add property tests.
3. Add the panel and leveled copy; list `spares.py` in `twinkit` units if new units
   appear.
4. Note the granularity: a real swap is a tray or node, so offer a unit size.

## Acceptance criteria
- With `spareGpus=None` every preset's golden digest is unchanged.
- GPUs online plus GPUs in repair plus free spares equals installed plus spares on every
  tick.
- With a large pool, tokens equal today's; with 0 they are strictly lower.
- The Poisson function returns 0.242, 0.032 and 0.003 for P(N > 0, 1, 2) at mean 0.276.
- Spare capex and idle watts appear in cost and power balance.

## Sources to confirm
The MTBF default and 24 h repair are the repo's estimates. No vendor spare ratio is
claimed. State that a synchronous job may not run at any GPU count; check how DCI-012's
pace model treats that before reusing its wording.

## Risks
Deterministic failures arrive evenly, so the trace will show fewer overlaps than the
Poisson table. Say which is which on the panel.
