# DCI-211 Draw the click on one clock in NvidiaReflex's ClickCounters: two lanes from 0 to 41 ms (Reflex on ends at 23.5 ms, off at 40), the 16 ms of back pressure and queue drawn as an empty gap, the three 0.5 ms overlaps hatched, and the 25 and 41 ms stage sums as ghost bars past each lane's end

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

Since DCI-020 rebuilt the Reflex trace, every stage has a start and an end
on one clock, and the twin's whole argument is that the click's latency is
an interval on that clock, not the sum of the stage times. The panel that
carries that argument, "The click's timeline" in `ClickCounters.tsx`, is a
table of text spans ("8.0 to 10.0 ms") in two columns. The reader has to
do subtraction in their head to see the two things that matter: where
Reflex off loses 16.5 ms, and why adding the stages overshoots.

This item draws the same table as a two-lane clock strip under the table:

- **One axis, 0 to 41 ms**, shared by both lanes (41 is the largest stage
  sum, so every bar fits).
- **Reflex on lane**: peripheral 0 to 1.5, sample 1.5 to 6.5, simulate
  6.5 to 8.5, submit 8.0 to 10.0, driver 9.5 to 10.5, render 10.0 to
  20.0, scanout 20.0 to 22.0, photons 22.0 to 23.5. End marker at
  **23.5 ms**.
- **Reflex off lane**: identical to 10.5 ms, then an **empty outlined gap
  from 10.5 to 26.5 ms** labelled "6 back pressure + 10 queue", render
  26.5 to 36.5, scanout to 38.5, photons to **40.0 ms**.
- **Overlaps hatched** where a bar starts before the previous one ends:
  three 0.5 ms slivers on the on lane (simulate/submit at 8.0, submit/
  driver at 9.5, driver/render at 10.0: 1.5 ms in all), two on the off
  lane (1.0 ms; the GPU waits, so it gets no head start).
- **Ghost sum bars**: a dashed bar from 0 to the stage sum (25 ms on,
  41 ms off) just under each lane, labelled "stages added", so the wrong
  answer sits beside the right one at the same scale.
- **A brace between the two end markers**: "16.5 ms saved".
- **The sleep**: a small chevron at the sample's start on the on lane,
  labelled "6 ms Reflex sleep happens before this", so the reader sees
  that the sleep moves the wait to before the input sample instead of
  after it.

Every figure above is from running the unchanged engine
(`engine.ledger("reflex")` and `engine.ledger("off")`) on
`add-ai-factory-twins` 5a22ed8.

## Motivation

The trace decision in DCI-020 was the most consequential correction the
Reflex twin has had (25 ms became 23.5 ms because stages overlap), and
the page still shows it as numbers in a table. The "deleted render queue"
is the twin's one idea, and a gap you can see beats a row that says
"16.0". The strip also makes the CPU-bound rows of the mode table honest
at a glance: on those the two lanes are identical (19 ms both), which is
NVIDIA's "most effective when GPU bottlenecked" in one picture.

## Current state

- `NvidiaReflex/frontend/src/components/ClickCounters.tsx`: the "The
  click's timeline" panel renders `lines` as a `ledger-table` with a
  `Span` cell per mode (`stageStartMs`, `stageEndMs`, `overlapMs` and the
  `cf` counterparts). Steps not yet reached are greyed.
- `NvidiaReflex/backend/app/engine.py`: `ledger(mode)` returns each
  stage's duration and `_spans`; `end_to_end`, `stage_sum`,
  `overlap_total` and `overlap_with_previous` already exist;
  `mode_rows()` gives the five settings (GPU-bound off 40 ms, driver
  Ultra Low Latency 30 ms, Reflex 23.5 ms; CPU-bound 19 ms either way).
- `PipelineView.tsx` is the block map of the pipeline and stays as it
  is. No catalog item draws the Reflex timeline (DCI-180 is the jitter
  margin model; DCI-020 rebuilt the trace).

## Proposed design

- New pure helper `frontend/src/clockStrip.ts`:
  `laneBars(lines, mode)` returns `{stage, start, end, overlapStart?}` for
  the steps reached so far; `gapBar(lines)` returns the off lane's
  back-pressure-plus-queue span; `sumGhost(state, mode)`;
  `axisMax(rows)` (the largest stage sum, 41 here).
- New component `ClickClockStrip.tsx` (SVG, about 100 × 34 units): two
  lanes, a ms axis with ticks every 5 ms, the gap, hatched overlaps
  (an SVG pattern from the shared palette), ghost bars, end markers and
  the saved brace. During playback bars appear as their step is reached,
  matching the table's greying.
- When a mode-table row is selected, the strip redraws from that row's
  ledger (needs `/api/click?setting=<id>` or the spans added to
  `ModeRow`; the second is smaller: add `spansMs` to `ModeRow`).
- The table stays; the strip goes under it, so screen readers keep the
  text. The SVG gets a title and description listing the two end times.

## Implementation steps

1. Add `spans_ms` to `ModeRow` in `models.py` and `mode_rows()` (backend
   only gains a field; the trace and golden digest are unchanged; add the
   field to `types.ts` by hand, checking the camelCase key).
2. Write `clockStrip.ts` with Vitest cases: on lane ends at 23.5, off at
   40.0; overlaps 1.5 and 1.0; gap 10.5 to 26.5; ghosts 25 and 41; both
   CPU-bound lanes identical at 19.
3. Write `ClickClockStrip.tsx` and mount it in `ClickCounters.tsx` under
   the table.
4. Check contrast of the hatch on both lane colours with the twin-ui
   palette.

## Acceptance criteria

- The strip's end markers read 23.5 and 40.0 ms on the default trace, and
  the brace reads 16.5 ms.
- Hatched overlap total equals `overlapMs` from the engine on every row
  (1.5 on, 1.0 off).
- The ghost bars end at `stageSumMs` (25 and 41).
- Selecting a CPU-bound row draws two identical lanes ending at 19 ms.
- The trace, golden digests and the table's text are unchanged.

## Effort estimate with reasoning

M: one small backend field, one pure helper with tests, one SVG
component. About 4 to 5 hours, mostly layout of 0.5 ms slivers so they
stay visible at a 41 ms scale (at 100 units wide a 0.5 ms sliver is 1.2
units; the hatch needs a minimum drawn width with a true-width outline).

## Risks

- Every stage time and overlap amount is the twin's illustrative figure
  (NVIDIA says stages overlap, not by how much). The strip carries the
  same note as the table.
- Small slivers can read as rendering glitches; label the hatch once in a
  legend rather than on each sliver.

## Status history

- 2026-12-11: Proposed (08:00 ET slot). `ClickCounters.tsx`,
  `PipelineView.tsx`, `engine.py` and the README read on
  `add-ai-factory-twins` 5a22ed8; every figure from running the unchanged
  engine. First visual catalog item for NvidiaReflex.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
