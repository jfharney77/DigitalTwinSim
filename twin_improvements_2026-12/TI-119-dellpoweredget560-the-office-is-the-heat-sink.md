# TI-119 DellPowerEdgeT560: with the air conditioning off the office is the heat sink, and the GPU build needs ten times the heat escape of the quiet one
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace says the air conditioning stops and the room warms to 28 C. The number
is scripted, so a 165 W server and a 1,600 W one would warm the room alike. All
wall watts end up in the room. To stay under the 35 C limit from a 23 C start, the
room must shed P / 12 watts per kelvin: about 14 W/K for the quiet build and 133
W/K for the GPU load. Make the temperature an output.

## Current state
- `DellPowerEdgeT560/backend/app/engine.py`: `room_temp_c` is a literal per step;
  `room_heat_watts` equals wall watts; `data_hall_requirements()` tests
  `room_temp_c > 35` and so can only fire if a caller types the temperature.
- The acoustics model already defines a 5 x 4 x 2.7 m office
  (`ROOM_LENGTH_M` and neighbours).

## Proposed design
- Pure `thermal.py`: one-node room, `C dT/dt = P - UA (T - T_out)`, closed-form
  `temp_after(hours)`, `steady_c`, `hours_to_limit`. C from the air volume (about
  65 kJ/K) with a furniture multiplier; UA a slider.
- `GET /api/room?watts=&ua=&start=`; presets from `wall_watts_for` for the traced
  build, two quiet towers, and the GPU load.
- UI: temperature-against-hours chart with the 35 C line and the point where Dell's
  28 C idle sound figure applies.
- The office trace stays byte-identical; its 28 C remains a scripted case, and the
  panel shows which UA would produce it.

## Implementation steps
1. Model and tests (steady state, monotonicity, zero watts).
2. Route, chart, leveled copy, golden digest for the new route.

## Acceptance criteria
- Steady rise equals P / UA exactly.
- `ua = P / 12` from 23 C never exceeds 35 C; any smaller value does in finite time.
- At UA 50 W/K: 165 W settles near 26.3 C, 1,600 W near 55 C.
- Every input is labelled as estimate; office trace digest unchanged.

## Sources to confirm
Air density and heat capacity are textbook values. UA and the thermal mass
multiplier are estimates with no source; show a range (30 to 100 W/K), not a
single building. Server watts are the twin's illustrative figures.

## Risks
A one-node room ignores sun, people and open doors. State it, and claim only the
ratio between builds and the P/12 bound, which do not depend on the estimates.
