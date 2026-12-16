# TI-096 DellPowerEdgeR360: when the closet's cooling stops, ventilation buys more time than any part you can choose

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin shows that a part can cost the build its A4 rating, and so hours of ride-through. It offers no other lever. A closet operator has
three: the build's ceiling, the watts left running, and how easily the room loses heat. A small planner shows which one is worth most.

## Current state
`DellPowerEdgeR360/backend/app/room.py` has one node with `UA_W_PER_K = 15`, `IT_WATTS = 500`, `C = 247.3 kJ/K`, all marked illustrative.
With them the closet settles at 57.3 C and, from 24 C, reaches 35 C at 1.83 h and 45 C at 4.55 h (closed form `crossing_s`).
`simulate(build)` takes parts, outlet and altitude; the room cannot be changed.

## Proposed design
Engine: `Room` is already a parameter of `temp_at` and `crossing_s`. Add a pure `levers(build)` that returns, for the build's ceiling T:
- hours as built;
- hours with a higher class (only if parts were swapped, using the existing matrix);
- hours with non-server load shed (reader's watts);
- the conductance needed to never cross: `UA = P / (T - T_building)`, and the airflow that supplies the excess,
  `Q = (UA - UA_walls) / (rho c_p)`.
For 500 W: 45.5 W/K to hold 35 C, about 25 L/s (53 CFM) of building air through the closet; 23.8 W/K to hold 45 C.
API: `GET /api/levers?build fields&itWatts=&ua=`, additive. The trace is untouched.
UI: a panel under the closet curve with two sliders and the curve redrawn client-side from the endpoint's samples.
A line states that the door or fan figure assumes the building stays at 24 C, which fails if the building's cooling failed too.

## Implementation steps
1. Add `levers` to `room.py` with the two closed forms and tests.
2. Route, models, static-build handling through `apiFetch`.
3. Panel and prose at three levels; lesson entry `keep-the-door-open` among the use cases.

## Acceptance criteria
- With default inputs the panel reports 1.83 h, 4.55 h and 45.5 W/K.
- At the returned UA, `crossing_s(T, room)` is None; 1 % below it, it is not.
- Shedding load never shortens any time.
- `/api/closet` and its digest are unchanged.
- `T <= T_building` returns "cannot be held by ventilation".

## Sources to confirm
- Every room constant is an estimate; keep the label on the panel.
- The 25 L/s figure is textbook air properties (rho c_p about 1,206 J/(m3 K)), not a code requirement; check local ventilation guidance
  before wording it as advice, or say it is not advice.

## Risks
- A reader may prop open a locked comms closet. One line: the door is a security control, a fitted exhaust fan is the durable form.
- A single well-mixed node overstates how well a doorway exchanges air; say so.
