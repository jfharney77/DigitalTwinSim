# DCI-364 Draw each pin's current on NvidiaGeForceRTX5090's CardView: six bars against the 9.2 A rating (7.82 A each when the contacts are even; 19.85 A on two and 1.80 A on four when they are not), each wire tinted by its I² heat (6.4 times the even share on the two hot wires, 2.2 times in total), and the card's one 46.92 A reading beside them, the same in both cases

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

NvidiaGeForceRTX5090's one honest limitation is that the card joins the six
12 V pins before it measures current (`pinsMonitoredIndividually == 0`).
The engine already computes what that hides: `sharing_table()` runs a
current divider over even and uneven contacts and returns `pinAmps`,
`maxPinAmps`, `pinsOverRating` and `visibleToTheCard`. But `CardView` only
lights the six pins together; the per-pin amps appear nowhere on the
picture, so the twin's most important finding lives in a table.

Draw it on the card: beside the connector, **six current bars** with a tick
at the 9.2 A pin rating, a two-way toggle **Even contacts / Uneven
contacts**, each cable wire **tinted by I²** (its share of heating relative
to the even case), and the card's **single sum meter** reading 46.92 A in
both positions of the toggle. The picture then says what the README says
in prose: same total, same reading on the card, two wires at more than
twice their rating.

## Figures (engine.py on `add-ai-factory-twins`)

Connector at full load: 575 W card minus the slot's share = 563 W,
46.92 A at 12 V.

| Case | Contact mΩ (illustrative) | Pin amps | Max / rating | Pins over 9.2 A | Card reads |
|---|---|---|---|---|---|
| Even | 6, 6, 6, 6, 6, 6 | 7.82 each | 0.85 (margin 1.18) | 0 | 46.92 A |
| Uneven | 1, 1, 11, 11, 11, 11 | 19.85, 19.85, 1.80 × 4 | 2.16 | 2 | 46.92 A |

Derived here for the tint (same wire resistance on every wire): a hot wire
carries (19.85 / 7.82)² = **6.44 times** the even share's heat, a cold one
0.05 times, and the six wires together **2.18 times** the even total. The
contacts themselves heat less in the uneven case (0.93 W against 2.20 W),
because the two carrying contacts are the good ones; the heat moves into
the wires and their crimps, which is the point to draw. The engine's
resistances are illustrative and chosen to match the pattern der8auer
measured, as its own comment says; the bars must carry that label.

## Motivation

- The twin's "honest half" is invisible on the page where people look.
- A toggle that changes six bars and leaves the card's meter still is the
  clearest possible picture of "visible to the card: false".
- It uses only fields the API already serves, so the engine, golden trace
  and invariants stay untouched.

## Current state

- `NvidiaGeForceRTX5090/backend/app/engine.py`: `PIN_RATING_A = 9.2`,
  `pin_currents()`, `SHARING_CASES`, `sharing_row()`, `sharing_table()`;
  `PowerResponse` carries `sharing`.
- `frontend/src/components/CardView.tsx`: region kinds include `cable`,
  `powerpin`, `sense`, `merge`; pins light together; a filled share shows
  connector draw over the sensed limit. No per-pin current.
- `PowerCounters.tsx`: step numbers including `evenSharePinAmps` and
  `pinMargin`.
- Related but different: DCI-168 (Approved) models the
  connector's heating and wear over time; this item only draws what the
  engine computes today, and can later read DCI-168's per-pin output.

## Proposed design

- New pure helper `frontend/src/pinGlyphs.ts`: `pinBars(row, rating)` →
  six `{pin, amps, fraction, over}`; `wireTint(row, evenAmps)` → six
  `(amps / evenAmps)²` values clamped for colour; `cardReading(row)` →
  `connectorAmps`.
- `PinCurrentPanel.tsx`: drawn in CardView's `cable` region frame on steps
  where the connector carries current; the bars scale to 20 A with the
  9.2 A tick; the toggle defaults to Even; over-rating bars use the error
  token. Accessible names read "pin 1, 19.85 amps, rating 9.2".
- On steps before the connector carries (seated to sense), the panel shows
  empty bars and the line "the sense pins set the limit before any current
  flows" so it does not contradict the signature tour step.

## Implementation steps

1. Write `pinGlyphs.ts` with Vitest cases pinned to the table (7.82 × 6;
   19.85, 19.85, 1.80 × 4; tint 6.44 and 0.053; reading 46.92 in both).
2. Write `PinCurrentPanel.tsx` and pass `sharing` and the cursor's step
   from `App.tsx` into `CardView` behind an optional prop.
3. Tint the six `cable` wire paths from `wireTint` when the panel is on.
4. Add the illustrative-resistance label from `SHARING_CASES`' basis.
5. `npm run build`; backend tests unchanged.

## Acceptance criteria

- With the toggle on Uneven, exactly two bars cross the rating tick and
  the card reading is unchanged from Even.
- Bar values equal `sharing[*].pinAmps` from the API, not recomputed.
- The anatomy geometry tests and golden trace are unchanged.

## Effort estimate

M (about 3 to 5 hours): one helper with tests, one panel, an optional prop
on CardView and the wire tint.

## Risks

- The uneven resistances are illustrative; the bars must not read as a
  measurement of any card. Keep the basis line on the panel.
- The tint assumes equal wire resistance; say so in the legend.
- Six thin bars inside the cable region can crowd the map; place the panel
  beside the connector, not over it, and keep it out of the tour's camera
  boxes.

## Status history

- 2026-12-16: Proposed (catalog run, 08:00 ET slot, started from the
  channel). Figures from `NvidiaGeForceRTX5090/backend/app/engine.py` on
  `add-ai-factory-twins` at `5f368ec`; heat ratios derived here.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
