# DCI-354 What NvidiaDRIVEHyperion's 120 ms command hold costs, manoeuvre by manoeuvre: holding the last steering command is harmless (0.07 mm off line entering a motorway curve, 0.6 mm in the middle of a lane change), while holding cruise as the car ahead starts braking costs exactly the hold's length of following time, 0.12 s or 3.0 m of a 2 s, 50 m gap (5.0 m at the 200 ms budget), so the hold's price is paid in headway, not in lane position (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

NvidiaDRIVEHyperion's fault step holds the actuators on the last valid
command for `HANDOVER_GAP_MS = 120` while channel B takes authority, inside
a `HANDOVER_BUDGET_MS = 200`. The twin turns the hold into distance
(`gap_millimetres(90, 120) == 3000`, 3.0 m of road) and DCI-171 will draw
that strip. What neither says is whether 3.0 m of "nobody steering" matters.
It depends on what the car was doing when the hold began.

A held command keeps the actuators where they were: the steering angle
(so the path's curvature) and the longitudinal request. The error is what
the road or the traffic changes during the hold. Four cases, all at
25 m/s, with τ the hold:

| Doing at the fault | What the hold freezes | Error after 120 ms | After 200 ms |
|---|---|---|---|
| Cruising straight | zero curvature on a straight road | 0 | 0 |
| Entering a motorway curve (clothoid, A = 250 m, estimate) | curvature while the road's grows at v/A² per second | c v³ τ³/6 = 0.07 mm off line | 0.33 mm |
| Mid lane change (3.5 m in 4 s, estimate) | lateral acceleration while the plan's jerk peaks at 2.16 m/s³ | j τ³/6 = 0.62 mm off line | 2.9 mm |
| Car ahead starts braking | the cruise request, while the lead slows | v·τ = 3.0 m of gap lost | 5.0 m |

- **Lateral error grows with the cube of the hold**, so a short hold is
  nearly free. Even the lane change, the worst steering case, stays under
  3 mm at the full budget, far inside any lane.
- **Longitudinal error grows with the hold itself.** If the lead starts
  braking at the instant of the fault and the ego car, once B takes over,
  brakes as hard as the lead, the ego stops v·τ further on, whatever the
  deceleration. The hold therefore costs exactly τ of time headway: 0.12 s
  of a 2 s gap is 6 % (10 % at 200 ms).
- **For contrast**, the twin's cold-standby counterfactual holds for
  20 s: 500 m of road with nobody acting, where these small-hold formulas
  no longer apply at all. That is the twin's point.

## Motivation

- It answers the question a reader asks of "3.0 m of road": is that
  3.0 m sideways, or 3.0 m closer to the car ahead? The answer, the second,
  is the reason fail-operational designs keep the hold short and why a
  planner keeps headway.
- It gives DCI-171's hold strip a second meaning: the same 3.0 m drawn as
  gap lost behind a braking car.
- NvidiaDRIVEHyperion has had one catalog item (DCI-171, Visual). No
  item has used its timing.

## Current state

On `add-ai-factory-twins` head `5f368ec`:

- `NvidiaDRIVEHyperion/backend/app/engine.py`: `CRUISE_KPH = 90`,
  `HANDOVER_GAP_MS = 120`, `HANDOVER_BUDGET_MS = 200`,
  `gap_millimetres(speed_kph, gap_ms)`; trace phases `parked → selftest →
  ready → engage → cruise → fault → handover → mrm → stopped`; the fault
  happens while cruising straight at 90 km/h.
- The counterfactual ledgers give 20,000 ms unsafe for a cold standby and
  47,120 ms for a single computer.
- `frontend/src/components/DriveCounters.tsx` shows `handoverGapMs` and the
  3.0 m beside the hero counters. The engine models neither road geometry
  nor traffic.

## Proposed design

`NvidiaDRIVEHyperion/backend/app/holdcost.py` (pure, mm and ms integers
where the twin already uses them):

```python
def lateral_offset_clothoid_mm(speed_mps, hold_ms, clothoid_a_m) -> float   # v³ τ³ / (6 A²)
def lateral_offset_jerk_mm(jerk_mps3, hold_ms) -> float                   # j τ³ / 6
def lane_change_peak_jerk(width_m, duration_s) -> float                   # (2π)² W / T³
def headway_lost_mm(speed_mps, hold_ms) -> int                            # v τ
def hold_cost_table(speed_kph, hold_ms) -> list[HoldCostRow]
```

`HoldCostRow`: `manoeuvre`, `frozen` (what is held), `errorMm`,
`errorKind` ("lateral" | "headway"), `atBudgetMm`, `assumption`. The
response gains `holdCost: HoldCostRow[]` for the trace's 120 ms and the
200 ms budget; the trace itself is unchanged (it stays a straight-road
cruise). The `fault` step's leveled prose gains one sentence: "On a
straight road the hold costs nothing sideways; behind a braking car it
costs 0.12 s of headway."

Derivations go in `spec_hold_cost.md`: constant steering angle holds the
path curvature κ₀ while the road's curvature grows at dκ/ds = 1/A², so
lateral error y(t) = ∫∫ v² (dκ/ds) v t dt² = v³ t³/(6A²); constant lateral
acceleration during a sinusoidal-acceleration lane change gives
y = j t³/6 at the jerk peak; equal deceleration after a delay τ gives a
stopping-point difference of v τ.

## Implementation steps

1. Look for a published motorway clothoid design value and a typical lane
   change duration (both estimates until sourced), and NVIDIA's or
   ISO 26262 material on hold behaviour, to word the frozen command.
2. Write `holdcost.py` and `spec_hold_cost.md`; tests pin 0, 0.072, 0.62 mm
   and 3,000 mm at 120 ms, 0.33, 2.88 mm and 5,000 mm at 200 ms, and check
   `headway_lost_mm(25, 120) == gap_millimetres(90, 120)`.
3. Serve `holdCost` on `DriveResponse`; render it as a four-row table
   under the trace with the two error kinds in different units.
4. Leveled sentence on the `fault` step at five levels; golden digest
   unchanged.

## Acceptance criteria

- The headway row equals the twin's existing 3.0 m on every hold length.
- Every non-twin constant (clothoid parameter, lane change width and time,
  2 s headway) is labelled an estimate with its source, if found.
- The trace and its golden digest are unchanged.

## Effort estimate

M, about 4 hours: three short formulas with derivations, a table on the
response, a small frontend table and leveled text.

## Risks

- Real actuators do not hold perfectly (steering drifts, brakes may ramp
  to a safe state); the table is the ideal hold the twin already assumes.
- The braking case assumes the ego car can match the lead's deceleration
  once B acts; if it cannot, the loss is larger and grows with speed
  difference, which the spec should note but not model.

## Status history

- 2026-12-16: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Constants from the twin's engine at `5f368ec`; road and
  traffic values are estimates.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
