# IMP-181 Trace charts (twin-ui): print each scale and put compared fields on one scale, so 18,519 A no longer looks like 1,250 A

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/charts, twinkit/viz.py, the backend/app/viz.py of twins with two-field line charts

## Problem
`TraceCharts` gives every field its own sparkline stretched from that field's own minimum to its own maximum (`resolveCharts` and `yPercent` in `chartLogic.ts`), and prints neither end. Two things go wrong.

- Fields declared together to be compared come out identical. In `e2e/artifacts/NvidiaKyber800VDC/viz.png` "busbar current at 800 V" (1,250 A) and "busbar current at 54 V" (18,518.5 A) are the same curve at the same height, although the ratio between them is what the twin teaches. Both fields are in one `ChartSpec` in `NvidiaKyber800VDC/backend/app/viz.py`.
- The grey line under each plot reads as zero and is not. In `e2e/artifacts/DellVxRail/scenario-two-node-node-lost.png` "votes reachable" runs along the bottom at its lowest value, 1 of 3, exactly where "virtual machines running" sits at 0.

A text scan of `*/backend/app/viz.py` found 68 line charts declaring two or more fields, many of them a value and its limit.

## Proposed change
- Each plot prints its low and high value in small muted text at the left end, on the lines they belong to.
- The baseline is solid only when it is zero. When the scale starts above zero the bottom edge is dashed and labelled with its value.
- A new optional `sharedScale` on `ChartSpec` puts all its fields in one plot on one scale starting at zero: the first field solid, the others dashed with different dash lengths, each named at its right end. A limit then appears as a line the value approaches.
- Constant fields inside a shared plot are drawn as level lines instead of dropping into the "same on every step" sentence, because a limit usually is constant.

Nothing animates; colours stay on the `--viz-*` tokens.

## Implementation steps
1. Add the range labels and baseline rule to `Sparkline`.
2. Add `shared_scale: bool = False` to `ChartSpec` in `twinkit/viz.py` and a `multi` chart kind to `chartLogic.ts`, with unit tests.
3. Turn it on for Kyber, VxRail votes, XR5610 (`ambientC`, `ceilingC`, `otherCeilingC`), Dell27Plus4K (`gbpsNeeded`, `linkGbps`) and R360 first.
4. Review the remaining two-field charts one by one; leave unlike quantities apart.
5. Accept the changed golden digests with the reason.

## Acceptance criteria
- On Kyber's last step the 800 V line sits at about 7% of the height of the 54 V line.
- Every line chart shows two scale values, and no chart has a solid baseline at a non-zero value.
- A spec without `sharedScale` draws the same path as before.

## Risks
The new field changes the served `viz` object, so golden digests change for each twin that opts in. On a shared scale a small series can flatten to nothing; keep those separate. I checked the rendering on three twins and did not read all 68 specs.
