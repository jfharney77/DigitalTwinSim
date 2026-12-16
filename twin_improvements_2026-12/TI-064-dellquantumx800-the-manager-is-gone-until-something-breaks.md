# TI-064 DellQuantumX800: Losing the subnet manager stops nothing, which is why nobody notices until a cable fails and no one repairs the routes
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin teaches that one manager programs the fabric and then leaves the data path. The obvious next question is what happens when it dies. Answer it: nothing, then something, and a standby manager is the fix.

## Current state
- `DellQuantumX800/backend/app/engine.py`: `MANAGER_PHASES = {"discover", "routes"}`; the manager is dark in every traffic step. There is one manager region and no failure of any kind.
- `linkStates` carries per-link load and credits, so a dead link can be expressed on the map.
- No other spec mentions the subnet manager.

## Proposed design
- `GET /api/fabric?scenario=manager-lost`: `steady → manager dies → steady, unchanged → a spine link fails → flows on it stalled → standby takes over → sweep → routes repaired → steady`.
- After the manager dies, every traffic counter equals the healthy step. Show that equality as the first result.
- When link leaf-l2:spine-s1 fails with no manager, routes still name it. Flows programmed over it wait; `packetsSentWithoutCredit` remains 0 and credits for that link stay at zero.
- New defaulted fields: `managerUp`, `standbyUp`, `deadLinks`, `flowsStranded`.
- The standby notices the missing master, sweeps, computes and installs routes; the sweep is the dwell, as route computation is in bring-up.
- A second control removes the standby: the trace ends stalled with the job hung.
- If the switches' own adaptive routing or self-healing can move traffic around a dead link without the manager, model that instead and say the manager is needed for what local repair cannot fix.
- Default trace byte-identical; `test_trace_pin.py` unchanged.

## Implementation steps
1. Read NVIDIA's UFM high-availability and OpenSM documentation on master/standby handover, and the Quantum switch self-healing features. Settle the last design bullet first.
2. Add `scenarios.py`; add a standby manager region to the map, beside the first.
3. Route, deep link, stranded-link styling.
4. Tests, tour unchanged, `smoke.json`.

## Acceptance criteria
- Step "manager dies" equals the previous step in every traffic field.
- After the link fails and before takeover, `flowsStranded > 0` and no packet is sent without credit.
- After takeover, no route uses the dead link and `flowsStranded == 0`.
- Without a standby the final step keeps `flowsStranded > 0`.
- Happy path unchanged.

## Sources to confirm
- Takeover time, sweep time and local rerouting behaviour: unread; illustrative until then.
- Whether the delivered platform runs the manager on a UFM appliance with a standby pair, as sold by Dell, is not established here.

## Risks
- Hardware fast reroute may make the stall far shorter than described; step 1 exists to catch that.
- A real job may time out and abort instead of waiting. Say the twin shows the fabric, not the collective library.
