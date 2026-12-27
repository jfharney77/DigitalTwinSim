# DCI-081 Draw the pipeline's constraint on PhysicsData's DataView: pipes as wide as each stage's rate, the pile in front of the limiter, and the hours of staleness it holds

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsData's whole first half is theory of constraints: throughput is the
slowest stage's rate, data piles up in front of the stage that binds, and
fixing that stage moves the constraint instead of removing it. The engine
already emits every number that story needs (`stageRatesTbh`,
`stageBacklogsTb`, `bottleneck`, `limiter`, `throughputTbh`,
`freshnessLagH`), but `DataView` paints the five top blocks by one load
percentage and draws a single flow line across the top. You cannot see
where the pile is, how big it is, or that the slowest stage and the stage
that limits are sometimes different stages.

This item redraws the top row of `DataView` as a pipe: each stage's
connector is as thick as its rate, the backlog is a stack in front of the
stage that holds it, the limiter wears a crown, and a stage that is the
slowest but not binding gets a dotted outline with "slowest, not binding".
A single caption under the pipe reads the freshness lag as hours of data
waiting, from Little's law, with the numbers in it.

## Motivation

- The `find-the-bottleneck` guided scenario's narration asks the reader to
  watch the pile move: "The pile rushes downstream and the next stage,
  index, becomes the slow one". Today the map shows a colour change, not a
  pile, so the sentence has nothing on screen to point at.
- The end state of that scenario is the subtle part: `bottleneck` stays
  `index` (still the slowest stage at 15 TB/h) while `limiter` becomes
  `arrival` and no stage is saturated. The narration explains it in words;
  the map cannot show it because it has no notion of "slowest" apart from
  load colour.
