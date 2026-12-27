# TI-062 DellPowerSwitchSN6600: A switch with no fans has no fallback, so a stopped pump gives it seconds where an air-cooled switch losing a fan keeps running
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin enforces coolant before power. It never shows what that order protects against after bring-up. Add a loss-of-flow scenario with the time from pump stop to protective shutdown.

## Current state
- `DellPowerSwitchSN6600/backend/app/engine.py` runs `off → seat → fill → verify → power → nos → linktrain → traffic → steady`. Flow never stops.
- `heat_ledger` and `coolant_rise_c(watts, flow_lpm)` are steady-state. Nothing has thermal mass or time.
- DCI-205 covers one restricted branch at steady state, with the pumps running.

## Proposed design
- `GET /api/bringup?scenario=flow-lost`: `steady → pumps stop → temperature climbs → NOS throttles or links drop → shutdown → flow restored → re-verify → power → links`.
- Lumped model per switch: `t_limit = C × ΔT / P`, where C is the heat capacity of cold plates plus trapped coolant.
- Worked case, all estimates except power: P = 3,300 W; 1.5 kg of copper (about 580 J/K) plus 0.5 L of trapped coolant (about 2,000 J/K); 30 K of headroom. Result: about 23 s.
- A control for trapped volume and headroom, with the time as the headline, so the reader sees it is tens of seconds across any plausible input.
- Side by side: the air-cooled SN6600 has 5 fan units in the twin's constants; losing one is a warning, not a countdown. Say the fan redundancy claim only if sourced.
- Restart obeys the same order as bring-up: flow verified before power.
- What protects the rack in practice is the CDU's redundant pumps; link `PhysicsCDU`.
- The default trace stays byte-identical.

## Implementation steps
1. Add `ride_through_s(watts, heat_capacity_j_per_k, headroom_k)` as a pure function with coolant cp from `twinkit.fluids`.
2. Add the scenario trace and defaulted fields `flowLpm` history, `coolantTempC`, `secondsSinceFlowLost`.
3. Route, deep link, map state for a stopped loop, leveled prose.
4. Tests and `smoke.json`.

## Acceptance criteria
- `ride_through_s` doubles when heat capacity doubles and halves when power doubles.
- The default inputs give 20 to 26 s.
- `linksUp` is 0 by the time temperature reaches the limit.
- Heat stored equals the integral of power until shutdown, within rounding.
- No step powers a switch without verified flow.
- Happy path unchanged.

## Sources to confirm
- Cold-plate mass, trapped volume, ASIC temperature limit and the switch's protective action: none published that this project has read; all labelled estimates.
- NVIDIA's or Dell's installation guide may state a flow-loss behaviour; read it first and let it override.
- 3,300 W per switch and 5.7 L/min are the twin's existing constants.

## Risks
- A lumped mass overstates the time for the ASIC, whose junction heats faster than the plate. Present the figure as an upper bound.
- Power falls as the switch throttles; the simple formula ignores that. Say so.
