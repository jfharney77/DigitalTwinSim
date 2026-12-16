# TI-077 PhysicsFleet: a failed node in one store cannot take another store's spare, and today the engine adds the two faults together
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The HA check counts faulted nodes across the whole fleet as if they were in one cluster.
At two nodes per site, two faults in two different stores are scored as a site with no
node left. Running the `edge-ha` preset with the edge workload for 365 days gives 244
outage minutes at 500 sites and 58,322 at 1,000 sites. The cliff is an artefact. At 500
sites the exposure flag is also set on 364 of 365 days, though each affected store is a
different one.

## Current state
`PhysicsFleet/backend/app/engine.py`: `repairs_due` is one fleet-wide list of return
days. In the HA branch `per_site_down = nodes_down  # worst case: same cluster`, then
`nodes_per - per_site_down >= 1` and `per_site_down <= tolerated` pick failover (2 min
per fault) or `no_headroom_outage_minutes` (240 min). Capacity is also pooled:
`nodes_healthy * vm_size_capacity >= demand_now` lets one store's spare capacity serve
another's VMs. `rebuild_target` uses the same fleet-wide count. Single-site products are
unaffected. `tests/test_properties.py` already holds two other edge findings as xfails
(negative availability, truck rolls counted twice); neither is this one.

## Proposed design
Give each fault a site, rotating deterministically (the `fault_node_days` blurb already
says faults rotate around the fleet): `repairs_due` becomes `(site, return_day)`. Then:
- headroom, tolerance and capacity are evaluated at the struck site;
- outage minutes are weighted by the share of sites affected, as the single-node truck
  branch already does with `/ max(sites, 1)`;
- exposure reports the number of exposed sites, and a day counts fully only for
  single-site fleets.
Output changes for multi-site scenarios with HA; that is the point, so accept the golden
digests with this reason. `sites == 1` stays byte-identical.
While in this code, fix or keep separately the two recorded xfails; do not fold them in
silently.

## Implementation steps
1. Add the failing test first: 500 and 1,000 sites, outage per site within a few percent
   of each other.
2. Change the fault bookkeeping and the HA, capacity and exposure branches.
3. Apply the same weighting to the no-headroom minutes and check `availability_pct`.
4. Re-read the guided-scenario narration (`disconnected`, `roll-out-500`) and lab
   thresholds against the new numbers.
5. `python3 scripts/golden.py --accept PhysicsFleet`.

## Acceptance criteria
- Doubling `sites` with all else fixed never changes outage minutes per site by more
  than one fault's worth.
- Two faults at different 2-node sites are two failovers, not an outage.
- Two faults at the same site still score the no-headroom outage.
- Every single-site preset's trace is byte-identical.
- The labs still grade, and each stated constraint is still reachable.

## Sources to confirm
No external source is needed. The measured figures above come from running the current
engine; fault rate, repair days and outage minutes remain estimates.

## Risks
Weighting site outages changes what "outage minutes" means for a fleet (per average
site). Name it in the label. Lab pass marks may move.
