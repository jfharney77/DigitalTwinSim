# IMP-186 Use cases (all narrative twins): make "This build in the chassis" readable and tie each row to its block

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** the UseCasePage.tsx in 123 frontends, packages/twin-ui

## Problem
Each use-case page has a side panel, "This build in the cluster", which renders the twin's full map about 214 px wide. In `e2e/artifacts/DellVxRail/usecases.png` and `e2e/artifacts/DellPowerEdgeT160/usecases.png` its labels are a few pixels tall and cannot be read.

The lit set is the union of `regionIds` of every category in the build (`litRegions` in `DellVxRail/frontend/src/components/UseCasePage.tsx`). Nearly every build touches most categories, so almost every block is lit and the picture says nothing. Nothing links a row of the build sheet to its block. On VxRail it also misleads: the branch-office build is "2x VD-4000", while the panel lights parts in all four nodes.

## Proposed change
A shared `BuildMap` for the side panel, drawn for its size:

- Blocks only, in family tints, no small labels.
- Pointing at or focusing a build-sheet row lights that row's blocks and dims the rest, and the panel's caption names them: "16 GB UDIMM, 2 of them: memory slots". With no row chosen, all blocks used by the build are tinted and unused ones are outlines only.
- Clicking a block selects the rows that live there.
- Rows whose category has no regions (software, licences) show "not a physical part", as the catalog page already says.
- Under the map: "The drawing is the twin's own machine; quantities are in the table", so a two-node build on a four-node map is stated.

On phones the panel moves above the table and stays visible while rows are tapped. No animation.

## Implementation steps
1. Build `BuildMap` in `packages/twin-ui` taking `regions`, the resolved rows and a selected row.
2. Make rows focusable with a button in the component cell.
3. Pilot on VxRail, T160 and R760, then replace the inner map in the other pages by script; the pages share one shape.
4. Add a smoke interaction: choose the memory row, expect the lit set to change.

## Acceptance criteria
- Choosing a row lights exactly its category's `regionIds`.
- No text in the panel is under 11 px.
- A row with no regions lights nothing and says so.

## Risks
Pages that have diverged from the common shape need a hand edit. Categories map to regions coarsely, so two rows can light the same block. I opened two twins' pages and read one page's source.
