# What the command hold costs (DCI-354)

Built 2026-12-18 in `backend/app/holdcost.py`, served by `GET /api/holdcost`,
drawn by `frontend/src/components/HoldCostTable.tsx`. The trace is unchanged.

## The question

The fault step holds the actuators on the last valid command for
`HANDOVER_GAP_MS = 120` inside a `HANDOVER_BUDGET_MS = 200`, and the twin
already turns that into 3.0 m of road at 90 km/h. Is that 3.0 m sideways, or
3.0 m closer to the car ahead?

A held command keeps the steering angle, so the path's curvature and, at a
constant speed, the sideways acceleration; and it keeps the longitudinal
request. The error is what the road or the traffic changes meanwhile. Speed
v = 25 m/s throughout; t is the hold.

## Sideways: j t^3 / 6

Let a(t) be the sideways acceleration the plan wants and a(0) the one the held
steering gives. Position and sideways speed agree at t = 0, so the error is
the double integral of a(t) - a(0). To first order a(t) - a(0) = j t, with j
the lateral jerk at the instant the hold began, and

    y(t) = j t^3 / 6.

- **Straight road.** j = 0, so y = 0. This is the trace's case.
- **Entering a clothoid.** A clothoid of parameter A has curvature s / A^2
  after s metres. At speed v the wanted sideways acceleration is
  v^2 (v t) / A^2, so j = v^3 / A^2 and y = v^3 t^3 / (6 A^2). With A = 250 m,
  j = 15,625 / 62,500 = 0.25 m/s^3.
- **Lane change.** Take the sideways acceleration as one sine wave over the
  manoeuvre: y(t) = W (t/T - sin(2 pi t / T) / (2 pi)). Its jerk is
  (2 pi)^2 W / T^3 cos(2 pi t / T), largest at the start, the middle and the
  end. With W = 3.5 m and T = 4 s the peak is 2.159 m/s^3. In the middle the
  acceleration is zero, so the held car goes on at the sideways speed it has,
  and the exact error is W (t/T - sin(2 pi t / T) / (2 pi)) again: 0.619 mm
  at 120 ms, against 0.622 mm from the cubic.

## Ahead: v t

The car ahead starts braking at deceleration b as the hold begins. The car
holds its speed for t and then brakes at the same b. The lead stops after
v^2 / 2b; the car after v t + v^2 / 2b. The gap has lost v t, whatever b is,
and it never recovers on the way: the loss is largest at the stop. At 25 m/s
that is 3.0 m for 120 ms and 5.0 m for 200 ms, and as following time it is the
hold itself: 0.12 s of a 2 s gap is 6%, 0.20 s is 10%.

`headway_lost_mm(25, 120)` equals the engine's `gap_millimetres(90, 120)`,
3,000 mm. Across other speeds the two can differ by 1 mm, because the engine
floors and this rounds; the test allows that.

## The result

| Doing at the fault | After 120 ms | After 200 ms |
|---|---|---|
| Cruising straight | 0 mm | 0 mm |
| Entering a motorway bend | 0.072 mm | 0.333 mm |
| Middle of a lane change | 0.622 mm | 2.879 mm |
| Car ahead starts to brake | 3,000 mm | 5,000 mm |

Sideways error goes with the cube of the hold and the lost gap with the hold.
The price of a short hold is paid in headway.

For scale, the cold-standby counterfactual holds for 20 s, 500 m of road,
where none of these small-hold sums applies.

## Inputs

| Input | Value | Standing |
|---|---|---|
| Speed | 90 km/h | the trace's illustrative figure |
| Hold, budget | 120 ms, 200 ms | the trace's illustrative figures; NVIDIA publishes neither |
| Clothoid parameter | 250 m | estimate, no source read |
| Lane width | 3.5 m | estimate, shared with `wrongoutput.py` |
| Room beside the car | 800 mm | from `wrongoutput.py` (1.9 m car, 3.5 m lane) |
| Lane change time | 4 s | estimate, brisk on purpose; measured means 4.3 s and 7.568 s (see below) |
| Following gap | 2 s | estimate, no source read |

Read on 2026-12-18 as PDF text:

- Huang, Zhang and Peng, 2018, https://arxiv.org/abs/1808.00869 : "the mean
  duration of lane change in highway (4.3s)".
- Li, Yang, Pan and Ma, 2022, https://arxiv.org/abs/2108.06640 : Table II,
  passenger cars to the left, mean 7.568 s, minimum 3.560 s.

At 7.568 s the lane-change row would be 0.09 mm, not 0.62 mm.

## Limits

- The hold is ideal. Real steering drifts and real brakes may ramp to a safe
  state.
- The braking row assumes the car can match the lead's deceleration once
  channel B acts. If it cannot, the loss is larger and grows with the speed
  difference. Not modelled.
- In the trace channel B does not resume the trip; it stops the car. The
  table prices the hold only.

## Differences from the catalog spec

| Spec | Built | Why |
|---|---|---|
| `holdCost` added to `DriveResponse` | a new route, `GET /api/holdcost` | `/api/drive` stays byte-identical |
| one sentence added to the `fault` step's prose | the sentence is the route's leveled `summary`, shown with the table on that step | the trace's prose is pinned by the golden digests |
| lane change 0.62 mm, 2.88 mm | 0.622 mm, 2.879 mm | same numbers at three decimals |
| `lateral_offset_clothoid_mm` and `lateral_offset_jerk_mm` as two formulas | the first calls the second with j = v^3 / A^2 | they are one formula |
| look for a motorway clothoid design value | not found in anything read; left an estimate | a design standard was not read |
| NVIDIA or ISO 26262 wording for the held command | not looked for today | nothing read on November 27 describes a hold |
