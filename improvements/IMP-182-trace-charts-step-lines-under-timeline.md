# IMP-182 Trace charts (twin-ui): draw steps as steps, lined up under the timeline, so the NVLink domain jumps to 72 instead of climbing

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/charts, packages/twin-ui/src/components/timelineScale.ts

## Problem
`linePath` in `chartLogic.ts` joins one point per trace step with straight lines. A trace is a list of states, so the slope between two points is invented. On `DellPowerEdgeXE9712` it contradicts the lesson: `e2e/artifacts/DellPowerEdgeXE9712/viz.png` draws "GPUs in the NVLink domain" as a ramp from 0 to 72, while the twin's signature step (`atomic-fuse`) and course module M4 say the count jumps and is never in between. In the VxRail two-node scenario "virtual machines running" also slopes down, as if VMs stopped gradually.

The charts also do not line up with the timeline above them. `Timeline` places a step at the centre of a cost-weighted segment; `TraceCharts` starts on "Even steps" (`byCost` is `false` by default). In `e2e/artifacts/DellVxRail/firstrun-phase-primary.png` step 7's handle is at about x = 763 and the chart cursor at about x = 825.

## Proposed change
One horizontal axis for everything under the map. Each step owns the same span in the charts as its segment in the strip. Within its span a value is a level line, with a vertical riser at the boundary. The current step's span gets a pale column running from the timeline through every chart, so the eye drops straight down from the handle.

The "Even steps / Width by cost" buttons move up beside the timeline and switch the strip and the charts together. Width by cost is the default, as the timeline is today. Stacked bars fill their step's span, less a small gap.

A field that truly varies within a step can be declared `interpolate` and keeps the sloped line. Apps that pass `reveal="cursor"` are sampled in time and keep sloped lines too.

## Implementation steps
1. Add `spans(widths)` to `timelineScale.ts` and `stepPath` to `chartLogic.ts`; unit-test both.
2. Lift the axis choice into `TraceViz` and pass one `widths` array to `Timeline` and `TraceCharts`.
3. Draw the cursor column once, behind both components.
4. Centre the cursor dot: `charts.css` offsets an 8 px dot by 6 px, which suits content-box sizing, while the twins I checked set `border-box`.
5. Update the gallery and rebuild all frontends.

## Acceptance criteria
- On XE9712 the domain chart has no point strictly between 0 and 72.
- In both axis modes the timeline handle and every chart cursor share an x position to within 1 px.
- Clicking inside a step's span selects that step.

## Risks
Very narrow steps (1.5% minimum) give thin treads; risers must stay visible. Some fields, such as progress percentages, look better sloped and need the opt-in. IMP-003 changes the same timeline and should land first or together.
