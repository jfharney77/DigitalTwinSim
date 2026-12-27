# TI-081 DellPowerRack: the site recheck exists to catch what transit broke, and one reseated cable inside a rack ends the zero
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The `verify` step's own prose says a fault found inside a rack would be in-rack work on
site and the hero counter would no longer read 0. The twin never shows it. A scenario
does: one in-rack link fails the comparison with the factory record, a technician
reseats it, the rack is rechecked, and `inRackConnectionsMadeOnSite` reads 1. The
factory record turns a day of fault finding into a named port.

## Current state
`DellPowerRack/backend/app/engine.py`: `connection_ledger` counts each connection once
by the phase it is scheduled in, so the counter is 0 by schedule; step 8 `verify`
passes. There is no scenarios module. `factory.py` (DCI-215) is about queueing for test
bays and `RackView` work (DCI-151) draws factory threads. Neither models a transit
fault.

## Proposed design
Add `scenarios.py` with `loose-in-transit`: the happy path to `uplinks`, then
`verify-fails` (one internal link from `CONNECTIONS` is down; that rack is held),
`reseat`, `reverify`, and go-live for that rack after the other two. Extend the ledger
with a `remade: list[(phase, connection)]` argument defaulting to empty, so the count
comes from the same function. Show two clocks: with the factory record the port is
named; without it (a labelled what-if) the site tests links one by one, at an estimated
time per link over the rack's in-rack link count. Site hours exceed Dell's 6.5 h claim
and the copy says by how much. Default trace unchanged.

## Implementation steps
1. Add the `remade` argument to `connection_ledger` with a test that empty gives today's
   values.
2. Write the scenario, its leveled copy, `#scenario=loose-in-transit`, and failed-region
   drawing on the rack map.
3. Add `tests/test_scenarios.py` and a smoke route.

## Acceptance criteria
- The counter reads 0 until `reseat` and 1 after; factory plus site totals count the
  remade link once as a connection and once as a remake.
- The other two racks reach online on the nominal clock.
- The failed link is an internal one from the map's own list.
- Site hours for the held rack are greater than 6.5.
- `GET` of the default trace is byte-identical.

## Sources to confirm
Dell has not published the on-site acceptance procedure or what the controller compares;
keep the existing "twin's reading" label. Reseat and per-link test times are estimates.

## Risks
A scenario can read as a claim that racks arrive damaged. Say that no failure rate is
known and none is implied.
