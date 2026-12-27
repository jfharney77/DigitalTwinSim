# IMP-039 One strip chart for the scenario apps with a time axis, a value scale and event marks

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** L (1-2 days)
- **Scope:** packages/twin-ui, Physics*/frontend

## Problem
The scenario apps carry 14 different copies of `StripCharts.tsx`. `PhysicsFabric`'s is typical: a 46 px dark box, one path, a current value, no axis, no ticks, no time labels, and no mark where an event happened; it returns nothing with fewer than two points. `e2e/artifacts/PhysicsFabric/labs.png` and `PhysicsData/scenario-find-the-bottleneck.png` show three near-identical flat lines whose scale cannot be read. The guided scenarios tell the reader that something happens at a given time (PhysicsData: "At t=120 GPU processing multiplies the process rate by 6"), and the charts do not show where that is. `packages/twin-ui/src/components/charts/` already holds chart code.

## Proposed change
A shared `StripStack` component: charts stacked on one time axis.
- Each chart has a title and unit, a low and high value label, and any limit drawn as a labelled dashed line ("link capacity 100 %").
- One vertical cursor spans the whole stack; hovering reads every series at that time.
- Events from the run appear as short flags on the shared axis, with the event log's text on focus or hover.
- Time labels sit under the last chart in the app's own unit (s, h, days).
- Before the run starts, the axes are drawn empty with "Press Run".
No motion beyond the line growing; colours come from the theme tokens so dark mode matches.

## Implementation steps
1. Build `StripStack.tsx` in `packages/twin-ui/src/components/charts`, reusing `chartLogic.ts` for scales.
2. Pilot in PhysicsFabric and PhysicsData, mapping each local series list to props.
3. Roll out to the other apps, deleting local drawing code.
4. Unit-test scale, tick and event placement; rebuild every frontend.

## Acceptance criteria
- Every strip chart shows at least two value labels and two time labels.
- Each event in the event log has a flag at the same time on the axis.
- Charts are keyboard focusable with a text summary.

## Risks
Some apps window the last 600 samples; the axis must label the window's real start. I did not read all 14 copies, so some may need extra series types. `check_budgets.py` must still pass.
