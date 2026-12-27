# DCI-280 Draw the seed and the nightly slug on DellPowerScaleAzure's HybridView: the WAN link as a 10 Gb/s pipe filled to the 8 Gb/s replication gets (2 Gb/s hatched as left to everything else), a 108 TB gauge on the Azure namespace that fills to 50 % at hour 15 and 100 % at hour 30, the nightly 2.16 TB drawn as a 36-minute slug on a 24-hour ring, and a lock on the Azure copy while it is read-only

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

The PowerScale-for-Azure twin's lesson is time: the first full copy of
108 TB over an 8 Gb/s share of a 10 Gb/s circuit takes 30 hours, and
after that a night's 2 % change crosses in 36 minutes. The trace carries
every number (`replicatedPercent`, `transferredTb`, `linkGbps`,
`transferMinutes`, `targetWritable`, `elapsedMinutes`), and
`ExtendCounters` prints them, but `HybridView` only draws a dashed line
while replication runs. The 30 hours and the 36 minutes look the same on
the map.

This item draws four things in the map:

1. **The pipe.** The `link` region becomes a pipe whose full width is
   10 Gb/s. While data moves, its fill is 8 Gb/s; the remaining 2 Gb/s
   is hatched and labelled "left for everything else".
2. **The seed gauge.** Beside the Azure `namespace` region, a vertical
   gauge marked at 108 TB fills with `transferredTb`: 54 TB (50 %) at
   step 5, minute 975, and 108 TB (100 %) at step 6, minute 1,875. Its
   caption reads hours since pairing ("15 h", "30 h").
3. **The nightly slug.** From step 7, a small 24-hour ring next to the
   pipe shows the night's transfer as a 36-minute arc (2.5 % of the
   ring) with "2.16 TB" beside it. The 30-hour seed is drawn once on the
   same ring as one full lap and a quarter, hatched, so the two read at
   the same scale.
4. **The lock.** While `targetWritable` is false the Azure namespace
   carries a small lock glyph and the caption "read-only copy".

## Motivation

- The twin's headline is "plan the first copy in days, the rest in
  minutes". Drawn on one ring, the 1,800 minutes and the 36 minutes need
  no arithmetic.
- The 2 Gb/s of headroom is a decision a reader can change in their own
  deployment (how much of the circuit replication may take); the
  hatching makes it a visible choice rather than a missing 20 %.
- No catalog item draws on `HybridView`; DCI-189 covers how often SyncIQ
  can run (an Intelligence item), not this view.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`), engine run unchanged:

- `DellPowerScaleAzure/frontend/src/components/HybridView.tsx` (276
  lines): data-driven map; derives namespace bands, dashed outlines for
  rented kinds, and, while `replicating`, a dashed flow line through the
  `replication` and `link` regions. Props: `anatomy`, `active`,
  `selected`, `replicating`, `overlay`, tour camera.
- `DellPowerScaleAzure/frontend/src/components/ExtendCounters.tsx`
  prints replicated %, transferred TB, "8 Gb/s for N min" and the
  arithmetic "(8 Gb/s of a 10 Gb/s circuit, so 108 TB takes 30 h)".
- `backend/app/engine.py`: `DATASET_TB = 108.0`, `DAILY_CHANGE_PERCENT =
  2.0`, `LINK_GBPS = 10.0`, `EFFECTIVE_GBPS = 8.0`, full sync 1,800
  minutes, incremental 36 minutes.
- The trace:

| Step | Phase | Minute | Replicated | Transferred TB | Link Gb/s | Transfer min |
|---|---|---|---|---|---|---|
| 4 | pair | 75 | 0 % | 0 | 0 | 0 |
| 5 | replicate | 975 | 50 % | 54.0 | 8 | 900 |
| 6 | replicate | 1,875 | 100 % | 108.0 | 8 | 900 |
| 7 | incremental | 3,315 | 100 % | 110.16 | 8 | 36 |
| 8 | attach | 3,330 | 100 % | 110.16 | 0 | 0 |
| 9 | steady | 4,755 | 100 % | 112.32 | 8 | 36 |

  `targetWritable` is false at every step.

## Proposed design

### Data

No engine change. The response already carries the arithmetic block
(`datasetTb`, `linkGbps`, `effectiveGbps`, `fullSyncHours`) that
`ExtendCounters` uses. A pure helper
`DellPowerScaleAzure/frontend/src/replicationGlyphs.ts`:

```ts
export function pipeFill(s: ExtendState, a: Arithmetic): { usedFrac: number; spareFrac: number }   // 0.8 / 0.2 while linkGbps > 0, else 0 / 0
export function seedFill(s: ExtendState, a: Arithmetic): { frac: number; hours: number }           // min(1, (transferredTb) / datasetTb), hours since pair step
export function ringArcs(s: ExtendState, a: Arithmetic): { seedTurns: number; slugFrac: number }   // 1800 / 1440 = 1.25 turns; 36 / 1440 = 0.025
```

`seedFill` caps at 1 so the incremental TB after step 6 (110.16 and
112.32) does not overfill the gauge; the overflow is shown as a small
"+2.16 TB a night" tick above it.

### Drawing

- Pipe: two parallel strokes along the `link` region's long axis, fill
  rect at `usedFrac`, hatch pattern for `spareFrac`, label "8 of 10
  Gb/s".
- Gauge: a 2-unit-wide bar right of the Azure namespace, a tick at
  54 TB and the 108 TB top line, caption from `seedFill.hours`.
- Ring: a 6-unit circle near the pipe with a hatched spiral for the seed
  (1.25 turns, drawn as one full lap plus a quarter arc offset inward)
  and a solid 9° arc for the slug.
- Lock: a 1.2-unit glyph at the namespace's top-right corner while
  `targetWritable` is false.
- Colours from the shared palette by kind (`replication`, `link`,
  `namespace`); reduced motion: no animation, values only.

## Implementation steps

1. Write `replicationGlyphs.ts` with Vitest cases pinned to the trace:
   step 5 gives seed 0.5 and 15 h; step 6 gives 1.0 and 30 h; step 7
   gives slug 0.025; step 8 gives pipe 0 / 0; seed turns 1.25.
2. Pass the current state and the arithmetic block into `HybridView`
   from `App.tsx`.
3. Draw the pipe and gauge; then the ring and the lock.
4. Add tooltips: "30 h at 8 Gb/s" on the hatched spiral, "36 min" on the
   slug.

## Acceptance criteria

- At step 5 the gauge is half full and reads 15 h; at step 6 full and
  30 h; from step 7 the ring shows the 36-minute arc against the
  1.25-turn seed.
- The pipe shows 8 of 10 Gb/s filled at steps 5, 6, 7 and 9 and is empty
  at step 8.
- The lock shows at every step while `targetWritable` is false.
- No engine, model or golden change; the helper's tests pass; the
  frontend builds; the three zero counters (`formatConversions`,
  `applicationChanges`, `dellHardwareInAzure`) are untouched.

## Effort estimate with reasoning

M (about 4 hours): one helper with five pinned cases, two props, and
four small SVG layers in an existing view.

## Risks

- The `link` region may be short on the default layout; the pipe falls
  back to a callout if it is under 6 units long.
- A spiral can read as decoration; the tooltip and the "1.25 days" label
  carry the meaning.

## Status history

- 2026-12-13: Proposed (12:00 ET slot). `HybridView.tsx`,
  `ExtendCounters.tsx` and `engine.py` read on `5f368ec`; every number
  from running the unchanged engine.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
