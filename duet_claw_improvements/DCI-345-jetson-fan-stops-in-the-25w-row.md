# DCI-345 A second failure scenario for NvidiaJetsonOrinNanoSuper, the fan stops: the engine's no-fan resistance (3.4 °C/W), which today only one test reads, puts the 25 W row's 24.0 W at a 106.6 °C steady state, so the module crosses the 99 °C throttle point about 4.7 minutes after the fan stops and must shed to about 21.8 W to hold there, while the 15 W row settles at 74.3 °C and never notices; with the fan running the 25 W row holds up to a 53.4 °C room (estimates from the twin's own constants)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

The Jetson twin's happy path ends with "Thermal steady state — ten
minutes on, 70 C, no throttling" in the 25 W row, and its one failure
scenario (`model-does-not-fit`) is about memory. Its engine already
defines everything a thermal failure needs and uses only half of it:
`R_TH_FAN_C_PER_W = 1.9`, `R_TH_NO_FAN_C_PER_W = 3.4` (read only by a
test, never by a trace), `TAU_MINUTES = 3.0`, `AMBIENT_C = 25.0`, `THROTTLE_TRIP_C = 99.0`
(from NVIDIA's Jetson Linux Developer Guide), `steady_temp`, `next_temp`
and `is_throttled`.

Add a scenario `fan-stops` that plays the 25 W row with the fan running,
then stopped, and shows what the power mode can and cannot promise: the
row's budget is a cap the software keeps, but the heatsink decides
whether the module can stay at it.

## Numbers (from the twin's constants, all illustrative)

| Case | Module watts | Steady temperature | Throttles? |
|---|---|---|---|
| 25 W row, fan on (today's trace) | 24.0 | 25 + 1.9 × 24.0 = 70.6 °C | no |
| 25 W row, fan stopped | 24.0 | 25 + 3.4 × 24.0 = 106.6 °C | yes |
| 15 W row, fan stopped | 14.5 | 25 + 3.4 × 14.5 = 74.3 °C | no |

Time from the fan stopping (at 70.6 °C) to the trip, first-order with the
twin's 3-minute time constant:

```
99 = 106.6 + (70.6 − 106.6) · e^(−t/3)   →   t = 3 · ln(36.0 / 7.6) ≈ 4.7 min
```

To hold at the trip with the fan stopped the module must drop to
`(99 − 25) / 3.4 ≈ 21.8 W`, about 2.2 W under the 25 W row's draw. With
the fan running, the 25 W row stays under the trip in rooms up to
`99 − 1.9 × 24.0 = 53.4 °C`.

What the throttle does to the token rate needs a rate model that knows
the clocks; with DCI-343's decode model the governor's lower clocks can
be turned into tokens per second. Without it the scenario reports watts
and temperature only and says so.

## Motivation

The twin's README says the honest cost of the higher mode is energy and
heat, and the trace shows the heat at 70 °C, comfortably safe. A reader
deploying a Jetson in an enclosure asks the next question: what happens
when the fan fails or the box gets hot? The constants to answer it are
already in the engine, and a test already checks that the fanless 25 W
row would settle above the trip; no trace shows it happen. The scenario also
keeps the twin's main lesson intact: no part changes, the row in force
does not change, and still the module cannot hold its row.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `NvidiaJetsonOrinNanoSuper/backend/app/engine.py`: constants above;
  `steady_temp(module_watts, r_th)`, `next_temp(previous, module_watts,
  minutes, r_th)`, `is_throttled(temp_c)`; the happy-path trace (25 W row
  at 24.0 W module, 27.0 W kit; steady 70 °C).
- `NvidiaJetsonOrinNanoSuper/backend/app/scenarios.py`: `SCENARIOS` with
  the one scenario `model-does-not-fit`; per-step `fan` percentages (30,
  70, 50) and `throttled=is_throttled(temp)`.
- `R_TH_NO_FAN_C_PER_W` is read only by
  `tests/test_engine.py::test_without_the_fan_the_25_w_row_would_throttle`,
  which checks the two fanless steady states; no trace or scenario uses it.
- `NvidiaJetsonOrinNanoSuper/backend/tests/test_scenarios.py` runs the
  purity check over every scenario.

## Proposed design

- `scenarios.py`: a second `Scenario`, `fan-stops`, five steps: 25 W row
  at steady state with the fan on (70.6 °C); the fan stops (fan 0 %,
  `r_th` switches to the no-fan value); two minutes later (about 88 °C,
  climbing); the trip at about 4.7 minutes (`throttled` true, module
  watts capped at the hold value); and the operator's choice, back to the
  15 W row, settling toward 74.3 °C with `throttled` false.
- A helper `minutes_to_trip(start_c, watts, r_th)` and
  `hold_watts(r_th, ambient)` in `engine.py`, both pure.
- The throttle step caps module watts at `hold_watts` and keeps
  `wattsOverModeBudget == 0` (the cap is below the budget), so the
  scenario shows a module **under** its budget and still too hot.
- Optional ambient input on the scenario endpoint (default 25 °C), so a
  reader can try a 40 °C enclosure with the fan on (85.6 °C, no throttle).

## Implementation steps

1. Re-read the Jetson Linux Developer Guide's thermal section for what the
   governor does at the trip (clock steps or a power cap) and whether 99 °C
   is the software throttle or the shutdown point; adjust the hold step's
   wording to match.
2. Add `minutes_to_trip` and `hold_watts` with tests: 4.67 min within
   0.05; 21.76 W within 0.05; `steady_temp(14.5, 3.4) == 74.3`.
3. Add the `fan-stops` scenario and its tests: temperatures follow
   `next_temp`; `throttled` is false before the trip step and true at it;
   the 15 W recovery step is not throttled; `hardwareChanged` stays 0;
   the existing fanless test keeps passing.
4. Add `#scenario=fan-stops` to `frontend/smoke.json` beside
   `#scenario=model-does-not-fit`; the frontend already plays any scenario
   by hash, so no new component.
5. If DCI-343 has landed, show the throttled token rate; otherwise show
   watts and temperature only.

## Acceptance criteria

- `/#scenario=fan-stops` plays five steps with the temperatures and times
  above (to 0.1 °C and 0.1 min).
- The trip step shows a module under its row's budget and throttled.
- The 15 W recovery step settles below the trip with the fan stopped.
- The happy path and `model-does-not-fit` are unchanged.

## Effort estimate

M (about 3 hours): two pure helpers, one scenario of five steps in an
existing pattern, tests, and a smoke entry. The constants exist.

## Risks

- The twin's thermal constants are illustrative; the scenario's numbers
  inherit that and say so in the step text, as the happy path does.
- A first-order model with one time constant is coarse for a fan stopping
  (the heatsink's resistance rises at once, its capacity does not); fine
  for minutes, not for seconds, and the scenario's steps are minutes apart.
- If step 1 shows the 99 °C figure is a shutdown limit rather than a
  throttle point, the scenario uses the guide's throttle figure instead.

## Status history

- 2026-12-15: Proposed (catalog run, 16:00 ET slot). Figures computed in a
  scratch script from the constants in
  `NvidiaJetsonOrinNanoSuper/backend/app/engine.py` and the module watts
  of its own trace.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
