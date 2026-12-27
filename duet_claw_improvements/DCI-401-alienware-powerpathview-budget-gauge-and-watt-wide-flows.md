# DCI-401 Draw the adapter's budget on DellAlienware's PowerPathView: a fill gauge on the brick (280 of 280 W at full load, with the 27.2 W the pack adds drawn as an amber overflow), every flow as wide as its watts so the jack visibly splits into system, charge and pack, the charge flow squeezed from 90 to 52.8 W on the 360 W brick, and 220 W of the unrecognized 280 W brick hatched as withheld

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`PowerPathView` is DellAlienware's centrepiece: wall, brick, DC-in jack,
EC and charger, battery and board, with each flow drawn as a dashed line
that animates while power moves and a wattage label beside it. Every flow
has the same stroke, and the brick has no notion of how full it is. So
the twin's main lessons, which are all about a budget, have to be read
from numbers:

- On the 280 W brick at full load the system wants 307.2 W, the brick
  gives all 280 W and the pack adds 27.2 W.
- On the 360 W brick at full load the system fits, but the charge flow
  drops from 90 W to the 52.8 W the brick has left.
- On the unrecognized 280 W brick the EC caps the processor at 25 W and
  the graphics at 10 W, so the brick delivers 60 W and 220 W of it sits
  unused.

This item draws the budget:

1. **A fill gauge on the brick.** A bar under the "adapter" label, as
   long as the adapter's rating, filled to `acW`. Full is drawn in the
   AC colour; the part of `systemW` beyond the rating (`batteryW` on a
   hybrid step) continues past the bar's end as an amber overflow segment
   of the same scale, labelled "+27.2 W from the pack".
2. **Flows as wide as their watts.** Stroke width proportional to the
   watts on each flow (wall to brick and brick to jack at `acW`, charger
   to board at `systemW`, charger to battery at `chargeW`, battery to
   charger at `batteryW`), with a hairline minimum so a 3 W standby flow
   stays visible. At the jack the eye then sees
   `acW = systemW + chargeW − batteryW` as widths, and the identity is
   written once beside the charger in small type.
3. **The squeeze.** When the charge flow is below the charger's bulk rate
   (90 W for ExpressCharge) because of the budget, a ghost outline of the
   90 W width sits behind the live 52.8 W flow, with "budget" as the
   reason, so the reader sees what the load took from the pack.
4. **What the EC withheld.** On an unrecognized adapter, the gauge's
   unused part is hatched and labelled "withheld: the EC won't budget
   power it can't verify" (the engine's own comment), with the withheld
   watts.

| Step (m18 R2, performance) | Gauge | Overflow | Charge flow (ghost) | Withheld |
|---|---|---|---|---|
| 280 W, full load, steady | 280 / 280 W (100 %) | 27.2 W | 0 W | none |
| 360 W, full load, steady | 360 / 360 W (100 %) | none | 52.8 W (90 W ghost) | none |
| 360 W, gaming, steady | 343.8 / 360 W (95.5 %) | none | 90 W | none |
| 280 W, gaming, steady | 280 / 280 W (100 %) | none | 26.2 W (90 W ghost) | none |
| unrecognized 280 W, full load, steady | 60 / 280 W (21.4 %) | none | 0 W (charging disabled) | 220 W |
| any brick, bulk charge step | 93 / rating | none | 90 W | none |

(Values from running `simulate()` on `5f368ec`.)

## Motivation

- Every one of the twin's adapter lessons is a fraction of a budget, and
  the schematic currently draws none of them. A full gauge plus an amber
  overflow says "hybrid power" before the caption does.
- Equal-width flows hide the identity the engine enforces in `emit()`;
  watt-wide flows make it visible at the jack, which is where the
  diagnostics trace asks the reader to look.
- The unrecognized brick is the twin's failure lesson, and "60 W from a
  280 W brick" is much clearer as a mostly hatched bar than as a number.
