# DCI-054 Who pays for PhysicsMX7000's fans: the shared fan watts billed to the sleds that caused them

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

PhysicsMX7000's first lesson is that "the fan wall belongs to the chassis":
the controller holds the hottest sled at target, so one busy sled sets the
rpm for all eight bays, and the cubic fan power is booked to the chassis.
The twin states the noisy-neighbour tax but never says how big each
neighbour's share of it is. This item adds the per-sled fan bill, computed
by the one split that is fair for a "the biggest need sets the cost"
problem: the Shapley value of the airport game, which has an exact
closed form. With the twin's own constants, one sled at 100 % among seven at
30 % drives the fans to 92 % rpm and 316 W, and its fair share is 313 W.
Splitting by sled power, the obvious alternative, bills it 81 W and charges
each quiet neighbour 34 W for fans they did not need. Add a second busy
sled and the fan watts do not change at all; the two now split them.

## Motivation

- Chargeback is a question real MX7000 owners ask: several teams share one
  chassis, and the chassis-level fan and PSU watts appear on nobody's bill.
- It makes the cube visible as money: in the twin's numbers, moving one
  sled from 70 % to 100 % CPU raises chassis fan power from 20 W to 316 W.
- It is pure arithmetic on fields the engine already computes, so it adds a
  lesson without touching the physics.

## Current state

All paths on `add-ai-factory-twins` (head `bf67a14`).

- `PhysicsMX7000/backend/app/engine.py`: `fan_w = alive_fans * fan_pmax_w *
  (rpm/100)^3`; airflow `cfm = fan_cfm * alive_fans * rpm/100`, split evenly
  across eight slots (`m_slot = m_dot / SLED_COUNT`); each compute sled's
  steady temperature `air + cpu_per_socket * sled_r_th` with
  `air = inlet + sled_w / (m_slot * cp)`; the controller steps rpm by
  `fan_kp * (T_hottest − sled_target_c)`, floored at `fan_floor_pct`.
- `SimState` has `sled_power_w[8]`, `sled_temp_c[8]`, `fan_power_w`,
  `fan_rpm_pct`, `hottest_slot`; nothing per sled for fans.
- Constants: 9 fans, 45 W and 65 CFM each, floor 20 %, target 78 °C,
  `sled_r_th` 0.15 K/W.

## Proposed design

### Each sled's standalone need

For sled `i`, the rpm that would hold it exactly at target if it were the
only sled that mattered, from the engine's own steady-state equations:

```
budget_i = T_target − T_inlet − cpu_per_socket_i · R_th
m_i      = P_i / (c_p · budget_i)                    (kg/s per slot)
d_i      = clamp(100 · m_i / m_slot(100 %), floor, 100)
```

If `budget_i ≤ 0` the sled cannot reach target at any airflow (it will
throttle); `d_i = 100`. Storage sleds use `storage_rise_c` in place of the
CPU term; empty bays have `d_i = floor` and no bill.

### The airport game

The cost of serving a set `S` of sleds is the fan power at the largest need
in `S`: `v(S) = F(max_{i∈S} d_i)` with `F(r) = n_fans · P_max · (r/100)^3`
and `v(∅) = 0`. Its Shapley value (Littlechild and Owen, 1973) is: sort the
needs `d_(1) ≤ … ≤ d_(k)`; the increment `F(d_(j)) − F(d_(j−1))` (with
`F(d_(0)) = 0`) is split equally among the `k − j + 1` sleds whose need is
at least `d_(j)`. O(k log k), exact, and it satisfies:

- **Budget balance:** the shares sum to `F(max d)`.
- **Nobody pays for a need they do not have:** a sled at the floor pays
  only its equal part of the floor cost.
- **Equal needs pay equally**, and a sled whose need rises never pays less.

### Matching the trace's actual fan watts

The controller is dynamic, so `fan_power_w` at a tick is not exactly
`F(max d)`. The bill scales the Shapley shares to the tick's actual fan
watts: `bill_i = φ_i · fan_power_w / F(max d)` (equal split if all needs are
at the floor). The identity tested every tick is `Σ bill_i == fan_power_w`.

### Worked numbers (twin constants, inlet 25 °C, 250 W TDP sockets, 16 DIMMs at 50 %)

| Case | Needs (rpm %) | Fan W | Shapley, busy sled | Shapley, each quiet sled | Split by sled power, busy / quiet |
|---|---|---|---|---|---|
| 1 at 100 %, 7 at 30 % | 92, 20 | 315.7 | 312.9 | 0.4 | 80.6 / 33.6 |
| 2 at 100 %, 6 at 30 % | 92, 92, 20 | 315.7 | 156.6 each | 0.4 | 70.1 / 29.3 |
| 1 at 70 %, 7 at 30 % | 36.6, 20 | 19.8 | 17.0 | 0.4 | 3.9 / 2.3 |

These were computed from the twin's formulas while writing this spec; the
tests pin them.

### Data model and UI

- `SimState.sled_fan_need_pct: list[float]` and
  `SimState.sled_fan_bill_w: list[float]` (8 each).
- `Summary.fan_bill_wh: list[float]`: each sled's fan energy over the run.
- In the twin's `Instruments`, a "Fan bill" row of eight small bars beside
  the existing sled power bars, with a toggle between the Shapley bill and
  the split-by-power bill so the reader sees the difference. The
  explain-mode text gives the airport-game rule in one sentence.

## Implementation steps

1. Write pure `fanbill.py`: `standalone_need(sled, load, env, constants)`,
   `airport_shapley(needs, F)`, `scale_to(actual_w, shares)`.
2. Tests: the three table rows; budget balance on every tick of every
   preset; a brute-force Shapley over all 8! orderings for random needs
   (seeded) equals the closed form; a sled at the floor never pays more
   than `F(floor)/k`.
3. Wire the two `SimState` fields and the summary into the engine.
4. Instruments row and toggle; mirror fields in `types.ts`.
5. One preset, "The noisy neighbour's bill", from the first table row.

## Acceptance criteria

- `Σ sled_fan_bill_w == fan_power_w` within 0.1 W on every tick.
- The brute-force Shapley check passes for 200 seeded need vectors.
- The three table rows reproduce to 0.1 W.
- Existing traces' other fields are unchanged (the new fields are additive).

## Effort estimate with reasoning

M (3 to 5 hours). The algorithm is a sort and a loop; the standalone need
inverts equations the engine already has. Most of the time is the UI row
and the tests.

## Risks

- The standalone need uses steady-state equations while the trace is
  transient; the scaling step keeps the books balanced, and the spec says
  the bill is an allocation, not a measurement.
- The twin's even airflow split per slot is itself a simplification; with
  per-slot airflow (if a later item adds it) the need inversion changes,
  not the allocation rule.
- Readers may take the Shapley bill as Dell's billing method. The UI must
  say it is this simulator's allocation; OpenManage Enterprise's real power
  reporting is per device, not a fan split.

## Status history

- 2026-12-05: Proposed. Table computed from the twin's own constants and
  formulas on `add-ai-factory-twins` (head `bf67a14`).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsMX7000/backend/app/fanbill.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