- The `littles-law` explain entry gives `lag = backlog ÷ throughput`; the
  map is the natural place to show the two terms side by side.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsData/frontend/src/components/DataView.tsx` (190 lines) paints
  each `MapRegion` with `loadColor(state.regionLoad[id])` on a six-stop
  ramp, writes the label (with " — SATURATED" past 100 %), prints the load
  percentage on wide blocks, and draws one animated `flowline` at
  `y = 11.5` whose dash speed follows `throughputTbh`. It already uses
  `inkFor()` for label contrast (DCI-035).
- `PhysicsData/backend/app/anatomy.py` lays the pipeline out as six blocks
  in one row, 14 units wide and 16 high, at x = 2, 18, 34, 50, 66 and 82:
  `sources`, `ingest`, `process`, `index`, `serve`, `gpus`, with 2-unit
  gaps between them.
- `PhysicsData/backend/app/engine.py` lines 141 to 158 compute the stages
  in order: each stage passes `min(flow + backlog, rate)`, keeps the rest
  as backlog, and sets `limiter` to the last stage whose demand met its
  capacity (or `"arrival"`). `bottleneck = min(STAGES, key=rate)`.
  `freshness = total_backlog / throughput`.
- `PhysicsData/frontend/src/types.ts` already carries all of these fields
  on `SimState`; no wire change is needed.

### What the engine says on `find-the-bottleneck`

Run on `add-ai-factory-twins` at `8a5be8a` while writing this spec
(PIPELINE_CPU, arrival 8 TB/h, GPU demand 16 TB/h, GPU processing at
t = 120 h):

| t (h) | Rates ingest / process / index / serve (TB/h) | Backlog (TB) | Bottleneck | Limiter | Throughput (TB/h) | Lag (h) | GPU idle |
|---|---|---|---|---|---|---|---|
| 60 | 20 / 6 / 15 / 30 | process 122 | process | process | 6 | 20.3 | 31.2 % |
| 119 | 20 / 6 / 15 / 30 | process 240 | process | process | 6 | 40.0 | 31.2 % |
| 120 | 20 / 36 / 15 / 30 | process 212, index 21 | index | index | 15 | 15.5 | 0.0 % |
| 130 | 20 / 36 / 15 / 30 | index 163 | index | index | 15 | 10.9 | 0.0 % |
| 150 | 20 / 36 / 15 / 30 | index 23 | index | index | 15 | 1.5 | 0.0 % |
| 155 | 20 / 36 / 15 / 30 | none | index | arrival | 8 | 0.0 | 18.8 % |

Those six frames are the acceptance fixture.

## Proposed design

All changes are in the frontend; the engine and wire stay as they are.

### 1. Pipes sized by rate

Between each pair of adjacent pipeline blocks (`sources → ingest → process
→ index → serve → gpus`), draw a horizontal connector in the 2-unit gap,
centred on the blocks' mid-height. Its thickness is

```
thick(rate) = 1.0 + 9.0 × rate / maxRate        (units, maxRate = max over the trace)
```

where the connector leaving stage *s* uses `stageRatesTbh[s]` and the one
leaving `sources` uses the arrival rate (the workload's `rawArrivalTbh`, or
`throughputTbh` when the pipe is empty and nothing is limiting). Using the
trace's maximum, not the frame's, keeps the widths still while the cursor
moves, so a width change means a rate change. A thin inner line in the
flow green shows the actual throughput on every connector downstream of
the limiter (`throughputTbh`, same scale): the gap between the outer pipe
and the inner flow is capacity that is not being used.

### 2. The pile in front of its stage

For each stage with `stageBacklogsTb[s] > 0`, draw a stack of rounded
"blocks" against the stage's left edge, inside the gap and spilling into
the lower part of the upstream block if needed (a translucent overlay, so
the upstream label stays readable). Height follows

```
pileH(tb) = min(14, 14 × sqrt(tb / pileRef))     pileRef = max backlog over the trace
```

The square root keeps a 21 TB pile visible next to a 240 TB one. The pile
carries its number ("240 TB") in `inkFor()` ink. When two piles exist at
once (t = 120 h: 212 TB in front of process and 21 TB in front of index)
both are drawn, and the animation of the moving cursor shows the first
draining into the second.

### 3. Crown for the limiter, dotted outline for the slowest

- The block named by `limiter` gets a small crown glyph above its top edge
  and the caption "sets the pace". When `limiter === "arrival"`, the crown
  sits on `sources` with "arrivals set the pace".
- When `bottleneck !== limiter`, the `bottleneck` block gets a dotted outline
  and the caption "slowest, not binding" under it. At t = 155 h on the
  fixture: crown on Raw sources, dotted outline on Index / embed.

### 4. Little's law caption

Under the pipe row, one line in the legend's style:

```
{totalBacklog} TB waiting ÷ {throughput} TB/h = {lag} h stale
```

for example "240 TB waiting ÷ 6 TB/h = 40.0 h stale". When the backlog is
zero it reads "nothing waiting: data is {0} h stale". The three numbers
are read from the frame, never recomputed, and the test checks that
`round(total / throughput, 1) === freshnessLagH` on every fixture frame,
so the caption cannot drift from the engine.

### 5. What stays

Load colour on each block stays (it is still the right encoding for the
lower half of the map: KV cache, analytics, fleet, detector, forecast,
console). The existing top `flowline` is removed for the pipeline row
because the pipes replace it; reduced-motion keeps every new element
static.

### Layout helper

A pure helper in `PhysicsData/frontend/src/pipeLayout.ts`:

```ts
export interface PipeGeom {
  connectors: { from: string; to: string; x: number; y: number; w: number; thick: number; flowThick: number }[];
  piles: { stage: string; x: number; y: number; h: number; tb: number }[];
  crown: { regionId: string; caption: string };
  slowest?: { regionId: string; caption: string };
  caption: string;
}
export function pipeLayout(map: DataMap, state: SimState, scale: { maxRate: number; pileRef: number }): PipeGeom;
```

`DataView` draws only what the helper returns, so the geometry is tested
without a DOM.

## Implementation steps

1. Write `pipeLayout.ts` with `maxRate` and `pileRef` taken from the whole
   trace in `App.tsx` (one `useMemo`) and passed to `DataView`.
2. Vitest cases in `pipeLayout.test.ts`, using the six frames above as JSON
   fixtures cut from a real `/api/simulate` response of
   `find-the-bottleneck` (saved under `frontend/src/__fixtures__/`):
   - t = 119: one pile, in front of `process`, 240 TB; crown on `process`;
     no dotted outline; caption "240 TB waiting ÷ 6 TB/h = 40.0 h stale".
   - t = 120: two piles (process 212, index 21); crown on `index`.
   - t = 155: no pile; crown on `sources` with "arrivals set the pace";
     dotted outline on `index` with "slowest, not binding".
   - Every frame: connector thicknesses are monotone in rate and the
     caption's quotient equals `freshnessLagH`.
3. Draw the connectors, piles, crown, outline and caption in `DataView`,
   remove the pipeline `flowline`, and keep labels in `inkFor()` ink.
4. Add the new elements to `e2e/svg_contrast.json` (DCI-035's list) so the
   pile labels are checked against their fill.
5. Update the `find-the-bottleneck` narration only if a sentence now
   contradicts the drawing (it should not), and add one line to
   `PhysicsData/README.md` naming the drawing.

## Acceptance criteria

- On `find-the-bottleneck`, moving the cursor from t = 119 to t = 155 shows
  the pile in front of Process / clean, then in front of Index / embed, then
  none, with the numbers in the table above.
- At t = 155 the crown is on Raw sources and Index / embed is dotted with
  "slowest, not binding".
- The caption's three numbers match the frame's `stageBacklogsTb` total,
  `throughputTbh` and `freshnessLagH` on every frame (Vitest).
- Connector widths do not change between frames unless a stage rate
  changes.
- `npm run build` passes, the golden digests (DCI-025) are unchanged (no
  engine change), and the contrast check passes on the new labels.

## Effort estimate with reasoning

M, about 4 to 5 hours: one pure helper with four Vitest cases (1.5 h), the
SVG drawing in an existing component with an existing layout (2 h),
fixture capture, contrast list and a browser check (1 h). No backend work.

## Risks

- The 2-unit gaps are narrow; a 240 TB pile spills over the upstream block.
  The overlay is translucent and the label moves to the block's bottom line
  when they collide. If it still reads badly, widen the gaps in
  `anatomy.py` by shrinking each block from 14 to 13 units (a data change
  that the golden digests do not cover, since layout is not in the trace).
- Two encodings of "busy" (load colour and the crown) could disagree for a
  frame: a stage can show red load (its input exceeded its rate) while the
  crown sits downstream. That is the engine's truth, and the caption under
  the crown explains it; the spec does not hide one to agree with the other.
- Scenarios with no pipeline activity (the console presets) draw no pipe
  at all, so the helper must return an empty geometry, not zero-width pipes.

## Status history

- 2026-12-06: Proposed. `DataView.tsx`, `types.ts`, `anatomy.py`,
  `engine.py` and `presets.py` read on `add-ai-factory-twins` at
  `8a5be8a`; the table comes from running `simulate()` on the
  `find-the-bottleneck` scenario on that branch while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/pipeLayout.ts and its test. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
