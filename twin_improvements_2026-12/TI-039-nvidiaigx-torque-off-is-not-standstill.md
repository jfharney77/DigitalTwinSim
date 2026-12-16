# TI-039 NvidiaIGX: removing torque is not stopping, and the safety distance must count the coast
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace says the machine is stopped 10 ms after the stop output, because that is when the drive
removes torque. A moving mass keeps moving after torque is gone. The stop ledger needs a braking
stage, and the heartbeat planner's distance needs it too.

## Current state
- `NvidiaIGX/backend/app/engine.py`: `STOP_LEDGER` is window 30 + decide 1 + output 1 + actuate 10
  = 42 ms, where `actuate` is "Drive removes torque".
- The `safe` step's novice text says "The machine is still" and "42 thousandths of a second from the
  freeze to stillness". The engine sets the machine stopped at that step.
- `anatomy.py` and `catalog.py` correctly describe safe torque off (STO) as removing torque only.
- `heartbeat.py` (DCI-149) prices latency as `S = K*T + C` with T ending at torque removal.

## Proposed design
Add a machine model as data: speed, deceleration, brake engage delay, stop type.
- `sto-coast`: torque off, friction only.
- `sto-brake`: torque off, a holding brake engages after a delay.
- `ss1`: a controlled ramp under torque, then torque off.
Stopping time = 42 ms + the mechanical stage; distance travelled is computed in integer mm.
Example (estimates): 1 m/s axis, 5 m/s^2 ramp gives 200 ms of motion after the signal, so
T = 242 ms and K*T with K = 2,000 mm/s is 484 mm, against 84 mm today.

Trace: keep the same phases; on `safe` rename the label to "Torque removed" and add fields
`torqueRemovedMs`, `standstillMs`, `coastMm`. This changes the default trace, deliberately: the
current statement is false. Re-accept the golden digest with that reason.
`GET /api/heartbeat` takes `stoppingMs` so the planner's distance uses time to standstill.

UI: the BoardView machine region shows speed falling after the torque-off instant.

## Implementation steps
1. Add `motion.py` (pure) with the three stop types.
2. Rewrite the `safe` step prose at five levels and the tour script that says "removes torque and".
3. Extend `smcusilent.py` with the same fields so both traces agree.
4. Feed `heartbeat.py` the standstill time; repin its tables and `tools` checks.
5. Update Learn quotes if `course.js` cites 42 ms as time to standstill.

## Acceptance criteria
- No step or leveled string says the machine is still before `standstillMs`.
- `standstillMs >= torqueRemovedMs` for every machine preset.
- A zero-speed machine gives today's 42 ms.
- The heartbeat planner's chosen window is unchanged; only its distance moves.
- A vertical axis with `sto-coast` is refused, since gravity keeps it moving.

## Sources to confirm
- IEC 61800-5-2 definitions of STO and SS1: a paid standard; cite a drive maker's open manual that
  quotes them and say so.
- ISO 13849 / 13855 were not read by DCI-149 either. Speeds and decelerations are estimates.

## Risks
- The twin's subject is the compute board; keep the machine model to one panel.
- Repinning a default trace touches Learn and the tour; run `pytest Learn`.
