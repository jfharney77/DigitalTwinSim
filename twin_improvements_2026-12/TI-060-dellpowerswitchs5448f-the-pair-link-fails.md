# TI-060 DellPowerSwitchS5448F: The dangerous failure of a switch pair is losing the link between two healthy switches, and the heartbeat is what decides who steps back
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace reloads one leaf, which is the easy case: the peer knows where it went. When the interconnect fails instead, both leaves are alive and can no longer agree. Add that failure, with and without a working heartbeat.

## Current state
- `DellPowerSwitchS5448F/backend/app/engine.py` runs `off → boot → pair → bond → traffic → stage → reload → rejoin → restore → steady`. Nothing fails.
- The map has `vlti` and `heartbeat` regions. `anatomy.py` describes the heartbeat as a backup check, and `_counters` has no input for either link being down.
- DCI-161 draws the upgrade and does not add a failure.

## Proposed design
- `GET /api/pair?scenario=vlti-down` and `?scenario=split-brain`, listed by `GET /api/scenarios`.
- `vlti-down`: interconnect fails, heartbeat alive. The secondary learns the primary is up and shuts its server-facing member ports. `bondsDown` 0, capacity 50%, `primaryLeaf` unchanged. A healthy switch is doing nothing on purpose.
- `split-brain`: interconnect and heartbeat both fail (for example both run through one failed path). Each leaf believes the other is dead; both keep forwarding with the same LACP system ID. `bondsDown` 0 and capacity 100% on every light, while `pairConsistent` is false and MAC learning has stopped being shared.
- New defaulted fields: `vltiUp`, `heartbeatUp`, `pairConsistent`, `leavesClaimingPrimary`.
- The lesson for the designer: keep the heartbeat on a path that cannot fail with the interconnect. Show it as a two-option build choice with its outcome.
- No traffic-loss percentage for split-brain: state what becomes wrong, not how many frames.
- The default trace stays byte-identical.

## Implementation steps
1. Read Dell's OS10 VLT reference (KB 000317732, already cited) for the interconnect-failure and heartbeat-failure behaviour; correct this design to what it says.
2. Add `scenarios.py` reusing `_counters` with the new inputs.
3. Draw the failed links and the held-down ports on `FabricView`.
4. Routes, deep links, leveled prose, tests, `smoke.json`.

## Acceptance criteria
- Happy path unchanged.
- `vlti-down`: `leavesForwarding` has one entry, `bondsDown == 0`, `capacityPercent == 50`, `leavesClaimingPrimary == 1`.
- `split-brain`: `leavesClaimingPrimary == 2`, `pairConsistent == false`, while `bondsDown == 0`.
- Recovery steps restore the interconnect first and end equal to the steady counters.
- `bonds_down` stays computed by the existing pure function.

## Sources to confirm
- Secondary-disables-ports behaviour, delay-restore on recovery, and what OS10 does with no heartbeat: to be read, not assumed. SONiC MC-LAG may differ; scope the scenario to OS10 and say so.
- Timings are illustrative apart from the two defaults the module already cites.

## Risks
- Vendor behaviour in split-brain has nuances (orphan ports, role preemption). Model only what the document states.
- Readers may take 50% as worse than split-brain's 100%. The step text must say the reverse and why.
