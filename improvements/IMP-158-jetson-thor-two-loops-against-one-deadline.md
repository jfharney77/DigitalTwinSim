# IMP-158 NvidiaJetsonAGXThor: run both loops along one 50 ms ruler, so the offloaded one is seen to cross the deadline

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaJetsonAGXThor/frontend`

## Problem
The twin is a time ledger: 46.9 ms of work fits a 50 ms period on the robot, and the same cycle sent to a faster remote GPU takes 65.7. In `e2e/artifacts/NvidiaJetsonAGXThor/step-6.png` the map shows which parts work and no time at all. The two totals are thin bars in the telemetry panel (`LoopCounters.tsx`), separated by several rows of text. Both are cut off at 100% by `Math.min(100, ...)`, so the offloaded loop's 15.7 ms overrun looks like a bar that is just full.

The map also has a plain defect. "EDGE OF THE ROBOT" is drawn centred on the dashed boundary line (`BoardView.tsx`, text at `x = boundary + MARGIN`), so the line runs through the letters and it cannot be read.

## Proposed change
Under the map, draw a strip with a ruler from 0 to 70 ms and a heavy line at 50 marked "next tick". Two lanes sit on it. The upper lane is the robot's own loop, one block per stage as wide as `durationUs`. The lower is the offloaded loop from `cfDurationUs`.

Stages appear as the cursor reaches them. The remote lane's network time is not split out in the trace, so stages where `cfNetworkHops` rises get a small radio mark rather than an invented width. The unused 3.1 ms on the robot is an open gap labelled "slack". Anything past the line is hatched and labelled "15.7 ms late".

Shift the boundary label to the right of its line.

## Implementation steps
1. Add a helper from trace and cursor to blocks for both lanes, using successive cumulative values.
2. Size the ruler from the trace, so the overrun scenario reaches 100 ms and shows two tick lines.
3. Add the strip as a component under `BoardView` on the loop page, and remove the two clipped bars.
4. Offset the boundary label by about 1.2 units and check it clears the radio block.

## Acceptance criteria
- Block ends equal `cumulativeUs` and `cfCumulativeUs` at each step.
- The hatched length equals `cfOverrunUs` at the actuate step.
- The robot lane does not cross the line in the default scenario and does in the overrun one.
- The boundary label has no line through it; smoke passes.

## Risks
The remote GPU's speed and the network's delay are estimates and the strip must say so. The final slack step sets `cfDurationUs` to 0, so the lower lane must not shrink or blank there. At phone width the 0.5 and 1 ms stages are hairlines without labels.
