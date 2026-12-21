# IMP-161 PhysicsData: stop painting a perfect anomaly detector red, and show what it caught and missed

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `PhysicsData/frontend/src/components/DataView.tsx`, its tests

## Problem
`DataView.tsx` fills every block with `loadColor(state.regionLoad[r.id])`, a ramp from blue "idle" to red "saturated". Three blocks do not carry a load. In `backend/app/engine.py` (around line 416) `detector` is the detector's recall, so a detector that has found every real fault is 100 and solid red. `e2e/artifacts/PhysicsData/root.png` shows exactly that: a red "Anomaly detector, 100%". When there is no active fault the engine also sets recall to 100, so an idle detector is red too. `analytics` is the share of the wanted scan rate that was achieved, where 100 is the goal, and it turns red when the goal is met. A reader who learned the legend from the pipeline row reads both blocks backwards.

## Proposed change
Keep the ramp for blocks that really are loads. Give `detector` and `analytics` the neutral panel fill and draw what they measure.

The detector gets a row of small marks from the trace: filled circles for `truePositivesCum`, hollow triangles for `falsePositivesCum`, and the words "recall 100%, precision 50%" from `recallPct` and `precisionPct`. Above about twelve marks a row becomes a mark and a count. Analytics gets a level line with the goal at its right end. The legend adds one line: "grey blocks are scored, not loaded".

## Implementation steps
1. Add a pure `blockRole(id)` helper that returns `load` or `score`, next to `loadColor`.
2. In `DataView.tsx`, use the neutral fill and the new glyphs for `score` blocks.
3. Extend the legend text and each block's accessible description with the same numbers.
4. Add unit tests for the mark layout, including zero marks and more than twelve.

## Acceptance criteria
- No score block is filled from `loadColor` at any value.
- In the `tune-the-detector` scenario the drawn counts equal `truePositivesCum` and `falsePositivesCum` at every tick sampled.
- True and false marks differ in shape, not only colour.
- Every other block has the same fill as before.
- `scripts/test_frontends.sh` and `scripts/smoke.sh PhysicsData` pass; no golden changes.

## Risks
`fleet`, `console` and `forecast` also carry derived scores (risk and error), but high is bad there, so red is right and they stay. The counts are cumulative alarms, not distinct faults; label them that way. I did not check how many alarms the noisiest preset produces.
