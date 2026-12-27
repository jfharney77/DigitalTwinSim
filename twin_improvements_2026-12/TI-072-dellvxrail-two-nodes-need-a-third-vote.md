# TI-072 DellVxRail: A two-node site survives losing either node or the witness, but not two of those three, in either order
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin names two nodes plus a witness as the smallest VxRail and uses it in a site design, but every trace has four or more hosts. Add the two-node failure sequence, where a vote held far away decides whether local virtual machines run.

## Current state
- `DellVxRail/backend/app/anatomy.py` states "2 nodes + a witness"; `usecases.py` describes a VD-4000 pair whose witness lets one node carry on if the two lose contact.
- `engine.py` is the four-node first run. `maintenance.py` and `nodeadd.py` are day-2 traces on four or more hosts.
- DCI-129's drain line has no layout for two hosts.

## Proposed design
- `GET /api/firstrun?scenario=two-node`, with its own two-node map, as `nodeadd` draws a fifth node.
- Each object has a copy on node A, a copy on node B and a witness component: 3 votes, available while at least 2 are reachable and one full copy is among them.
- Steps: healthy → witness link lost (nothing changes, VMs run, no margin) → node A fails → VMs stop, although node B holds a complete copy → link restored → VMs restart on B → A returns and resynchronises.
- Control for the order: node first, then link. State what the real product does in that order after step 1 below, since vSAN can adjust votes after a first failure.
- Fields: `votesReachable`, `votesNeeded`, `dataCopiesHealthy`, `vmsRunning`.
- A truth table of the eight up/down combinations, computed by the same function.
- Contrast the embedded witness card option already in the catalog: it removes the WAN link from the sum and shares the chassis fate.
- Default and existing scenarios byte-identical.

## Implementation steps
1. Read Broadcom's vSAN documentation on two-node clusters, witness loss and vote recalculation; decide the second ordering from it.
2. Add `twonode.py` with `available(node_a, node_b, witness)` and the trace.
3. Map variant, route entry in `SCENARIOS`, deep link, leveled prose.
4. Tests and `smoke.json`.

## Acceptance criteria
- `available` is true for exactly the states with two or more votes and at least one data copy (before any vote adjustment).
- Witness loss alone leaves `vmsRunning` at the healthy count.
- Witness unreachable, then a node lost: `vmsRunning == 0` with `dataCopiesHealthy == 1`.
- No data is reported lost at any step.
- Healthy first-run digest unchanged.

## Sources to confirm
- Vote counts, vote recalculation and HA restart behaviour: to be read; nothing above is taken from a page opened for this spec.
- Whether VxRail's embedded witness is current for the VD-4000: confirm from Dell.
- VM counts and timings are illustrative.

## Risks
- Secondary failure-protection inside each node changes the outcome for disk faults; keep the scenario to whole-node and witness faults and say so.
- The second ordering may well survive on current versions; the lesson must follow the documentation, not the simple vote count.
