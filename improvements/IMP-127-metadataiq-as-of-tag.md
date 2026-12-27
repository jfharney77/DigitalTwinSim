# IMP-127 DellPowerScaleMetadataIQ: tag the index with how old it is, and hold the changes it has not seen on the clusters' side

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerScaleMetadataIQ/frontend`

## Problem
The map makes one half of the bargain plain: on the question step nothing on the clusters is lit. The other half, that the answer is already old, is text only. In `e2e/artifacts/DellPowerScaleMetadataIQ/phase-query.png` the telemetry reads "index age 27 min" and "changes not yet in the index 405 K", while the Elasticsearch index is a large lit box with nothing in it but its name. `IndexPathView.tsx` receives the lit set and no trace values. `indexAgeMinutes` and `changesNotInIndexK` are on every step.

## Proposed change
Two marks, one on each side of the "Network: metadata only" strip.

- **On the index:** a line of text in the empty lower half, "as of 27 min ago". Before an index exists (`indexAgeMinutes` is null) it reads "nothing indexed yet" and the box is drawn with a dashed outline.
- **On the clusters' side, against the strip:** a stack of short flat bars, the changes that have happened since that snapshot, with the count under it, "405 K changes waiting". One bar is five minutes of `indexAgeMinutes`, up to 12; beyond that the stack shows a break mark and the count carries the rest.

The story then reads off the map. After the first build the stack is full (4,650 K, 310 minutes). When a cycle lands it drops to one bar, 4 minutes and 60 K, and never to none. It grows again through `drift`, `query` and `answer`.

## Implementation steps
1. Pass `indexAgeMinutes` and `changesNotInIndexK` as optional props; the compare and anatomy views omit them.
2. Add a pure helper for the bar count and the break mark, with tests at null, 4, 28, 310 and 332 minutes.
3. Draw the stack in the gap between the transfer column and the strip, at the middle row.
4. Use the same formatter as `IndexCounters.tsx` for the thousands.

## Acceptance criteria
- The tag and the stack's count match the telemetry on every step and in the index-lost scenarios.
- The stack is never empty once an index exists.
- No mark covers a label or an export line's arrow path.
- `scripts/smoke.sh DellPowerScaleMetadataIQ` passes.

## Risks
The three clusters share one stack because the trace gives one total. Splitting it per cluster would need a new backend field. The gap beside the strip is under 3 units wide, so the count may have to sit below the bottom row.