- No catalog item touches `PowerPathView` yet; DCI-305 and DCI-342 change
  DellAlienware's engine and catalog, not this drawing.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellAlienware/frontend/src/components/PowerPathView.tsx` (323 lines):
  `Flow` draws a base path and an animated dashed overlay with a single
  stroke class (`pp-flow-base`, `pp-flow-on`); `Block`, `Fan`, the battery
  fill bar and the wattage labels (`fmtW`) read `PowerState` (`acW`,
  `systemW`, `chargeW`, `batteryW`, `batteryPct`, `cpuW`, `gpuW`,
  `fanPct`, `activeRegions`, `failedRegions`). The brick is a fixed
  `rect` labelled "adapter / 19.5 VDC out" with an LED dot.
- `frontend/src/types.ts`: `AdapterOption` (`watts`, `recognized`),
  `SimulateResponse` carries `adapter`, `summary`, `trace`.
- `backend/app/engine.py`: `budget = adapter.watts`; for an unrecognized
  adapter `THROTTLED_CPU_W = 25` and `THROTTLED_GPU_W = 10`;
  `CC_EXPRESS_W = 90`; `topup()` charges with `min(cc_w, budget −
  system_w)`.
- `PowerState` carries no granted budget; the frontend would have to
  re-derive the EC's cap on an unrecognized brick, which would duplicate
  engine logic.

## Proposed design

- Backend: add optional `budget_w` (the EC's granted budget on that step:
  the rating when recognized, `idle_w + THROTTLED_CPU_W +
  THROTTLED_GPU_W` = 60 W when not, 0 before the handshake) and
  `charge_ceiling_w` (`cc_w`, the rate the charger would take with no
  budget limit) to `PowerState`. Both default to `None`, so goldens
  without them are unchanged; the golden test regenerates with the two
  fields once, reviewed by hand.
- Frontend: `DellAlienware/frontend/src/budgetGlyphs.ts`, pure:
  - `gaugeFill(state, adapter) -> {ratingW, fillW, overflowW, withheldW,
    fraction}`;
  - `flowWidth(watts, maxW = 400) -> number` (hairline 0.25 viewBox
    units plus up to 2.0, monotone, clamped);
  - `squeeze(state) -> {liveW, ghostW, reason} | null` (ghost only when
    `chargeW < charge_ceiling_w` and the phase is a running phase).
- `PowerPathView` takes an optional `adapter` prop; with it, it draws the
  gauge under the brick label, passes widths to `Flow` through a new
  `width` prop, adds the ghost path and the identity line. Without the
  prop it draws exactly as today.

## Implementation steps

1. Add `budget_w` and `charge_ceiling_w` in `engine.py`'s `emit()` and
   `models.py`, with tests: 280 / 360 / 60 W on the three adapters at
   steady, and `acW ≤ budget_w` on every step after the handshake.
2. Write `budgetGlyphs.ts` and its Vitest cases on the six rows of the
   table above (gauge fractions 1.0, 1.0, 0.955, 1.0, 0.214; overflow
   27.2; ghost 90 behind 52.8 and 26.2; withheld 220) and the hairline
   minimum at 3 W.
3. Wire the prop from `App.tsx`, draw the gauge, widths, ghost and the
   hatched withheld segment in `PowerPathView`, and extend the SVG's
   `aria-label` with the gauge sentence ("adapter 280 of 280 watts, the
   pack adds 27.2").
4. Add the gauge to `Legend.tsx` and check both themes and the smoke
   test.

## Acceptance criteria

- On every step the drawn widths at the jack satisfy
  `w(acW)` against `w(systemW)`, `w(chargeW)` and `w(batteryW)` through
  the same scale, and the gauge fill equals `acW / budget rating`.
- The six table rows render as listed; the withheld hatch appears only on
  an unrecognized adapter.
- Without the `adapter` prop the component's output is unchanged.

## Effort estimate

M (about 4 to 6 hours): two optional backend fields with tests, one pure
helper with Vitest cases, and drawing work in one component whose layout
already has room under the brick.

## Risks

- Stroke widths in a 100 × 64 viewBox are small; the maximum must stay
  readable without overlapping the charger block. The spec caps it at
  2.25 units and tests the clamp.
- The overflow segment extends past the brick toward the jack; it must
  not cover the 280 W label. Placing it under the flow, not on it, avoids
  that.
- If DCI-305 changes the charge rates, the ghost's 90 W changes with it,
  which is the point of reading `charge_ceiling_w` from the engine.

## Status history

- 2026-12-17: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Component read and traces run on `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
