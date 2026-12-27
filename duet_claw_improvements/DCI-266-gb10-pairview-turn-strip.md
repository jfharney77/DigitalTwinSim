# DCI-266 Draw the boxes taking turns under DellProMaxGB10's PairView: a turn strip on the decode steps where unit A's 36.6 ms bar, a 0.5 ms cable tick, unit B's 36.6 ms bar and the return tick tile one 74.3 ms token, so each box sits idle 50.7 % of every token, beside two memory bars that show the 71 and 70 GB halves inside 120 GB each

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

The twin's README says the honest cost in words: "the two halves run in
turn, so a second box adds capacity and no speed for a single stream",
and "each token pays two crossings, a small fixed cost (about 1 ms of
74)". The trace page never draws it. `PairView` lights regions and, from
`App.tsx`, marks the cable with `traffic = "tokens"` while decoding, but
both units light together, which reads as both boxes working at once.

This item adds a **turn strip** under the map on the `decode` and
`steady` steps, drawn to scale from the engine's own constants:

| Segment | Formula | Time |
|---|---|---|
| Unit A reads its 6 GB | 6 / (273 × 0.6) s | 36.63 ms |
| Crossing A → B | `CROSSING_OVERHEAD_S` (wire time ≈ 0) | 0.50 ms |
| Unit B reads its 6 GB | 6 / 163.8 s | 36.63 ms |
| Crossing B → A | 0.50 ms | 0.50 ms |
| One token | sum | **74.26 ms ⇒ 13.5 tokens/s** |

Each unit is busy 36.63 of 74.26 ms, so **each box idles 50.7 %** of
every token; the cable's two ticks are **1.35 %** of the strip, which is
the README's "about 1 ms of 74" drawn instead of said. A thin ghost row
above the strip shows the one-box run of the 60 GB model on the `single`
step for comparison (3 GB at 163.8 GB/s = 18.32 ms, 54.6 tokens/s), so
the reader sees that the pair's token is four times the single box's and
why: twice the bytes, read in turn.

Beside the strip, **two memory bars**, one per unit, show 128 GB with
the twin's 8 GB reserve hatched, the weights half filled (71 GB on A,
70 GB on B) and the free room left (49 and 50 GB). On the `refused`
step the same bars show 141 GB not fitting under one unit's 120 GB, so
the bars carry the refusal and the strip carries the price.

## Motivation

- The twin's lesson is "two boxes on one cable become one node, slower
  per token". The map shows the node; nothing on screen shows the
  slower. A strip makes the 50 % idle visible at a glance.
- It sets up DCI-145 (In progress, tensor or layer split) without
  depending on it: once `split.py` lands, a second strip row can draw the
  tensor split's overlapped reads and its 188 crossings at the same
  scale, which is the clearest way to show why per-crossing latency
  decides that item.
- The GB10 twin has no visual item in the catalog.

## Current state

- `DellProMaxGB10/frontend/src/components/PairView.tsx`: data-driven
  block map with `active`, `traffic: "none" | "tokens" | "weights"`,
  camera and region-look props; no time axis.
- `DellProMaxGB10/frontend/src/App.tsx` (about line 68) derives
  `traffic` from `cableKbPerToken`; the trace page draws `PairView`
  twice (about lines 287 and 339) and `SplitChoice` below.
- `DellProMaxGB10/backend/app/engine.py`: `UNIT_MEMORY_GB = 128`,
  `MEMORY_BW_GBPS = 273`, `ACHIEVED_FRACTION = 0.6`,
  `RESERVE_GB_PER_UNIT = 8`, `CROSSING_OVERHEAD_S = 0.0005`,
  `CROSSINGS_PER_TOKEN = 2`, `BIG_FIRST_GB = 71`, `BIG_SECOND_GB = 70`,
  `BIG_READ_GB = [6.0, 6.0]`, `SMALL_READ_GB = [3.0]`,
  `seconds_per_token()`, `PAIR_TPS`, `SINGLE_TPS`.
- The `PairState` fields already carry `weights_first_gb`,
  `weights_second_gb`, `memory_pool_gb` and `tokens_per_second`.

## Proposed design

- Backend (pure, no trace change): add `token_segments(read_gb_per_unit,
  crossings)` to `engine.py` returning an ordered list of
  `{who: "a" | "b" | "cable", ms}`; `seconds_per_token()` becomes the sum
  of it, so the strip and the counter cannot disagree. Expose it on the
  pair response as `tokenSegments` for the `single` and pair cases (not
  per step, so the golden trace is unchanged).
- Frontend: `src/turnStrip.ts` lays segments onto a width (pure, with
  Vitest cases); `components/TurnStrip.tsx` draws the strip and the ghost
  row in the twin's palette (unit colours from `kindStyles`, cable in the
  `cable` kind colour), with a magnifier callout on the cable tick because
  0.5 ms is 0.7 % of the strip at true scale. `components/MemoryBars.tsx`
  draws the two bars with the reserve hatched.
- `App.tsx`: render the strip under the first `PairView` on `decode`,
  `steady` (pair row) and `single` (ghost row lit), and the bars on
  `fits`, `refused`, `cable`, `split`; nothing on other steps.
- Accessibility: the strip has a text equivalent ("Unit A 36.6 ms, cable
  0.5 ms, unit B 36.6 ms, cable 0.5 ms; each unit idle 51 %").

## Implementation steps

1. Add `token_segments()` and make `seconds_per_token()` sum it; tests
   pin 36.63, 0.50, 36.63, 0.50 and the 74.26 ms total, and that
   `PAIR_TPS` and `SINGLE_TPS` are unchanged.
2. Add `tokenSegments` to the response and to `types.ts` (check the
   camelCase key by hand).
3. Write `turnStrip.ts` with Vitest cases: segments tile the width
   exactly; idle fraction per unit 0.507; cable share 0.0135; the ghost
   row is 18.32 / 74.26 of the pair row's width.
4. Write `TurnStrip.tsx` and `MemoryBars.tsx`; wire them in `App.tsx`.
5. Check the golden trace digest is byte-identical.

## Acceptance criteria

- On `decode` and `steady` the strip shows four segments whose widths are
  proportional to 36.63 : 0.50 : 36.63 : 0.50, with the cable ticks
  called out.
- The strip's label reads 13.5 tokens/s, equal to the counter.
- The memory bars show 71 + 49 free on A and 70 + 50 free on B under an
  8 GB hatched reserve; on `refused` a single 141 GB bar overflows 120.
- Changing `CROSSING_OVERHEAD_S` or `ACHIEVED_FRACTION` in a test changes
  the strip and the counter together.
- The trace's golden digest is unchanged.

## Effort estimate with reasoning

M (about 4 to 5 hours): one small pure helper in the engine, two small
SVG components and a layout helper with tests. No new physics; the
numbers already exist and only need to be laid out.

## Risks

- At true scale the cable is a hairline; the magnifier must not suggest
  the cable is slow. The label says "0.5 ms each, 1.3 % of the token".
- The 60 % achieved-bandwidth fraction and the 0.5 ms crossing are the
  twin's estimates; the strip inherits them and should say so in its
  caption.
- Two strips (single and pair) can be misread as two streams; the ghost
  row is drawn faint and labelled "one box, the 60 GB model".

## Status history

- 2026-12-13: Proposed (04:00 ET slot). Constants read from
  `DellProMaxGB10/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`); segment times from a scratch calculation of the twin's own
  formula.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
