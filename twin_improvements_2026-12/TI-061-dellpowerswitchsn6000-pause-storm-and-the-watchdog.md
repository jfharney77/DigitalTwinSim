# TI-061 DellPowerSwitchSN6000: A lossless fabric's worst failure is silence, where one stuck receiver pauses the whole fabric and the cure is to drop packets on purpose
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
`droppedPackets` is 0 on every step, and the twin presents that as the product. Priority flow control has a matching failure: a receiver that never un-pauses. Add a pause-storm scenario and the watchdog that ends it by discarding.

## Current state
- `DellPowerSwitchSN6000/backend/app/engine.py` shows congestion at 98% with 40 PFC pauses a second, then relief by adaptive routing. Every pause is brief and ends by itself.
- The congestion text says pauses "can spread upstream hop by hop". No step shows it.
- `scenarios.py` holds one failure, `gray-link`, which is about corruption, not pausing.
- DCI-038 (incast fluid model in PhysicsFabric) names multi-hop PFC storms only as something not modelled.

## Proposed design
- `GET /api/fabric?scenario=pause-storm`: `steady → nic hangs → leaf queue fills → leaf pauses spines → spines pause leaves → fabric stopped → watchdog fires → port isolated → restored`.
- The hung endpoint sends pause continuously. Each switch behind it fills its share of buffer and pauses its own upstream for that traffic class.
- New defaulted fields: `pausedLinks`, `victimEndpoints`, `watchdogDropped`.
- During the storm: `droppedPackets` 0, `fabricTbps` near 0, every link status up, and flows to endpoints other than the hung one are stopped too. That last point is the lesson.
- The watchdog: after a stated interval with a queue paused, the switch discards that queue's packets for the hung port and ignores its pauses. `droppedPackets` rises; throughput returns for everyone else.
- A side control: watchdog off leaves the trace ending in the stopped state.
- Draw paused links on the fabric map in the order they pause.
- Default trace and `gray-link` stay byte-identical.

## Implementation steps
1. Confirm the watchdog feature, its default state and interval in the NOS documentation (SONiC PFC watchdog; NVIDIA Cumulus equivalent).
2. Add the trace to `scenarios.py`, with the spread computed from the map's adjacency, not typed per step.
3. Model fields, route, `#scenario=pause-storm`, map styling.
4. Tests for spread order and recovery; `smoke.json`.

## Acceptance criteria
- Links pause in adjacency order: endpoint-leaf, then leaf-spine, then spine-leaf.
- While stopped: `droppedPackets == 0`, all links up, `victimEndpoints` includes endpoints with no traffic to the hung one.
- After the watchdog: `droppedPackets > 0`, `victimEndpoints == 0`, only the hung port isolated.
- With the watchdog off, the last step still has `fabricTbps == 0`.
- Happy-path hash test unchanged.

## Sources to confirm
- Watchdog behaviour and timers on Spectrum-6 switches as Dell ships them: not read yet.
- The spread time, buffer share and throughput during the storm are illustrative.
- Whether end-to-end congestion control would slow senders before the spread completes: state that it cannot act on a receiver that signals only pause.

## Risks
- "Whole fabric" depends on traffic using one class and reaching the hung host. State that the drawn all-reduce does.
- Do not present the watchdog as a flaw in the zero-loss claim; it is the bound on it.
