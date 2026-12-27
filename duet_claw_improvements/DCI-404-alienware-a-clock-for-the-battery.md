# DCI-404 A clock for DellAlienware's battery: the m18 R2 on its 280 W brick at full load leans on the pack for 27.2 W, which the 97 Wh battery covers for about 2 hours 13 minutes from 85.4 % before the EC stops hybrid power at 20 % and trims the processor and graphics by 9.6 % to fit 280 W; the twin's steps today drain 1.5 times as long as they charge, because its percent changes are per step, not per minute

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`DellAlienware` shows hybrid power honestly: when the m18 R2's full load
(307.2 W of system draw) exceeds the 280 W adapter, the battery supplies
the 27.2 W difference, and below `HYBRID_FLOOR_PCT = 20` the EC stops and
throttles instead. What the twin cannot say is **how long** that lasts,
because its battery percent has no time base. Each kind of step moves the
percent by its own constant per watt:

| Code path (`engine.py`) | Change per step | Implied step length on the 97 Wh pack |
|---|---|---|
| bulk charge `pct + cc_w * 0.2` | +18 % at 90 W | 11.6 minutes |
| background top-up `pct + headroom * 0.02` | +1.8 % at 90 W, +0.5 % at 26.2 W | 1.16 minutes |
| hybrid drain `pct − battery_w * 0.03` | −0.8 % at 27.2 W | 1.75 minutes |
| precharge `pct + 2.0` at 8 W | +2 % | 14.6 minutes |
| constant-voltage taper `pct + 3.0` at 31.5 W | +3 % | 5.5 minutes |

(Implied length = Δ% × 0.97 Wh per % ÷ watts.) The two running-state
paths disagree: a draining step lasts 1.5 times as long as a charging
one, so the steady phase has no single clock, and a reader cannot turn
"0.8 % per step" into minutes.

This item gives the battery a clock and answers the question the hybrid
story raises:

| m18 R2, performance mode, start 40 % | Adapter | What happens at steady load | How long |
|---|---|---|---|
| full load | 280 W | pack supplies 27.2 W from 85.4 % | 63.4 Wh to the floor: **2.22 h (133 min)** at an estimated 95 % discharge path, 2.33 h ideal; then CPU 133.4 → 120.5 W and GPU 148.8 → 134.5 W (both × 0.9036) to fit 280 W |
| full load | 360 W | 307.2 W fits; 52.8 W left charges the pack from 87.3 % | 6.5 Wh to the 94 % hold band: about 7.4 minutes (an upper bound, before CV taper) |
| gaming | 280 W | 253.8 W fits; 26.2 W charges from 86.7 % | 7.1 Wh to 94 %: about 16 minutes |

So the 80 W between the two bricks is the difference between "charging
in minutes" and "throttled after a little over two hours of a sustained
full load".

## Motivation

- Hybrid power is the twin's most surprising behaviour ("the battery
  drains while plugged in"), and the first thing a reader asks is whether
  it matters. Two hours at a sustained synthetic load, then a 9.6 % trim,
  is a real answer; "0.8 % per step" is not.
- The per-step constants make the summary's `minutesTo80Pct` and any
  future time-based feature (DCI-305's shared charge model) inconsistent
  with the trace itself.
- The fix is small and local: one duration per step, one energy update
  rule, and an opt-in scenario so existing goldens stay as they are.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellAlienware/backend/app/engine.py`: `EC_STANDBY_W = 3.0`,
  `CC_EXPRESS_W = 90.0`, `HOLD_BAND_PCT = 94.0`,
  `HYBRID_FLOOR_PCT = 20.0`; `topup()` (`pct + headroom * 0.02`);
  `run_state()` (hybrid drain `pct − battery_w * 0.03`, throttle
  `scale = (budget − rest_w) / (cpu_w + gpu_w)` below the floor); charge
  steps at `pct + cc_w * 0.2`, precharge `+2.0`, CV `+3.0`; `emit()`
  derives `ac_w = system_w + charge_w − battery_w`.
- `catalog.py`: `M18_R2` (CPU 157 W, GPU 175 W, idle 25 W, 97 Wh,
  six cells, 11.4 V, ExpressCharge) with `barrel-280`, `barrel-360` and an
  unrecognized 280 W brick.
- `models.py` `PowerState` has `cycle_cost` (a UI dwell weight) but no
  duration; `Summary` has `peakHybridW`, `hybridUsed`, `minutesTo80Pct`.
- Traces checked by running `simulate()` on all three adapters at gaming
  and full load from 40 % and 15 % (the figures above).
- DCI-305 (Approved) proposes one charge model in `twinkit`; DCI-342
  (Approved) adds the Alienware 16 Aurora. Neither adds a time base to
  this trace.

## Proposed design

- `PowerState` gains `dt_s` (seconds the step represents) and
  `elapsed_s`, both optional in the wire model; `emit()` fills them.
- One energy rule replaces the five constants when the clock is on:

  Δpct = 100 × (η_c · charge_w − battery_w / η_d − standby_w_from_pack)
  × dt_s / 3600 / Wh,

  with η_c and η_d estimates (0.95 each, labelled) until DCI-305's
  `twinkit` model lands, which then supplies them.
- `simulate(..., clock=False)` keeps today's per-step constants, so every
  golden is byte-identical; `clock=True` uses the rule with a duration
  table per stage (e.g. bulk charge 11.6 min to reproduce today's +18 %).
- A new scenario `hybrid-endurance` (m18 R2, 280 W, full load) emits the
  steady stretch at 0, 30, 60, 90, 120 and 133 minutes, the floor step,
  and one throttled step with CPU 120.5 W and GPU 134.5 W, and its
  `Summary` gains `hybridMinutesToFloor` and `throttleScale`.
- `PowerCounters` shows elapsed time and, on hybrid steps, "about N
  minutes of hybrid left".

## Implementation steps

1. Write the duration table in the spec with each stage's length derived
   from today's constants (so `clock=True` with the old rates reproduces
   today's percents to 0.1 %) and pin it in a test.
2. Add `dt_s`, `elapsed_s` and the energy rule behind `clock`; add a test
   that `clock=False` leaves `golden.json` byte-identical.
3. Add `hybrid-endurance` with tests pinning 63.44 Wh, 133.0 minutes
   (η_d = 0.95), 139.9 minutes ideal, the 0.9036 scale and the throttled
   120.5 / 134.5 / 280.0 W, and that `ac_w == system_w + charge_w −
   battery_w` still holds on every step.
4. Add the two counters and a tour note; label η_c and η_d as estimates in
   the UI text.

## Acceptance criteria

- With `clock=False`, every existing trace and golden is unchanged.
- With `clock=True`, the percent change of every step equals the energy
  rule to 0.01 %, and running-state steps of equal `dt_s` drain and charge
  at the same Wh per watt-hour (no 1.5× asymmetry).
- `hybrid-endurance` reaches the floor at 133.0 ± 0.5 minutes and then
  throttles with the scale above.

## Effort estimate

M (about 4 to 5 hours): one new field pair, one update rule, a duration
table, one scenario and its tests. The model is simple; the care is in
keeping the existing goldens fixed.

## Risks

- A sustained synthetic full load is not how most people use the laptop;
  the scenario should say "full load held for two hours" plainly.
- η_d and η_c are estimates; Dell does not publish the power-path
  efficiency. DCI-305's model may change them.
- Real packs deliver less usable energy when hot or aged; the scenario
  uses nameplate Wh and says so.

## Status history

- 2026-12-17: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Figures from running `simulate()` on `5f368ec` for all three
  adapters; implied step lengths and runtimes computed by hand and by
  script.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
