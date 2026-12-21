# IMP-148 DellProMaxMicro: show what each chip asked for, and whether heat or the brick took the rest

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellProMaxMicro/frontend`

## Problem
The comparison between the 280 W and 180 W adapters depends on a subtraction. At the 180 W burst the processor asks for 121 W, heat takes 9.5 and the adapter takes 35.5, leaving 76 (`cpuDemandWatts`, `cpuHeatCutWatts`, `cpuGivenBackWatts`, `cpuWatts`). In `e2e/artifacts/DellProMaxMicro/phase-burst.png` the processor block says "111.5 W · 105 °C" and nothing on the map says that this is less than it wanted. `App.tsx` builds the badges from delivered watts only. Switching adapters changes one number in each block, and the two reasons for a cut look the same.

## Proposed change
Give the processor and the card one horizontal meter each, on a shared watt scale, under their labels. The outline is the demand. The solid part is what was delivered. The missing part is drawn inside the outline in two patterns: vertical lines for heat, crosshatch for the adapter. When nothing is cut, the outline is full.

A short phrase names the limit from `cpuLimitedBy`: "held by heat", "held by the adapter", or nothing for "demand". The adapter block shows its rating as a frame with the same crosshatched amount standing above the rim (`overBudgetWatts`), so the same pattern marks the watts refused at the brick and the watts missing at the chip.

## Implementation steps
1. Write a helper returning delivered, heat cut and given-back segments for each chip, and the shared scale from the trace's largest demand across both adapters.
2. Add an optional `meters` prop to `PowerMapView.tsx`; keep the badge for temperature.
3. Draw the over-rim part on the `adapter` region.
4. Add the two patterns to the map key and to each meter's accessible title.

## Acceptance criteria
- Delivered plus both cuts equals demand for each chip on every step of both adapter scenarios, to 0.1 W.
- At the 280 W burst only the heat pattern appears; at the 180 W burst both appear on the processor and neither on the card.
- The meter scale does not change when the adapter changes.
- Smoke passes and region geometry is unchanged.

## Risks
The rule that the card is kept fed and the processor gives way is the twin's own (`shareRule`), and the caption needs to say so next to the picture. `PowerMapView.tsx` exists as a separate copy in several twins, so the prop should be added without altering the default drawing.
