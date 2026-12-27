# DCI-136 Draw the click's lap on NvidiaGeForceNOW's LoopView: a time ring whose arcs are each stage's microseconds, the queue's wait hatched on the downlink against the 16 ms slack, and the late frames counted at the display

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

The GeForce NOW twin's one idea is "the round trip is the budget": seven
stage fields in integer microseconds that sum exactly to `roundTripUs`
(42,500 µs at the `photon` step, of which the two network crossings are
23,500). Today `LoopView` draws the loop as boxes whose sizes are fixed
geometry (the downlink is drawn largest because the anatomy says so), and
it receives only `anatomy`, `active` and `selected`. Nothing on the map
moves with the ledger: the reader sees the budget as numbers in the
counters and never as a share of the lap.

This item draws a **time ring** around the map: a closed track whose full
circumference is the closed round trip at `photon` (42,500 µs), cut into
one arc per stage, each arc's length equal to that stage's microseconds on
the current step. A round trip longer than one lap keeps going on an outer
lap, so the `degrade` step's 128,583 µs (75,000 of them queue wait) is
drawn as just over three laps, and `adapt`'s 43,250 µs overruns the first
lap by 750 µs. Because the ledger is "what the followed click has spent so far",
the ring fills as the click travels (input, uplink, render, encode,
downlink, decode, display) and closes at `photon`. Three more layers ride
on it:

- the **queue wait** (`queueDelayUs`) drawn hatched inside the downlink's
  arc, with a tick at `arithmetic.slackUs` (16,000 µs) measured from the
  start of the wait, so the `degrade` step shows the 75,000 µs hatch running 59 ms past
  the tick;
- a **dot** at the end of the filled part, which is where the click is;
- a **late-frame tally** at the display region: one small bar per frame in
  `framesPastDeadline` up to 40, then a number, over `framesSent` (9 of
  133 at `degrade`, 38 of 241 at `adapt`).

## Motivation

- The twin's claim is a share ("the network spends more than half the
  budget"), and a share is what a ring shows at a glance. The test that
  pins "network > render + encode + decode" becomes something the eye can
  check: the two network arcs are longer than the three compute arcs
  together.
- `#compare` already puts a local gaming PC beside the stream. On the same
  scale the local ring is 13,000 / 42,500 = 31 % of a lap, which is the
  twin's counterfactual drawn instead of stated.
- `degrade` and `adapt` are the twin's failure story, and today the map
  does not change when the queue builds. The hatch passing the slack tick
  is the moment a frame becomes late.
- `future_enhancements/assets/visual_adoption.json` marks this twin's
  `flow` visual "na" (no rate along a path) and its `viz` as the TraceViz
  counters and timeline. A ring is neither: it draws the ledger on the map
  itself, which no adopted or planned visual does here.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a` (unchanged since).

- `NvidiaGeForceNOW/frontend/src/components/LoopView.tsx` (270 lines):
  data-driven regions from `anatomy.py`, `overlay` slot used by `#compare`
  for `DiffOutline`; no access to `StreamState`.
- `NvidiaGeForceNOW/frontend/src/App.tsx`: three `LoopView` mounts (tour
  stage, main trace, and the two `#compare` panes).
- `NvidiaGeForceNOW/frontend/src/types.ts`: `StreamState` carries
  `inputUs`, `uplinkUs`, `renderUs`, `encodeUs`, `downlinkUs`, `decodeUs`,
  `displayUs`, `roundTripUs`, `networkUs`, `queueDelayUs`, `framesSent`,
  `framesPastDeadline`, `framesDropped`; `Arithmetic` carries `slackUs`
  (16,000) and `localRoundTripUs` (13,000).
- `NvidiaGeForceNOW/backend/app/engine.py`: `_LOOP` order is controls,
  uplink, dc-network, game-cpu, gpu, encoder, downlink, app, display;
  `run_queue` marks a frame late when the queued bits ahead of it take
  longer than `SLACK_US` to drain.
- Anatomy: map 100 × 60, regions from x 3 to 97 and y 4 to 54, so a track
  at the map's margin clears every region.

## Proposed design

