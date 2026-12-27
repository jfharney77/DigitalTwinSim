# IMP-050 crossrefs: open on a family-to-family grid and focus one component's neighbours

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** L (1-2 days)
- **Scope:** crossrefs.html

## Problem
Rendered at 1440 px with its JSON, the page draws 148 blocks and 557 references at once. The canvas is wider than its 1,036 px frame (the fifth column is cut off and nine families are out of sight), and the lines form a grey mass in which no single reference can be followed, especially the 403 faint "mentions". On first view it says nothing about which parts of the repo talk to each other. A paragraph lists 18 isolated names underneath.

## Proposed change
Two views:
- Overview (default): a 13 x 13 grid, families on both axes, each cell shaded by the number of references from row to column, with the number printed. A relation filter (feeds, argues with, completes, mentions) reshades it. Choosing a cell lists those references with their sentences in the side panel.
- Focus: choosing a component (from the list or a search box) draws it in the centre, what it refers to on the right, what refers to it on the left, each grouped by family, with the existing line styles. Everything fits the frame without sideways scrolling.
- "Show the full map" keeps today's drawing.
State goes in the hash (`#focus=DellIR7000`) so a view can be linked. On phones the grid scrolls inside its frame and focus view becomes two stacked lists. Changes are instant.

## Implementation steps
1. In `crossrefs.html`, add pure functions for the family matrix and the neighbour set from `crossrefs.json`.
2. Draw both views; keep the current renderer behind the third button.
3. Make cells and blocks focusable with text labels.
4. Extend `e2e/crossrefs.check.mjs` for the grid totals and a focus route.

## Acceptance criteria
- Grid cells sum to the reference total shown.
- Focus view for any component needs no horizontal scroll at 1440 px.
- Back and forward buttons move between views.

## Risks
Families with many internal references may dominate the shading; use a square-root scale and keep the printed number.
