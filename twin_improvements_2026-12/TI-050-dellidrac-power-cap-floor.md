# TI-050 DellIDRAC: a power cap is a request with a floor, and a budget below the floor is not met
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Operators use iDRAC to cap servers so more fit on a circuit. The twin lists no such decision. Show
what a cap can throttle, what it cannot, and what happens to a rack budgeted on caps.

## Current state
- `DellIDRAC/backend/app/engine.py` mentions power control at steady state and `BringUpState`
  carries only BMC standby watts.
- No "power cap" string appears in the engine, catalog, anatomy or use cases. No DCI spec for iDRAC
  covers it (DCI-004 and DCI-058 are prediction and memory).

## Proposed design
Page `#powercap`, `GET /api/powercap?cap=&load=&servers=&circuitW=`.
A host model: fans, drives, NICs and memory as a fixed part, CPU as a throttleable part with a
minimum-frequency floor. Delivered power = `max(cap, floor)`; performance falls with CPU power on a
stated curve. Timeline: load step, a short overshoot while the controller reacts, then the cap.
Show: the floor, the watts no cap removes, and `capMet`. Rack view: N servers x cap against the
circuit, with the same sum using the floor, so a budget below N x floor is flagged.
Example (estimates): fixed 220 W plus CPU floor 130 W gives a 350 W floor; a 300 W cap on 20
servers promises 6,000 W and delivers 7,000 W.

Add the capability to the catalog with its licence tier. Bring-up trace unchanged.

## Implementation steps
1. `powercap.py` (pure) with constants flagged as estimates.
2. Endpoint, panel, five-level captions, catalog entry.
3. Read Dell's iDRAC guide for the cap setting, its licence tier and its stated limits.

## Acceptance criteria
- Delivered power is never below the floor and never above uncapped demand.
- `capMet` is false exactly when cap < floor under load.
- Rack total equals the sum of servers.
- Lowering the cap never raises performance.
- `/api/bringup` is byte-identical.

## Sources to confirm
- Whether power capping needs Enterprise or Datacenter licence, and how fast it acts: Dell's iDRAC
  user guide; do not state either before reading it.
- All watts, the overshoot time and the performance curve are estimates.

## Risks
- A cap is not circuit protection; say breakers still need the nameplate or measured peak.
- Overlaps in spirit with PhysicsRackPower; link, do not model breakers here.
