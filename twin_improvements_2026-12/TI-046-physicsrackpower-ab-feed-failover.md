# TI-046 PhysicsRackPower: with two feeds, 62% on each looks healthy and is 125% the moment one dies
- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** L
- **Added:** 2026-12-12

## Summary
Racks are usually fed by an A PDU and a B PDU, and dual-supply servers share between them. Lose one
and the other takes everything. The 80% rule then becomes 40% per feed. The twin has one PDU.

## Current state
- `PhysicsRackPower/backend/app/models.py`: `RackConfig` is eight loads on phases A, B, C of one PDU
  behind per-phase breakers. "Feed A" in the labs means phase A.
- `constants.py`: 230 V, `breaker_continuous_fraction` 0.8, `breaker_i2t_threshold` 60.
- The balance planner (DCI-069) moves loads between phases only.

## Proposed design
Opt-in `RackConfig.secondFeed` (a second PDU with its own breakers) and per-load `cords: 1 | 2`.
Dual-corded loads split evenly; single-corded loads stay on their feed and go dark with it.
Event `fail-feed` / `restore-feed`.
Worked case on a 16 A phase (3,680 W): 2,300 W per feed is 62%. After failover the survivor has
4,600 W, 125%. The twin's curve accumulates 0.5625 per second, so it trips at about 107 s, and then
both feeds are gone.
State adds per-feed phase amps and `failoverPct` (what each phase would carry if the other feed
died now), which is the number to watch before any fault. A validation fires above 80%.
UI: two PDU columns, each bar with a ghost segment showing the failover load.
Planner: the smallest number of servers to move off the rack so every phase survives.

## Implementation steps
1. Add the second feed behind `_Optional` so default wire bytes do not change.
2. Run the existing breaker model per feed; add the two events.
3. Guided scenario `the-second-feed-is-not-spare`, Explain entry, lab candidate.
4. RackView and PhaseMeters changes; `smoke.json`.

## Acceptance criteria
- Feed A watts + feed B watts equals live load on every tick.
- `failoverPct` before a failure equals the measured percentage after it.
- The worked case trips between 106 and 108 s under the `i2t` model.
- A rack at 40% or less per feed on every phase never warns and survives either loss.
- With `secondFeed` absent, every existing digest is unchanged.

## Sources to confirm
- The 80% continuous rule is already labelled by the twin; check how it cites NEC.
- Even current sharing between two server supplies is an assumption; Dell supplies can be set to
  hot spare. Read the iDRAC user guide and say which mode is modelled.

## Risks
- UPS placement: today one UPS feeds the PDU. Say which feed it backs, and do not silently give
  both feeds the same pack.
