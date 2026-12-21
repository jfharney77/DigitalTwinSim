# IMP-164 PhysicsDataDomain: replace two blocks that read 100% every day with the numbers they really have

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `PhysicsDataDomain/frontend/src/components/PipelineView.tsx`, its tests

## Problem
`PipelineView.tsx` fills each block with `loadColor(state.regionLoad[id])` and prints the value as a percentage. In `backend/app/engine.py` (line 602) `streams` and `chunker` are the constant `1.0` on every day after day 0. In `e2e/artifacts/PhysicsDataDomain/root.png` the two brightest, hottest blocks on the map are therefore "Backup streams 100%" and "Variable-length chunker 100%", on a quiet day, on a fast day and during an attack alike. The index, the store and the DD Boost block, which do change, sit dark beside them. The eye goes to the two blocks that carry no information.

The trace does have something to say about both. `streamEntropyPct` is how random the incoming bytes are, and `entropyAlarm` and `hostEncrypted` mark the day they stop compressing.

## Proposed change
Take the two constants off the colour ramp. Backup streams shows tonight's size, from `todaysLogicalTb`, and a short texture strip whose grain follows `streamEntropyPct`: long repeated runs when entropy is low, even noise when it is high. A notched outline marks `entropyAlarm`.

The chunker shows how much of the stream matched nothing already stored, as "0.42 of 10 TB new", from `todaysUniqueLogicalTb` and `todaysLogicalTb`. The index, store and cleaner keep their fills, which then become the only warm colours on the map.

## Implementation steps
1. Add a pure `entropyTexture(pct, width)` helper with a fixed pattern, so a day always draws the same strip.
2. Override fill and caption for `streams` and `chunker` in `PipelineView.tsx`.
3. Put the same figures into the two accessible descriptions.
4. Add unit tests at 0, 50 and 100% entropy and for a day with no backup.

## Acceptance criteria
- Neither block reads "100%" on any day.
- The two figures equal the trace fields on every sampled day.
- In a ransomware scenario the strip changes on the same day `entropyAlarm` first turns true.
- The DCI-051 byte bands have unchanged coordinates.
- `scripts/smoke.sh PhysicsDataDomain` passes; no golden changes.

## Risks
The texture is an illustration of one number, not a picture of real data, and its title should say so. Leave `region_load` in the engine alone: backend tests pin its keys and range.
