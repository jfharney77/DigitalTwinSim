# TI-071 DellPrivateCloud: Changing hypervisor needs empty hosts before the first virtual machine moves, and a full estate has none
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The signature claim is that you can change your mind. A host runs one hypervisor, so conversion is a rolling evacuation that needs spare capacity. Add a wave planner that says how many hosts can be freed, how many waves, and when the answer is none.

## Current state
- `DellPrivateCloud/backend/app/engine.py` `switch` step: `compute_units` stays 48, `hypervisors_active` goes to 2. No host is shown being drained or reinstalled.
- The prose covers format conversion, per-VM cutover and service-level downtime, but not where the new hypervisor's hosts come from.
- `planner.py` (DCI-170) buys five years of growth; it does not plan a migration.

## Proposed design
- Pure module `waves.py`:
  - `free_hosts = floor(hosts × (1 − utilisation / ceiling))`;
  - `target_hosts = ceil(hosts × share_moving)`;
  - `waves = ceil(target_hosts / free_hosts)`, impossible when `free_hosts` is 0.
- Each wave drains, reinstalls and fills that many hosts; the source cluster releases as many again, so utilisation returns to its start.
- Worked case with estimates (48 hosts, 70% used, 80% ceiling, 40% of load moving): 6 hosts a wave, 20 target hosts, 4 waves. At 80% used: 0, and the move cannot start without buying hosts.
- Sliders for utilisation, ceiling, share moving and days per wave.
- Compute hosts change sides; the storage pool does not move, which is what disaggregation saves. Note the temporary extra copy of converted disks as a storage line.
- A small host strip on the estate map coloured by hypervisor per wave.
- The default trace stays byte-identical.

## Implementation steps
1. Add `waves.py` and tests.
2. Route `GET /api/waves`, panel on the trace page at the switch step, strip drawing.
3. Leveled explanation including the hyperconverged contrast: moving a node moves its disks too, so data must be re-protected first.
4. `smoke.json` interaction.

## Acceptance criteria
- Hosts on both sides always sum to 48 (plus any bought).
- Source utilisation during a wave never exceeds the ceiling.
- `free_hosts == 0` yields "cannot start" and the number of hosts to buy.
- Waves are non-increasing as utilisation falls.
- The trace and growth planner answers are unchanged.

## Sources to confirm
- That Dell Private Cloud reassigns a server between hypervisors by reinstalling it: confirm in Dell's automation documentation, and how long it takes.
- Utilisation, ceiling, share and wave duration are estimates.
- Licensing overlap during the move is not modelled; name it.

## Risks
- Memory, not an averaged utilisation, usually limits packing. State the single-resource simplification.
- A platform may require a minimum cluster size on the new side; add it as an input once sourced.
