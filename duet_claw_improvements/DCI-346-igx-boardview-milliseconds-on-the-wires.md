# DCI-346 Put the two ledgers on NvidiaIGX's BoardView: each frame wire and stop wire carries its stage's milliseconds (8, 3, 3, 14, 4, 14 on the way to the display; 30, 1, 1, 10 on the way to the machine), a running total waits at each OUT edge (46 ms and 42 ms), and a travel ruler beside the machine grows 2 mm per millisecond while the island waits out its window, reaching 60 mm when the window ends and 84 mm when torque is gone

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

NvidiaIGX's one idea is that the part that stops the machine is not the
part that runs the AI. `BoardView.tsx` draws that idea in space: frame
parts above, safety parts below, a boundary between them, frame wires and
stop wires in different colours. It does not draw the idea in time. The
two ledgers the trace is computed from (`frameLedger`, `stopLedger` in
`FrameResponse`) are only read by the shared TraceViz timeline under the
map, so a reader has to look away from the board to learn that the stop
path's longest stage is the island waiting out its heartbeat window.

Three additions, all inside the existing map and all read from data the
backend already sends:

1. **Milliseconds on the wires.** Each frame wire and each stop wire gets a
   small tag with the milliseconds of the ledger line whose step lights
   both its ends: capture 8, ingest 3, preprocess 3, infer 14, render 4,
   display 14 along the top; heartbeat window 30, decision 1, output 1,
   actuator 10 along the bottom. A tag is dim until its stage has run and
   bright from then on, so at any step the reader can add the bright tags
   and get the trace's `glassToGlassMs` or `stopLatencyMs`.
