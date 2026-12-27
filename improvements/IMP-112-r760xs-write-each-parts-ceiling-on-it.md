# IMP-112 DellPowerEdgeR760xs: write each part's room limit on the part, so the lowest number in the box is seen to set the room

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR760xs/frontend`

## Problem
Dell gives each part a highest room temperature and the lowest one wins. The trace carries the whole row in `verdict.cells`: `id`, `maxC` and `limiting`. The map gets only the winners, as highlights. In `e2e/artifacts/DellPowerEdgeR760xs/phase-cage-swapped.png` two lit processors and nine plain blocks look like the processors are simply busy. The reader must go to a table in the side column to learn that the DIMMs would have allowed 40 °C.

The other half of the story, the drive cage, never changes on the map. `App.tsx` gives `ServerView.tsx` no build, so "12 x 3.5-inch with rear drives", "16 x 2.5-inch" and "no backplane" all draw the same "Front drive cage", and a rear drive block stays solid in builds that have none.

## Proposed change
Every part with a cell prints its number in large type: "35°" on both processors, "40°" on the DIMM rows, and so on. The limiting part has its number in a solid box and the others in plain text. Where `maxC` is null the part shows a cross and "not allowed", which is the A2 in the 12 x 3.5-inch chassis.

The chassis label strip carries one line, "Room limit 35 °C", so the reader can match it to the boxed number. Where `everyPartTies` is true, nothing is boxed.

The cage block takes its name from the build, for example "12 x 3.5-inch". Parts the build leaves out (no BOSS, no A2, no rear drives, no backplane) are dotted and faint.

## Implementation steps
1. Add a pure map from cell id (`cpu`, `dimm`, `boss`, `gpu`) to region ids, and from `build` to the set of absent regions.
2. Pass both to `ServerView.tsx` on the trace page.
3. Draw the numbers in the lower half of each block, below the part name.
4. Put each number into the region's accessible name.
5. Test the mapping against all 12 steps.

## Acceptance criteria
- On every allowed step the smallest number on the map equals `limitC`.
- Boxed parts are exactly the cells with `limiting` true, except when all tie.
- At step 10 the GPU slots show the cross and no room limit is printed.
- The cage label differs between steps 0 and 2.
- `scripts/smoke.sh DellPowerEdgeR760xs` passes.

## Risks
The cage has no cell of its own. It works by choosing the column, so it must not be given a temperature; a "sets the column" caption would be accurate. The DIMM blocks are six units tall, which is tight for a name and a number. Alternate steps ("What to change") keep the same verdict, so the map is right to repeat.
