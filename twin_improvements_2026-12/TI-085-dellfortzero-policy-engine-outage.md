# TI-085 DellFortZero: when nothing is trusted by default, the policy engine going down stops all access within one grant lifetime
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The cost of deleting the inside is that one service now stands between every person and
every resource. A scenario takes the policy engine away: existing grants run until they
expire, no new one can be issued, and at most 300 s later (the trace's own lifetime)
everyone is locked out. `implicitTrustGrants` stays 0 throughout. The tempting fix, a
standing bypass rule, raises it above 0 and rebuilds the perimeter.

## Current state
`DellFortZero/backend/app/engine.py` has one policy region, grants with
`trust_ttl_seconds=300`, and a breach ending. `ttl.py` (DCI-175) weighs grant lifetime
against stolen-grant exposure and renewal load; its spec does not mention an engine
outage. No scenario removes the engine, and grep finds no "fail closed" or "break glass"
in the twin.

## Proposed design
Add `scenarios.py` with `engine-down`: `grant`, `outage`, `expiring`, `lockedout`, then
two endings chosen by `?bypass=`: wait for recovery, or enable a bypass rule. Add
`sessionsLive` over a small fixed cohort whose grants were issued at evenly spaced
times, so half are gone after 150 s. A replica line: two engines, each available `a`,
give `1-(1-a)^2` if independent, with the note that shared identity or policy data
breaks independence. The map dims the policy block and shows resource edges closing one
by one. Happy path unchanged.

## Implementation steps
1. Read the DoD zero-trust reference architecture for what it says on policy decision
   point availability and emergency access; cite only what was read.
2. Write the scenario, leveled copy, tests and `#scenario=engine-down`.
3. Add the lifetime interaction as a sentence linking the DCI-175 panel: longer grants
   ride out outages and lengthen theft exposure.

## Acceptance criteria
- No grant is issued between `outage` and recovery.
- With evenly spaced issue times, live sessions fall linearly and reach 0 at 300 s.
- `implicitTrustGrants` is 0 on every step of the fail-closed ending and above 0 only
  with the bypass.
- Availability of two replicas is computed, not typed.
- Default trace byte-identical; unknown scenario is 404.

## Sources to confirm
Fort Zero's actual behaviour on engine failure and its redundancy design are unpublished
as far as the twin records; label the fail-closed rule as the zero-trust principle and
the twin's reading. Lifetime and cohort are illustrative.

## Risks
Real deployments may cache decisions at enforcement points and ride through short
outages. Say so and treat it as equivalent to a longer lifetime.
