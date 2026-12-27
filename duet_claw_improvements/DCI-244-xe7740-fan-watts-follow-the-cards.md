# DCI-244 What DellPowerEdgeXE7740's GPU fans really cost per build: by the fan cube law, sixteen 75 W cards need about 58 W of fan instead of the twin's fixed 2,160 W, so their grid-loss spare at 208 V is about 3,340 W, while a cooler room never rescues the eight 600 W cards (still about 1,300 to 1,700 W short at 20 to 25 °C) and a cap near 455 W a card does (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The XE7740 twin charges the GPU zone a fixed 2,160 W for its twelve
fans in both populations, and says so in its README ("any change in fan
power between populations" is not captured, because Dell gives one fan
figure). That is the honest nameplate choice, but it hides the second
half of the twin's own lesson: fan power is not fixed. Airflow scales
with the heat to carry, and fan power scales with the cube of airflow.
A quarter of the card watts needs about a quarter of the air and about
a sixty-fourth of the fan power.

This item adds a labelled estimate beside the nameplate budget:

- airflow fraction k = (P_cards / 4,800 W) × (T_lim − 30) / (T_lim − T_in),
  calibrated so the eight 600 W cards at Dell's 30 °C inlet limit need
  the fans at full (k = 1);
- fan power = 2,160 W × max(k, k_min)³, with k_min = 0.3 as a minimum
  fan speed (assumed);
- k > 1 means the fans cannot carry the heat at that inlet.

With an assumed effective air limit T_lim = 70 °C (the temperature the
air may reach leaving the cards):

| Build | Inlet | k | Fan W (estimate) | Zone load W | Lose-a-grid headroom at 208 V |
|---|---|---|---|---|---|
| 8 × 600 W | 30 °C | 1.00 | 2,160 | 8,160 | −2,360 (twin's value) |
| 8 × 600 W | 25 °C | 0.89 | 1,517 | 7,517 | −1,717 |
| 8 × 600 W | 20 °C | 0.80 | 1,106 | 7,106 | −1,306 |
| 8 × 600 W | 35 °C | 1.14 | over capacity | — | — |
| 16 × 75 W | 35 °C | 0.29 → 0.30 | 58 | 2,458 | 3,342 (twin: 1,240) |
| 8 × 455 W cap | 30 °C | 0.76 | 942 | 5,782 | +18 |

(Zone load = cards + fans + 200 W baseboard + 1,000 W NICs, the twin's
own terms; the guarantee after psu-3 fails at 208 V is the smaller grid,
2 × 2,900 = 5,800 W, the twin's own figure.)

Three readings:

1. The single-wide build's spare is understated by about 2,100 W in the
   twin, because it pays full fan power for a quarter of the heat.
2. A cooler room helps the double-wide build only a little: even at
   20 °C it stays about 1,300 W short of riding through a grid loss.
3. The lever that works is a per-card power cap: near 455 W a card
   (a 24 % cut), the fans drop to about 940 W and the zone fits on one
   grid at 208 V.

The model also explains Dell's 30 °C inlet limit for the double-wide
build only by construction (the calibration puts k = 1 there, and 35 °C
then needs k = 1.14). The copy must say that, not claim the model
predicts Dell's limit.

## Motivation

- It turns the twin's single fan constant into the physics the twin
  already teaches (heat to carry decides the airflow), and changes the
  sixteen-card verdict by a large margin.
- It answers the question a reader asks after the `psufail` step: "what
  would make the eight-card build survive a grid loss?" The answer
  (cap the cards, not cool the room) is useful and checkable.
- It reuses the twin's ledger exactly; only the fan term becomes a
  function.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeXE7740/backend/app/engine.py`: `GPU_FAN_COUNT = 12`,
  `GPU_FAN_WATTS = 2160`, `BASEBOARD_WATTS = 200`, `NIC_WATTS = 1000`,
  `MAX_INLET_C = {"empty": 35, "dw": 30, "sw": 35}`,
  `gpu_zone_load_watts(accel)`, `budget(...)` (which takes a
  `card_watts` override), `psu_rating_watts`.
- `PowerOnState.gpuFanWatts` is the constant on every step.
- The README's "What the model does not capture" names fan power
  between populations.

## Proposed design

1. **`backend/app/airflow.py`** (pure): `airflow_fraction(card_w_total,
   inlet_c, t_lim=70, cal_w=4800, cal_inlet=30)`, `fan_watts(k,
   k_min=0.3)`, `coolable(k)`, and `card_cap_for_grid_loss(line_volts,
   inlet_c)` (bisection on the per-card watts). Constants in one block,
   each tagged `twin's` or `assumption`.
2. **Optional state fields:** `gpuFanWattsEstimate`,
   `gpuZoneLoadEstimateWatts`, `gpuZoneHeadroomEstimateWatts`, beside
   the nameplate ones, which stay the default story.
3. **A "What if" panel** with the inlet temperature (20 to 35 °C) and a
   per-card cap slider for the double-wide build, showing k, fan watts
   and the lose-a-grid headroom, and the 455 W answer.
4. **Copy:** "estimate from the fan cube law; Dell publishes one fan
   figure", and the calibration caveat above.

## Implementation steps

1. Write `airflow.py` and tests: the six table rows (to 1 W), the cap
   bisection landing within 5 W of 455 W, and properties (fan watts
   rise with card watts and with inlet; never above 2,160 W while
   coolable).
2. Add the three estimate fields with a golden re-pin, keeping every
   nameplate field and invariant unchanged.
3. Add the panel and a tour beat after `same-box-a-quarter-of-the-watts`.
4. Add a sensitivity note: with T_lim = 60 or 80 °C the sixteen-card
   fan stays at the 58 W floor and the 25 °C double-wide fan ranges
   about 1,360 to 1,620 W, so the readings hold.

## Acceptance criteria

- The nameplate story and its invariants are unchanged; the estimates
  sit beside them, labelled.
- The panel reproduces the table and the 455 W cap.
- The copy never says Dell's 30 °C limit is predicted by the model.

## Effort estimate with reasoning

M (about 4 to 6 hours): one small pure module with a closed form and a
bisection, three optional fields, and one panel; the work is mostly
keeping the two ledgers (nameplate and estimate) visibly separate.

## Risks

- The cube law holds for a fixed fan and system curve; real fans run
  against changing impedance and have efficiency changes. It is a
  first-order estimate and must say so.
- T_lim and k_min are assumptions that move the numbers; the
  sensitivity note shows the conclusions survive reasonable values.
- Real card power draws less than the cap most of the time; the item
  is about the budget, as the twin is.

## Status history

- 2026-12-12: Proposed (08:00 ET slot). Constants from `engine.py` and
  the README on `add-ai-factory-twins` `5f368ec`; T_lim, k_min and the
  cube-law calibration are this item's own assumptions, and every
  table value is this item's own arithmetic.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