2. **Totals at the OUT edges.** The two existing orientation labels ("OUT
   — the display above, the machine below") gain the running totals:
   `46 ms to the display glass` and `42 ms to torque off`, each counting up
   as the cursor moves.
3. **A travel ruler beside the machine.** From the `hang` step to the
   `safe` step, a bar next to the actuator region grows by K = 2,000 mm/s
   (the twin's illustrative ISO 13855-style approach speed, 2 mm per
   millisecond of stop latency): 60 mm at the `detect` step, when the
   window runs out, 64 mm at the `stop` step, where the decision and the
   output (1 ms each, both tagged `stop` in the engine's ledger) are
   done, and 84 mm at `safe`, when torque is removed. The
   segment that belongs to the window (60 of the 84 mm) is drawn hatched,
   because that is the honest cost the README names: "an independent
   watcher detects by timeout, and cannot tell hung from slow until the
   window has passed."

On the `safety-mcu-heartbeat-lost` scenario the same three pieces read
from that trace's own ledger: the stop ledger is 30 + 10 = 40 ms, so the
ruler ends at 80 mm, and the frame tags still sum to 46 ms because the
frame in flight still reaches the display.

## Motivation

- The board shows which parts are separate but not what the separation
  costs. The README's invariant "the heartbeat window is the unique
  longest stage" is true and tested, and invisible on the map.
- `future_enhancements/assets/visual_adoption.json` marks IGX's flow
  visual "na" because "the frame path is a stage ledger in milliseconds
  ... the trace has no per-step rate for a marker speed to be read from".
  That rules out moving markers. A ledger is exactly what wire labels can
  carry without inventing a rate, so this item fills the gap the adoption
  record leaves without contradicting it.
- DCI-149 prices the window (each millisecond is 2 mm more safety
  distance). Its panel sits beside the telemetry. The ruler puts the same
  quantity next to the thing that moves, so the panel's argument is
  visible on the map before the reader opens the panel.
- No catalog item has touched `NvidiaIGX/frontend` visually; DCI-149 is
  the only IGX item.

## Current state

- `NvidiaIGX/frontend/src/components/BoardView.tsx` (443 lines on
  `add-ai-factory-twins`): builds `lines` from `anatomy.links` (`frame`,
  `monitors`, `manages`) and from each safety action's path plus the
  actuator (`stopPairs`). Frame and stop wires light when both ends are in
  `active`. Two orientation `<text>` elements at the bottom read "IN —
  camera, and the watchers below it" and "OUT — the display above, the
  machine below". No wire carries a number.
- `NvidiaIGX/backend/app/models.py`: `LedgerLine { id, label, ms, phase }`;
  `FrameResponse.frame_ledger` and `stop_ledger`; `FrameState.stage_ms`,
  `glass_to_glass_ms`, `stop_latency_ms`, `elapsed_ms`. The scenario has
  `SilentLedgerLine` and `SilentResponse` with the same two ledgers.
- `NvidiaIGX/README.md`: the frame ledger closes at 8 + 3 + 3 + 14 + 4 +
  14 = 46 ms and the stop ledger at 30 + 1 + 1 + 10 = 42 ms, with no
  tolerance; the scenario's stop ledger is 30 + 10 = 40 ms. The DCI-149
  section states K = 2,000 mm/s and "Today's 42 ms is 84 mm".
- DCI-149's `app/heartbeat.py` and `WindowPanel.tsx` are imported on the
  branch but missing from commit `15ddf9c5` (see DCI-234). This item does
  not need them: K is a constant it can read from `GET /api/heartbeat`
  when that exists and otherwise from a new `travel_mm_per_ms` field on
  `FrameResponse` (see Proposed design).

## Proposed design

**Wire-to-stage mapping (pure, frontend).** A new
`NvidiaIGX/frontend/src/ledgerWires.ts` exports
`wireStage(trace, link) -> LedgerLine | null`: the ledger line whose
phase is the first trace step at which both ends of the link are in
`activeRegions`. Frame links take lines from `frameLedger`, stop pairs
from `stopLedger`. Because the map is data, the mapping is computed, never
typed: a new region or a moved link is labelled correctly without a code
change. A link no ledger line lights (for example `monitors` and
`manages`) gets no tag.

**Tags.** A tag is a rounded rect with the number and "ms" at the wire's
midpoint, offset perpendicular to the wire by 1.2 units so it never sits
on an arrowhead. Font size follows the map's existing `hSize`. Dim
(`#8494aa`, 0.55 opacity) before its step, bright (`var(--accent)`) from
its step on. At level 1 and 2 (novice) tags show "14 ms"; at level 4 and
5 they also show the stage id on hover.

**Totals.** The OUT label becomes two lines: the existing text, then
`{glassToGlassMs} of 46 ms to the display glass · {stopLatencyMs} of 42 ms
to torque off`, both read from the current `FrameState` and the ledger
sums. Before the hang the stop half reads "not started".

**Travel ruler.** A vertical bar to the right of the actuator region, its
length in map units scaled so 84 mm (the full stop) is the actuator's
height. Its value is `stopLatencyMs × travelMmPerMs`. The window's share
(`window ms × travelMmPerMs`) is hatched with the existing error tint, the
rest solid. A caption under it: "machine still moving: 60 mm" during the
window, "stopped after 84 mm" at `safe`. `travelMmPerMs` comes from a new
`FrameResponse.travel_mm_per_ms: float = 2.0` with a docstring that it is
the README's illustrative K and that DCI-149's planner owns the real
choice; when DCI-149's endpoint lands the frontend reads K from there and
the field becomes its single source.

**Accessibility and motion.** The tags join the map's existing
`useAccessibleMap` description ("Infer, 14 milliseconds, done"). The
ruler grows only between steps; under reduced motion it jumps (the
convention DCI-115 asks for). Nothing animates while paused.

**Tour.** The signature step `safety-off-the-ai-path` already pins the
"Safe stop asserted with the AI stack hung" step; its narration gains
one leveled sentence pointing at the ruler.

## Implementation steps

1. Add `travel_mm_per_ms` to `FrameResponse` and `SilentResponse` in
   `models.py`, with `types.ts` updated by hand (camelCase key
   `travelMmPerMs`; check the alias as CLAUDE.md asks). Golden trace
   digests cover the trace, not the response wrapper; confirm with
   `tests/test_golden*` that they stay unchanged.
2. Write `src/ledgerWires.ts` with `wireStage`, `tagState(step, line)` and
   `rulerMm(state, ledger, k)`. Vitest cases: every frame link and every
   stop pair on the shipped anatomy gets exactly one ledger line; the
   tags' ms sum to 46 and 42; `rulerMm` gives 0, 60, 64, 84 on the
   steps `hang`, `detect`, `stop` and `safe` of the happy path (pin
   against the trace's `stopLatencyMs` times K, not by hand) and 80 at the
   end of the scenario. The decide and output lines share the phase
   `stop` in `engine.py`, so both of their wires brighten on that one
   step; the test pins that too.
3. Draw tags, totals and ruler in `BoardView.tsx` behind optional props
   (`frameLedger`, `stopLedger`, `trace`, `cursor`, `travelMmPerMs`), so
   the map draws exactly as today when they are absent (the tour's
   camera-box path relies on that).
4. Pass the props from `App.tsx` for both the happy path and the
   scenario.
5. Add a smoke route check that the tags render in light, dark and mobile,
   and the existing contrast check (DCI-035) passes on the tag fills.
6. One leveled sentence in `tour.py` for the signature step, at levels
   1, 3 and 5.

## Acceptance criteria

- At the `display` step the bright frame tags sum to the trace's
  `glassToGlassMs` (46) and every stop tag is dim.
- At the `safe` step the bright stop tags sum to `stopLatencyMs` (42) and
  the ruler reads 84 mm with 60 mm hatched; on the scenario the ruler
  reads 80 mm.
- `monitors` and `manages` wires carry no tag.
- With the new props absent, `BoardView` renders byte-identical SVG to
  today's (snapshot test).
- No number on the map is typed in the component: tags, totals and ruler
  come from the ledgers, the trace and `travelMmPerMs`.

## Effort estimate

M, about 4 to 5 hours. The mapping is a small graph lookup over data the
frontend already has; most of the time is placement (tags that avoid
arrowheads and the SoC outline at five label sizes), the snapshot test
that proves the default drawing is unchanged, and the scenario path.

## Risks

- Short wires (ingest, decision, output) may not have room for a tag at
  small sizes. Fallback: put the tag on a leader line, or show it only on
  hover below a width threshold; test at the mobile size.
- If the anatomy ever has a frame link lit by two stages, `wireStage`
  takes the first; the Vitest case that every link gets exactly one line
  will flag a change.
- K = 2,000 mm/s is the twin's illustration, not a requirement NVIDIA
  states for IGX; the ruler's caption must say "illustrative approach
  speed" at every level, as the tour already does for durations.
- DCI-149's missing files: if they land with K in a different place, keep
  one source (step 1's field defers to DCI-149's endpoint).

## Status history

- 2026-12-15: Proposed (catalog run, 20:00 ET slot). All figures are the
  twin's own ledgers and README constants on `add-ai-factory-twins` head
  `5f368ec`; the ruler values are those ledgers times the README's K.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
