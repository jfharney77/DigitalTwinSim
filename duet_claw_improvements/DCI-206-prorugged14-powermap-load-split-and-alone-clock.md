# DCI-206 Draw where the watts go on DellProRugged14's PowerMapView: a load-split bar above the bus (17 W outdoors as 5 computing, 7.5 display, 4.5 radio against 8.5 W in the cab), a bus line as thick as its watts, an "alone for" clock on the feeding pack (3.1 h at 17 W with the other bay open, 6.3 h at 8.5 W), and a ledger strip that crosses the 107 Wh installed line 70 minutes into the last stretch

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

`PowerMapView` draws the Pro Rugged 14's argument as topology: two bays
below one bus, every load above it, and a charge bar in each bay. The
numbers that make the argument land are in `ShiftCounters` as text: how
the load splits, how long the one feeding pack could carry it alone, and
that the shift delivers more than the two packs held at the start. The
map itself never changes with the load: the bus line is the same width at
0.2 W and at 26 W, and the open-bay step (the twin's "honest cost") looks
the same outdoors as in the cab. This item puts those three numbers on the
map, from fields the trace already carries, with no engine change.

## Worked case (unchanged engine, `add-ai-factory-twins` 5a22ed8)

From `run_shift()`; `systemWatts` is the total and equals compute +
display + radio on every step.

| Step | Phase | Compute W | Display W | Radio W | Total W | Feeding pack alone for | Delivered so far |
|---|---|---|---|---|---|---|---|
| 1 | boot | 22.0 | 3.0 | 1.0 | 26.0 | 2.05 h | 0.2 Wh |
| 2 | work (cab) | 4.5 | 2.5 | 1.5 | 8.5 | 3.27 h | 25.7 Wh |
| 3 | work (outdoors, 1,100 nits, 5G) | 5.0 | 7.5 | 4.5 | 17.0 | 0.30 h | 48.3 Wh |
| 5 | pull (bay A open) | 5.0 | 7.5 | 4.5 | 17.0 | 3.13 h | 48.7 Wh |
| 8 | carry (cab) | 4.5 | 2.5 | 1.5 | 8.5 | 0.58 h | 96.9 Wh |
| 9 | second swap (bay B open) | 4.5 | 2.5 | 1.5 | 8.5 | 6.27 h | 97.1 Wh |
| 11 | end | 4.5 | 2.5 | 1.5 | 8.5 | 3.77 h | 118.4 Wh |

- Going outdoors triples the display (2.5 to 7.5 W) and the radio (1.5 to
  4.5 W) while compute barely moves (4.5 to 5.0 W), so the open-bay window
  outdoors (step 5, 3.1 h of cover) is half the one in the cab (step 9,
  6.3 h). That is the README's "halved by the 1,100-nit panel and the 5G
  uplink" claim, which the map can show instead of state.
- The delivered total passes the 107 Wh installed at the start only in
  the last stretch: 97.15 Wh after step 10, so the line is crossed
  (107 − 97.15) / 8.5 = 1.16 h, about 70 minutes, into step 11's 2.5 h.

## Motivation

The twin's hero counter is `powerInterruptions = 0`, and the drawing is
meant to say why. A reader watching the map sees bays light and open but
not that the outdoor stretch is the dangerous one, nor that the swap is
what carries the shift past what two packs hold. Both are true in the
trace and visible only as counter text.

## Current state

- `DellProRugged14/frontend/src/components/PowerMapView.tsx` (262 lines):
  regions from `anatomy.py`; connectors from each load and bay to the
  one bus, lit when active (stroke 0.7 or 0.3, never by watts); per-bay
  charge bar from `bays` and `packWhFull`; two fixed captions.
- `ShiftState` (`backend/app/models.py`, `frontend/src/types.ts`) already
  has `computeWatts`, `displayWatts`, `radioWatts`, `systemWatts`,
  `supplyingHours`, `deliveredWhTotal`, `durationSeconds`; the response has
  `installedWhAtStart` and `packWhFull`.
- `ShiftCounters.tsx` prints the split, the hours and the delivered total
  as text. `App.tsx` passes `bays` to the map but none of these fields.
- No catalog item has touched this twin's views (DCI-072 only kept clear of
  it).

## Proposed design

All frontend, all optional props, today's SVG unchanged when none is
passed.

1. **Load-split bar** just above the bus: three segments (compute, display,
   radio) in the kind colours of the cpu, display and radio regions, widths
   in proportion to watts on a fixed 26 W scale (the boot peak), with the
   total at the right end. Outdoors it reads 17 W, in the cab 8.5 W, and
   the display segment visibly triples.
2. **Bus stroke by watts**: the bus line and the lit links drawn at
   `0.3 + 1.3 × W / 26` units, so standby is a hairline and boot is
   thickest. Unlit links stay at 0.3.
3. **"Alone for" clock** on the feeding bay: a small dial whose sweep is
   `min(supplyingHours, 8) / 8` of a turn, labelled "alone 3.1 h". On a
   step where the other bay is open the dial is outlined in the accent
   colour; that is the window the twin calls its honest cost.
4. **Ledger strip** under the map: a bar of `deliveredWhTotal` against a
   scale of 120 Wh, a tick at `installedWhAtStart` (107 Wh) labelled
   "installed at start", and each pack's contribution as a segment (A, B,
   C, D) from the per-pack ledger the engine already closes. During
   playback of step 11 the bar crosses the tick about 70 minutes in.

A small helper `powerGlyphs.ts` (pure): `splitSegments(state)`,
`busStroke(w)`, `aloneSweep(h)`, `ledgerSegments(trace, i)` with the
crossing time `crossesInstalledAt(trace)`.

## Implementation steps

1. Write `frontend/src/powerGlyphs.ts` with Vitest cases: step 3 split
   5 / 7.5 / 4.5 summing to 17; `busStroke(0.2)` near 0.31 and
   `busStroke(26)` 1.6; `aloneSweep(3.13)` and `aloneSweep(6.27)` in a
   1 : 2 ratio; `crossesInstalledAt` gives step 11 at 1.16 h.
2. Add optional `split`, `aloneHours`, `ledger` props to `PowerMapView`
   and draw the four layers; extend the map's viewBox by the strip height
   only when `ledger` is passed.
3. Pass the props from `App.tsx` on the shift page only; anatomy and tour
   pages stay as they are.
4. Check text contrast on the bar segments with the twin-ui palette (and
   DCI-035's check if it has landed).

## Acceptance criteria

- With no new props, `PowerMapView` renders byte-identical SVG.
- At step 3 the split bar reads 5 / 7.5 / 4.5 W and 17 W; at step 2 it
  reads 4.5 / 2.5 / 1.5 W and 8.5 W.
- The open-bay dial reads 3.1 h at step 5 and 6.3 h at step 9.
- The ledger tick sits at 107 Wh and the bar passes it only during
  step 11.
- No backend file, trace or golden digest changes.

## Effort estimate with reasoning

M: one pure helper with tests and four SVG layers in one component, all
from existing fields. About 4 to 5 hours, most of it layout inside the
map's 105 × 73 box.

## Risks

- The watts are the twin's illustrative figures; the bar should carry the
  same "illustrative" note the counters do.
- The map is small; four layers can crowd it. Keep the ledger strip
  outside the map frame and the dial inside the bay only.

## Status history

- 2026-12-11: Proposed (04:00 ET slot). `PowerMapView.tsx`, `models.py`,
  `types.ts`, `ShiftCounters.tsx` and the README read on
  `add-ai-factory-twins` 5a22ed8; every figure from running the unchanged
  engine. First catalog item for DellProRugged14's views.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
