# TI-057 DellConnectrixDS7710B: Two fabrics are only redundant if both were configured, and a host missed on fabric B looks healthy until fabric A stops
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin shows that the SAN, not the switch, is redundant. It assumes the operator built both halves correctly. The common way to lose that redundancy is to add a host and zone it on one fabric only. Add that scenario.

## Current state
- `DellConnectrixDS7710B/backend/app/engine.py`: `paths_up(host, switches, zoned=True)` already takes a zoning flag. The trace always zones each fabric separately and correctly ("6 zones on each, then 7").
- `host-7` arrives at `grow`, waits for the Ports on Demand kit, and comes up at `pod` on both fabrics.
- At `unitfail`, `hostsWithoutAPath` is 0. The counter can only be nonzero in the one-switch counterfactual.
- The model has no way to say a zone exists on one switch and not the other.

## Proposed design
- `GET /api/fabric?scenario=half-zoned`, listed by `GET /api/scenarios`, 404 for unknown ids, `#scenario=half-zoned` in the UI.
- Replace the host-wide `zoned` flag inside the scenario with a set of `(host, switch)` pairs; the happy path passes all pairs.
- Phases: `io → grow → pod → io2 (looks fine) → unitfail → one host down → zone added on B → failover → steady`.
- At `io2`: `portsOnline` is complete, every host does I/O, `hostsWithoutAPath` is 0, and `fewestPathsPerLun` reads 1. That counter is the only visible warning.
- At `unitfail`: `hostsWithoutAPath` is 1 (host-7), though both switches' port lights looked correct a step earlier.
- Recovery: the zone is added to fabric B while A is still down. No hardware is needed. Then A is repaired.
- Add a small "path check" table on the page: one row per host, one column per fabric, computed from the same function. The lesson is to read this table before any maintenance.
- The default trace stays byte-identical.

## Implementation steps
1. Add `scenarios.py` reusing `_counters` and `paths`.
2. Add the `(host, switch)` zoning argument with a default that reproduces today.
3. Wire routes, `#scenario=`, and the path table.
4. Write leveled step prose; extend the purity test to the new module.
5. Update `smoke.json` with the scenario route.

## Acceptance criteria
- Happy path digest unchanged.
- In the scenario, `hostsWithoutAPath` is 0 on every step before `unitfail`, 1 at `unitfail`, 0 after the zone is added.
- `fewestPathsPerLun` is 1 from `pod` onward until the zone is added and fabric A returns.
- The path table's empty cell is exactly (host-7, fabric B).
- Fabric A and fabric B zone counts differ by one during the fault.
- Shared trace invariants pass.

## Sources to confirm
- That the two fabrics keep independent zone databases follows from their not being connected; the trace already states it.
- How host multipath software reports a single-path LUN depends on the OS; do not name a specific message without reading it.
- Host count, zoning mistake and timings are illustrative.

## Risks
- The mistake could equally be a cabling or array LUN-masking omission. Say so in one sentence, and keep the model to zoning.
- The twin's one-power-unit reading of the hardware is unconfirmed; the scenario holds for any cause of fabric A stopping.