1. **`frontend/src/ringArcs.ts`** (pure, no React):
   - `STAGES`: `[["inputUs","controls"], ["uplinkUs","uplink"],
     ["renderUs","gpu"], ["encodeUs","encoder"], ["downlinkUs","downlink"],
     ["decodeUs","app"], ["displayUs","display"]]`, in `_LOOP` order.
   - `ringScale(trace)`: the `roundTripUs` of the first step on which all
     seven stage fields are non-zero (`photon`, 42,500 µs). One lap is that
     round trip; the scale is fixed for the whole trace so laps compare.
     (Scaling to the trace's largest round trip instead would shrink the
     happy path to a third of a lap, because `degrade` reaches
     128,583 µs.)
   - `ringArcs(state, scaleUs)`: `{stage, regionId, start, end}` in
     laps (a value above 1 is on an outer lap), zero-length stages
     omitted, `end` of the last arc equal to `roundTripUs / scaleUs`
     exactly. Laps past `MAX_LAPS = 4` are not drawn; the overrun is
     printed as a number at the end of the fourth lap.
   - `queueArc(state, scaleUs)`: the last `queueDelayUs` of the downlink
     arc (the wait happens after propagation and transit in the engine's
     own downlink sum, so it is drawn at the arc's end), and
     `slackTick(state, slackUs, scaleUs)` at the queue arc's start plus
     `slackUs`, clamped to the downlink arc and flagged `passed` when
     `queueDelayUs > slackUs`.
   - `pointAt(laps, track)`: position on a rounded-rectangle track (inset
     1.2 units outside the regions, each further lap another 1.0 unit out), starting at the bottom-left beside
     `controls` and running clockwise along the bottom (uplink side), up
     the right edge (cloud), left along the top (encoder, downlink, app)
     and down to `display`, so each arc sits on the side of the map where
     its stage lives.
2. **`LoopView`** gains optional props `state?: StreamState`,
   `ringScaleUs?: number`, `slackUs?: number`. When given, it draws, under
   the regions: the track (thin, `--border`), each arc in its region kind's
   colour from `kindStyles`, the hatched queue arc, the slack tick (danger
   colour once passed), the dot, and a thin leader from each arc's midpoint
   to its region's nearest edge. The tally is drawn inside `display`'s
   bottom edge. Labels: each arc over 8 % of the lap carries its stage time
   in ms; the ring's caption reads "42.5 ms round trip, network 23.5 ms".
3. **`App.tsx`** passes `state`, `ringScale(trace)` and
   `arithmetic.slackUs` to the main mount (the map's margin grows by four
   lap widths); both `#compare` panes get the same scale, the local pane fed from `localRoundTripUs` split by the
   engine's `local_ledger()` (added to `Arithmetic` as `localLedgerUs`,
   an additive field).
4. Reduced motion: the dot does not animate between steps; arcs change
   instantly (no tween), in line with DCI-115.

## Implementation steps

1. Write `ringArcs.ts` and `test/ringArcs.test.ts` on the trace fixture:
   arcs sum to `roundTripUs / scale` on every step; the `photon` step's
   arcs are 1,000, 10,000, 7,000, 3,000, 13,500, 3,000 and 5,000 µs (the
   values the engine produces today, read by running `simulate()`); the
   network arcs (23,500) are longer than render + encode + decode
   (13,000); `degrade` ends at 128,583 / 42,500 = 3.03 laps with a
   75,000 µs queue arc; `slackTick.passed` is false on `steady` and true on
   `degrade`; `adapt` ends at 1.018 laps.
2. Add `localLedgerUs` to `Arithmetic` (backend model, engine, types) with
   a test that it sums to `localRoundTripUs`.
3. Draw the layers in `LoopView` behind the regions, then the tally.
4. Pass the props from `App.tsx`; check `#compare` shows the 31 % ring.
5. Run the twin's tests, `npm run build`, the smoke modes (light, dark,
   mobile, keyboard) and the DCI-035 contrast check on the arc labels.

## Acceptance criteria

- On every step the ring's filled length equals `roundTripUs /
  ringScale` laps, and each arc equals its stage field.
- At `photon` the ring closes at the 42,500 µs notch; the two network arcs
  together are 23,500 / 42,500 = 55 % of the closed lap.
- On `degrade` the ring runs to just past three laps, the hatch runs past
  the slack tick and the tally shows 9 late of 133 sent; on `adapt`, 38 of
  241.
- In `#compare` the local ring is 13,000 / scale of a lap on the same
  scale as the stream's.
- No backend trace field changes; golden digests are unchanged
  (`localLedgerUs` lives in `Arithmetic`, not in the trace).

## Effort estimate

M (about 5 hours). One pure helper with Vitest cases, one additive
arithmetic field, and four SVG layers in an existing component; the track
geometry is the only fiddly part.

## Risks

- Three laps of spiral at `degrade` may read as clutter. If the mobile
  smoke says so, fall back to one lap plus a "+86.1 ms" overrun label
  (128,583 − 42,500 µs); the helper returns both forms.
- The arcs sit on the map's edge, not on the regions, so the reader must
  link arc to region. The leaders and matching kind colours carry that;
  check it on the mobile smoke.
- The stage split is the twin's illustrative split (NVIDIA publishes no
  stage breakdown, as the README says). The ring's caption must keep the
  twin's "illustrative" wording.
- DCI-140 may make the slack an output instead of a constant; the tick
  reads `arithmetic.slackUs`, so it follows without change.

## Status history

- 2026-12-08: Proposed (20:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing ringArcs.ts, TimeRing.tsx and its test. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
